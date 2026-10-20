import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch
import numpy as np
from mixed import Parameters, Path as WalkPath, Experiment, simulate, metrics, visual_position, boundary_probabilities

ROOT = Path(__file__).resolve().parents[1]

class ModelTests(unittest.TestCase):
    def test_step_law_and_absorbing_death(self):
        e=simulate(Parameters(N=12,T=5,count=10,x0=0,seed=42))
        for path in e.paths:
            for a,b in zip(path.x[:-1],path.x[1:]):
                if a>0:self.assertIn(int(b-a),[-1,1])
                elif a==0:self.assertIn(b,[-1,0,1])
                else:self.assertEqual(b,-1)
            if path.death_step is not None:
                d=path.death_step
                self.assertEqual(path.x[d-1],0)
                self.assertTrue(np.all(path.x[d:]==-1))
                for t in [d/e.p.N**2,e.p.T]:
                    self.assertEqual(metrics(e,path,t)['steps'],d)

    def test_origin_time_against_direct_count(self):
        e=simulate(Parameters(N=7,T=3.175,count=7,x0=0,seed=42))
        for path in e.paths:
            for t in [0,.001,.3,1.375,e.p.T]:
                s=metrics(e,path,t);k=s['k']
                expected=np.count_nonzero(path.x[:k]==0)/e.p.N**2
                if path.x[k]==0:expected+=max(0,t-k/e.p.N**2)
                self.assertAlmostEqual(s['origin'],expected,places=12)
                self.assertEqual(s['local_count'],np.count_nonzero(path.x[:k+1]==0))
                self.assertEqual(s['zero_hold_steps'],np.count_nonzero((path.x[:k]==0)&(path.x[1:k+1]==0)))

    def test_more_paths_preserve_first_paths(self):
        p=Parameters(N=14,T=2,count=2,seed=42)
        a=simulate(p);p.count=5;b=simulate(p)
        for i in range(2):np.testing.assert_array_equal(a.paths[i].x,b.paths[i].x)

    def test_initial_zero_duration_is_zero(self):
        e=simulate(Parameters(N=4,T=.01,x0=0,count=1))
        s=metrics(e,e.paths[0],0)
        self.assertEqual(s['origin'],0)
        self.assertEqual(s['local_count'],1)

    @unittest.skipUnless(shutil.which('node'),'Node não instalado; comparação JS/Python opcional.')
    def test_browser_matches_python(self):
        p=Parameters(N=11,T=3.5,x0=0,count=6,seed=987,alpha=1.7,beta=.8)
        e=simulate(p)
        engine_dir='site' if (ROOT/'site/engine.js').exists() else 'dist'
        source="const e=require('./"+engine_dir+"/engine.js').simulate(JSON.parse(require('fs').readFileSync(0,'utf8')));process.stdout.write(JSON.stringify(e.paths.map(p=>({x:Array.from(p.x),death:p.deathStep,holds:Array.from(p.zeroHolds),occupation:Array.from(p.occupation)}))));"
        result=subprocess.run(['node','-e',source],input=json.dumps(vars(p)),text=True,capture_output=True,cwd=ROOT,check=True)
        data=json.loads(result.stdout)
        for path,other in zip(e.paths,data):
            np.testing.assert_array_equal(path.x,other['x'])
            self.assertEqual(path.death_step,other['death'])
            np.testing.assert_array_equal(path.zero_holds,other['holds'])
            np.testing.assert_array_equal(path.occupation,other['occupation'])

    def test_visits_and_holds_are_different(self):
        # Explicit path: one hold at zero, three visits, then death on step 5.
        x=np.array([1,0,0,1,0,-1,-1],dtype=np.int32)
        path=WalkPath(x,np.array([0,0,1,2,2,3,3]),np.array([0,0,1,1,1,1,1]),5)
        e=Experiment(Parameters(N=2,T=1.5,count=1),[path],6)
        expected=[(0,0),(1,0),(2,1),(2,1),(3,1),(3,1),(3,1)]
        for k,(visits,holds) in enumerate(expected):
            m=metrics(e,path,k/4)
            self.assertEqual((m['local_count'],m['zero_hold_steps']),(visits,holds))
            self.assertEqual(m['steps'],min(k,5))

    def test_interpolated_marker_does_not_change_counters(self):
        x=np.array([1,0,0,1,0,-1,-1],dtype=np.int32)
        path=WalkPath(x,np.array([0,0,1,2,2,3,3]),np.array([0,0,1,1,1,1,1]),5)
        e=Experiment(Parameters(N=2,T=1.5,count=1),[path],6)
        self.assertAlmostEqual(visual_position(e,path,.125),.25)
        self.assertEqual(metrics(e,path,.125)['x'],1)
        self.assertEqual(metrics(e,path,.125)['steps'],0)
        self.assertEqual(visual_position(e,path,.375),0)
        self.assertEqual(visual_position(e,path,1.125),0)
        self.assertEqual(metrics(e,path,1.5)['steps'],5)

    def test_general_exponents_one_step_boundary_law(self):
        # alpha=1, beta=0: killing .2, exit .3, holding .5.
        counts=np.zeros(3,dtype=int)
        for seed in range(10000):
            e=simulate(Parameters(A=2,B=.3,N=10,T=.01,x0=0,count=1,seed=seed,alpha=1,beta=0))
            state=e.paths[0].x[1]
            counts[0 if state==-1 else 1 if state==1 else 2]+=1
        np.testing.assert_allclose(counts/10000,[.2,.3,.5],atol=.02)

    def test_zero_holding_probability(self):
        e=simulate(Parameters(A=1,B=.5,N=2,T=2,count=4,x0=0,alpha=1,beta=0))
        for path in e.paths:self.assertEqual(int(path.zero_holds[-1]),0)

    def test_underflow_boundary_holds_in_finite_horizon(self):
        e=simulate(Parameters(N=10,T=.1,x0=0,count=1,alpha=1e6,beta=1e6))
        self.assertTrue(np.all(e.paths[0].x==0))
        self.assertIsNone(e.paths[0].death_step)

    def test_fresh_entropy_each_default_run(self):
        p=Parameters(N=12,T=1,count=2,x0=1000)
        with patch('mixed.secrets.randbits',side_effect=[123456,7654321]) as entropy:
            first=simulate(p)
            second=simulate(p)
        self.assertEqual(entropy.call_count,2)
        self.assertIsNone(p.seed)
        self.assertEqual(first.p.seed,123456)
        self.assertEqual(second.p.seed,7654321)
        self.assertFalse(np.array_equal(first.paths[0].x,second.paths[0].x))
        replay=simulate(first.p)
        np.testing.assert_array_equal(first.paths[0].x,replay.paths[0].x)

    def test_reject_invalid_probabilities(self):
        with self.assertRaises(ValueError):simulate(Parameters(N=2,A=10))

if __name__=='__main__':unittest.main()
