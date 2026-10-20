/* ALEA boundary walk, alpha and beta configurable. No runtime dependencies. */
(function (root) {
  'use strict';
  const U32 = 4294967296;
  function rng(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), a | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / U32 + 0.5 / U32;
    };
  }
  function randomSeed() {
    if (root.crypto && typeof root.crypto.getRandomValues === 'function')
      return root.crypto.getRandomValues(new Uint32Array(1))[0];
    if (typeof require === 'function') return require('node:crypto').randomBytes(4).readUInt32LE(0);
    throw Error('O navegador não disponibilizou o gerador aleatório do sistema.');
  }
  function validate(p) {
    for (const key of ['A','B','N','T','x0','count','seed','alpha','beta']) {
      if (!Number.isFinite(p[key])) throw Error('Preencha todos os parâmetros com números finitos.');
    }
    if (p.A <= 0 || p.B <= 0 || p.N < 2 || !Number.isInteger(p.N) || p.T <= 0 || p.x0 < 0)
      throw Error('Use A, B e T positivos, N inteiro ≥ 2 e posição inicial não negativa.');
    if (!Number.isInteger(p.count) || p.count < 1 || p.count > 12) throw Error('Escolha de 1 a 12 trajetórias.');
    if (!Number.isInteger(p.seed) || p.seed < 0 || p.seed >= U32) throw Error('A semente deve ser um inteiro entre 0 e 4294967295.');
    if (p.alpha < 0 || p.beta < 0) throw Error('α e β devem ser não negativos.');
    const rates=boundaryProbabilities(p);
    if (rates.kill + rates.leave > 1) throw Error('A/N^α + B/N^β deve ser ≤ 1. Aumente N ou reduza A e B.');
    if (!Number.isSafeInteger(Math.round(p.x0 * p.N)) || p.x0 * p.N > 1e9) throw Error('Posição inicial muito grande.');
    if (p.count * (Math.floor(p.T * p.N ** 2) + 1) > 8e6) throw Error('Reduza N, T ou as trajetórias: limite de 8 milhões de passos no navegador.');
  }
  function boundaryProbabilities(p) { return {kill:p.A / p.N**p.alpha, leave:p.B / p.N**p.beta}; }
  function simulate(p) {
    p={alpha:2,beta:1,...p};
    if (p.seed == null) p.seed=randomSeed();
    validate(p);
    const rates=boundaryProbabilities(p);
    const n2 = p.N ** 2, M = Math.floor(p.T * n2 + 1e-9), q = rates.kill + rates.leave;
    const paths = [];
    for (let i = 0; i < p.count; i++) {
      const random = rng((p.seed + Math.imul(i + 1, 2654435761)) >>> 0);
      const x = new Int32Array(M + 1).fill(-1);
      x[0] = Math.floor(p.x0 * p.N + 0.5);
      let k = 0, deathStep = null;
      while (k < M) {
        if (x[k] > 0) { x[k + 1] = x[k] + (random() < 0.5 ? -1 : 1); k++; }
        else {
          if (q === 0) { x.fill(0,k); break; }
          const wait = q === 1 ? 1 : Math.floor(Math.log(random()) / Math.log1p(-q)) + 1;
          const next = k + wait;
          x.fill(0, k, Math.min(M + 1, next));
          if (next > M) break;
          if (random() < rates.kill / q) { deathStep = next; break; }
          x[next] = 1; k = next;
        }
      }
      const occupation = new Uint32Array(M + 1);
      for (let j = 1; j <= M; j++) occupation[j] = occupation[j - 1] + (x[j - 1] === 0 ? 1 : 0);
      const zeroHolds = new Uint32Array(M + 1);
      for (let j = 1; j <= M; j++) zeroHolds[j] = zeroHolds[j-1] + (x[j-1] === 0 && x[j] === 0 ? 1 : 0);
      paths.push({x, occupation, zeroHolds, deathStep});
    }
    return {p: {...p}, paths, M};
  }
  function metrics(experiment, path, t) {
    const {p, M} = experiment, n2 = p.N ** 2;
    t = Math.max(0, Math.min(p.T, t));
    const k = Math.min(M, Math.floor(t * n2 + 1e-7));
    const dead = path.deathStep !== null && k >= path.deathStep;
    const steps = dead ? path.deathStep : k;
    const residual = !dead && path.x[k] === 0 ? Math.max(0, t - k / n2) : 0;
    return {k, steps, dead, x: path.x[k], origin: path.occupation[k] / n2 + residual,
      death: path.deathStep === null ? null : path.deathStep / n2,
      localCount: path.occupation[k] + (path.x[k] === 0 ? 1 : 0),
      zeroHoldSteps: path.zeroHolds[k]};
  }
  function visualPosition(experiment,path,t) {
    const s=metrics(experiment,path,t),{p,M}=experiment;
    if(s.dead)return 0;
    if(s.k>=M||path.x[s.k+1]<0)return s.x/p.N;
    const f=Math.min(1,Math.max(0,t*p.N**2-s.k));
    return (s.x+f*(path.x[s.k+1]-s.x))/p.N;
  }
  function regime(p) {
    const close=(a,b)=>Math.abs(a-b)<1e-12;
    if(close(p.alpha,2)&&close(p.beta,1))return 'Mixed';
    if(p.alpha>2&&close(p.beta,1))return 'Sticky';
    if(close(p.alpha,2)&&p.beta>1)return 'Exponential holding';
    if(p.alpha>2&&p.beta>1)return 'Absorbed';
    if(p.beta<1&&close(p.alpha,p.beta+1))return 'Elastic';
    if(p.beta<1&&p.alpha>p.beta+1)return 'Reflected';
    return 'Rapid killing';
  }
  // Min/max pixel-bin reduction preserves visible excursions without smoothing the data.
  function plotPoints(path, bins) {
    const stop = path.deathStep === null ? path.x.length - 1 : path.deathStep - 1;
    const stride = Math.max(1, Math.ceil((stop + 1) / bins)), ids = [];
    for (let a = 0; a <= stop; a += stride) {
      let b = Math.min(stop, a + stride - 1), lo = a, hi = a;
      for (let j = a + 1; j <= b; j++) { if (path.x[j] < path.x[lo]) lo = j; if (path.x[j] > path.x[hi]) hi = j; }
      for (const j of [...new Set([a, lo, hi, b])].sort((a,b)=>a-b)) ids.push(j);
    }
    return ids;
  }
  const api = {rng, randomSeed, validate, simulate, metrics, visualPosition, boundaryProbabilities, regime, plotPoints};
  root.MixedEngine = api;
  if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
