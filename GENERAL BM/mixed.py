"""Exact finite-lattice ALEA boundary walk. Shared PRNG and seed convention with JS."""
from dataclasses import dataclass, asdict, replace
import math
import secrets
import numpy as np

MASK = 0xffffffff
COLORS = ['#69d6c3', '#94afff', '#e3b0ec', '#e9bd79', '#ed8d9e', '#91c9a6',
          '#77c5ec', '#d2d68a', '#be9fee', '#eda775', '#78bc9f', '#d3b4a1']

@dataclass
class Parameters:
    A: float = 0.65
    B: float = 1.3
    N: int = 180
    T: float = 8.0
    x0: float = 0.5
    count: int = 5
    seed: int | None = None
    alpha: float = 2.0
    beta: float = 1.0

    def validate(self):
        if not all(math.isfinite(v) for name,v in asdict(self).items() if not (name == "seed" and v is None)):
            raise ValueError('Todos os parâmetros devem ser finitos.')
        if self.A <= 0 or self.B <= 0 or self.N < 2 or int(self.N) != self.N or self.T <= 0 or self.x0 < 0:
            raise ValueError('A, B, T > 0; N inteiro >= 2; x0 >= 0.')
        if int(self.count) != self.count or not 1 <= self.count <= 12:
            raise ValueError('Use entre 1 e 12 trajetórias.')
        if self.seed is not None and (int(self.seed) != self.seed or not 0 <= self.seed <= MASK):
            raise ValueError('Semente inteira entre 0 e 4294967295.')
        if self.alpha < 0 or self.beta < 0:
            raise ValueError('Alpha e beta devem ser não negativos.')
        if sum(boundary_probabilities(self)) > 1:
            raise ValueError('Probabilidades inválidas: A/N^alpha + B/N^beta > 1.')
        if self.x0*self.N > 1e9:
            raise ValueError('Posição inicial muito grande.')
        if self.count * (math.floor(self.T*self.N**2)+1) > 40_000_000:
            raise ValueError('Experimento acima de 40 milhões de passos; reduza N, T ou count.')

def boundary_probabilities(p):
    def probability(weight, exponent):
        try:
            return weight / p.N**exponent
        except OverflowError:
            return 0.0
    return probability(p.A, p.alpha), probability(p.B, p.beta)

class RNG:
    def __init__(self, seed):
        self.a = seed & MASK
    def __call__(self):
        self.a = (self.a + 0x6D2B79F5) & MASK
        t = ((self.a ^ (self.a >> 15)) * (self.a | 1)) & MASK
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & MASK)) & MASK
        return (((t ^ (t >> 14)) & MASK) + 0.5) / 4294967296

@dataclass
class Path:
    x: np.ndarray
    occupation: np.ndarray
    zero_holds: np.ndarray
    death_step: int | None

@dataclass
class Experiment:
    p: Parameters
    paths: list[Path]
    M: int

def simulate(p: Parameters) -> Experiment:
    p.validate()
    # Draw fresh OS entropy on every call; preserve the original input object.
    p = replace(p, seed=secrets.randbits(32)) if p.seed is None else replace(p)
    n2 = p.N**2
    M = math.floor(p.T*n2 + 1e-9)
    kill, leave = boundary_probabilities(p)
    q = kill + leave
    paths = []
    for i in range(p.count):
        random = RNG((p.seed + (i+1)*2654435761) & MASK)
        x = np.full(M+1, -1, dtype=np.int32)
        x[0] = math.floor(p.x0*p.N+0.5)
        k, death = 0, None
        while k < M:
            if x[k] > 0:
                x[k+1] = x[k] + (-1 if random() < 0.5 else 1)
                k += 1
            else:
                if q == 0:
                    x[k:] = 0
                    break
                wait = 1 if q == 1 else math.floor(math.log(random())/math.log1p(-q)) + 1
                nxt = k+wait
                x[k:min(M+1, nxt)] = 0
                if nxt > M:
                    break
                if random() < kill/q:
                    death = nxt
                    break
                x[nxt] = 1
                k = nxt
        occupation = np.empty(M+1, dtype=np.uint32)
        occupation[0] = 0
        np.cumsum(x[:-1] == 0, dtype=np.uint32, out=occupation[1:])
        zero_holds = np.empty(M+1, dtype=np.uint32)
        zero_holds[0] = 0
        np.cumsum((x[:-1] == 0) & (x[1:] == 0), dtype=np.uint32, out=zero_holds[1:])
        paths.append(Path(x, occupation, zero_holds, death))
    return Experiment(p, paths, M)

def metrics(e: Experiment, path: Path, t: float) -> dict:
    p, M = e.p, e.M
    t = max(0, min(p.T, t))
    k = min(M, math.floor(t*p.N**2+1e-7))
    dead = path.death_step is not None and k >= path.death_step
    residual = max(0, t-k/p.N**2) if not dead and path.x[k] == 0 else 0
    return dict(k=k, steps=path.death_step if dead else k, dead=dead, x=int(path.x[k]),
                origin=float(path.occupation[k])/p.N**2+residual,
                death=None if path.death_step is None else path.death_step/p.N**2,
                local_count=int(path.occupation[k]) + int(path.x[k] == 0),
                zero_hold_steps=int(path.zero_holds[k]))

def visual_position(e: Experiment, path: Path, t: float) -> float:
    """Only the marker is linearly interpolated; metrics always use lattice states."""
    s = metrics(e, path, t)
    if s['dead']:
        return 0.0
    k = s['k']
    if k >= e.M or path.x[k+1] < 0:
        return s['x']/e.p.N
    fraction = min(1, max(0, t*e.p.N**2-k))
    return (s['x'] + fraction*(int(path.x[k+1])-s['x']))/e.p.N


def plot_indices(path: Path, bins: int) -> np.ndarray:
    stop = len(path.x)-1 if path.death_step is None else path.death_step-1
    stride = max(1, math.ceil((stop+1)/bins))
    ids = []
    for a in range(0, stop+1, stride):
        b = min(stop, a+stride-1)
        chunk = path.x[a:b+1]
        ids.extend(sorted({a, a+int(chunk.argmin()), a+int(chunk.argmax()), b}))
    return np.array(ids, dtype=np.int32)
