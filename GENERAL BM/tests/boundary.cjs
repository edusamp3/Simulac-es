const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const directory=fs.existsSync(path.join(__dirname,'../site/engine.js'))?'site':'dist';
const {simulate}=require('../'+directory+'/engine.js');
const frequencies=[0,0,0], n=15000;
for(let seed=0;seed<n;seed++){
 const e=simulate({A:20,B:2,N:10,T:.01,x0:0,count:1,seed}),x=e.paths[0].x[1];
 frequencies[x===-1?0:x===1?1:2]++;
}
// Independent one-step probabilities are A/N²=.2, B/N=.2 and .6 holding.
frequencies.forEach((nObserved,i)=>assert.ok(Math.abs(nObserved/n-[.2,.2,.6][i])<.02));
console.log('PASS one-step boundary probabilities:',frequencies.map(v=>v/n));

const {metrics,visualPosition}=require('../'+directory+'/engine.js');
const varied=[0,0,0];
for(let seed=0;seed<10000;seed++){
 const e=simulate({A:2,B:.3,N:10,T:.01,x0:0,count:1,seed,alpha:1,beta:0});
 const x=e.paths[0].x[1];varied[x===-1?0:x===1?1:2]++;
}
varied.forEach((v,i)=>assert.ok(Math.abs(v/10000-[.2,.3,.5][i])<.02));
assert.throws(()=>simulate({A:1,B:1,N:10,T:1,x0:0,count:1,seed:1,alpha:-1,beta:1}));
console.log('PASS variable alpha/beta one-step law:',varied.map(v=>v/10000));

const unseeded={A:.65,B:1.3,N:12,T:1,x0:1000,count:2};
const firstRandom=simulate(unseeded),secondRandom=simulate(unseeded);
assert.equal(unseeded.seed,undefined);
assert.ok(Number.isInteger(firstRandom.p.seed));
assert.ok(Number.isInteger(secondRandom.p.seed));
// Explicit replay of an automatically sampled experiment must match its data.
assert.deepEqual(simulate(firstRandom.p).paths[0].x,firstRandom.paths[0].x);
console.log('PASS automatically sampled seeds and explicit replay');
