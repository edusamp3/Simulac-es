#!/usr/bin/env python3
"""Render a clean PNG/MP4: trajectories and individual legend only."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor
import shutil

def ffmpeg_executable():
    system = shutil.which("ffmpeg")
    if system:
        return system
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError("Instale os requisitos: python -m pip install -r requirements.txt") from exc
from mixed import Parameters, simulate, metrics, visual_position, plot_indices, COLORS

PROFILES = {
    'leve': dict(width=1280, height=720, fps=60, crf=30),
    'menor': dict(width=1280, height=720, fps=30, crf=33),
    'alta': dict(width=1920, height=1080, fps=60, crf=23),
}

BG, FG, MUTED, GRID = '#101b22', '#e2eae6', '#94a5ad', '#263740'

def font(size):
    for name in ['DejaVuSans.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf',
                 'C:/Windows/Fonts/arial.ttf']:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

def formatted(v):
    return f'{v:.4f}'

def integer(v):
    return f'{v:,}'

def orb(color, scale):
    # A small antialiased sprite with a radial halo and a highlighted core.
    factor=3
    diameter=math.ceil(40*scale)*factor
    yy,xx=np.mgrid[0:diameter,0:diameter]
    center=(diameter-1)/2
    distance=np.sqrt((xx-center)**2+(yy-center)**2)
    rgba=np.zeros((diameter,diameter,4),dtype=np.uint8)
    rgba[:,:,:3]=ImageColor.getrgb(color)
    rgba[:,:,3]=(np.clip(1-distance/(17*scale*factor),0,1)**2*85).astype(np.uint8)
    image=Image.fromarray(rgba)
    brush=ImageDraw.Draw(image)
    radius=6.5*scale*factor
    brush.ellipse((center-radius,center-radius,center+radius,center+radius),fill=color)
    highlight=2*scale*factor
    brush.ellipse((center-highlight*1.5,center-highlight*1.5,center+highlight*.5,center+highlight*.5),fill='#eafbf5')
    return image.resize((round(diameter/factor),round(diameter/factor)),Image.Resampling.LANCZOS)

class Renderer:
    def __init__(self, e, width=1280, height=720):
        self.e, self.width, self.height = e, width, height
        self.scale = width/1600
        self.F = lambda n: font(round(n*self.scale))
        self.orbs = [orb(COLORS[i],self.scale) for i in range(e.p.count)]
        self.cols = min(3, e.p.count)
        self.rows = math.ceil(e.p.count/self.cols)
        self.legend_y = height - (self.rows*108+52)*self.scale
        self.L, self.R = 82*self.scale, width-45*self.scale
        self.U, self.D = 48*self.scale, self.legend_y-80*self.scale
        self.ymax = max(1, max(int(path.x.max())/e.p.N for path in e.paths)*1.07)
        self.base = Image.new('RGB', (width,height), BG)
        q = ImageDraw.Draw(self.base)
        for j in range(5):
            y = self.D - j*(self.D-self.U)/4
            q.line((self.L,y,self.R,y), fill=GRID, width=1)
            q.text((13*self.scale,y-10*self.scale),f'{self.ymax*j/4:.1f}',font=self.F(18),fill=MUTED)
        for j in range(9):
            x = self.sx(e.p.T*j/8)
            q.line((x,self.U,x,self.D),fill=GRID,width=1)
            q.text((x-8*self.scale,self.D+15*self.scale),f'{e.p.T*j/8:g}',font=self.F(17),fill=MUTED)
        q.text((self.L,10*self.scale),'x(t)',font=self.F(18),fill=MUTED)
        q.text((self.L+260*self.scale,10*self.scale),f'α = {e.p.alpha:g}   β = {e.p.beta:g}',font=self.F(18),fill=MUTED)
        q.text((self.R-60*self.scale,self.D+44*self.scale),'time t',font=self.F(17),fill=MUTED)
        q.line((self.L,self.legend_y-16*self.scale,self.R,self.legend_y-16*self.scale),fill=GRID)
        q.text((self.L,height-30*self.scale),
               'Local time: visits to 0. Zero-hold steps: 0 → 0 transitions. × = death.',
               font=self.F(16),fill=MUTED)
        self.curves=[]
        self.ids=[]
        for path in e.paths:
            ids=plot_indices(path,round(width*1.3))
            self.ids.append(ids)
            self.curves.append([(self.sx(k/e.p.N**2), self.sy(path.x[k]/e.p.N)) for k in ids])
    def sx(self,t):
        return self.L + (self.R-self.L)*t/self.e.p.T
    def sy(self,x):
        return self.D - (self.D-self.U)*x/self.ymax
    def frame(self,t):
        im=self.base.copy();q=ImageDraw.Draw(im);p=self.e.p
        q.text((self.R-170*self.scale,10*self.scale),f't = {formatted(t)}',font=self.F(18),fill=MUTED)
        colwidth=(self.R-self.L)/self.cols
        for i,path in enumerate(self.e.paths):
            color=COLORS[i];s=metrics(self.e,path,t);ids=self.ids[i]
            cut=int(np.searchsorted(ids,s['k'],side='right'))
            pts=self.curves[i][:cut]
            # Only the marker position is interpolated; counters use exact discrete states.
            tx=self.sx(s['death'] if s['dead'] else t)
            ty=self.sy(visual_position(self.e,path,t))
            if pts:
                pts=pts+[(tx,ty)]
                if len(pts)>1:q.line(pts,fill=color,width=max(1,round(2*self.scale)))
            radius=6*self.scale
            if s['dead']:
                q.line((tx-radius,ty-radius,tx+radius,ty+radius),fill=color,width=2)
                q.line((tx-radius,ty+radius,tx+radius,ty-radius),fill=color,width=2)
            else:
                sprite=self.orbs[i]
                im.paste(sprite,(round(tx-sprite.width/2),round(ty-sprite.height/2)),sprite)
            lx=self.L+(i%self.cols)*colwidth;ly=self.legend_y+(i//self.cols)*108*self.scale
            q.line((lx,ly+12*self.scale,lx+24*self.scale,ly+12*self.scale),fill=color,width=3)
            q.text((lx+34*self.scale,ly),f'X{i+1} · Total steps: {integer(s["steps"])}',font=self.F(20),fill=color)
            q.text((lx+34*self.scale,ly+27*self.scale),f'Local time at 0: {integer(s["local_count"])} steps',font=self.F(17),fill=FG)
            q.text((lx+34*self.scale,ly+51*self.scale),f'Zero-hold steps: {integer(s["zero_hold_steps"])}',font=self.F(17),fill=FG)
            death=f'{integer(path.death_step)} (t = {formatted(s["death"])})' if s['dead'] else '— (alive)'
            q.text((lx+34*self.scale,ly+75*self.scale),f'Death step: {death}',font=self.F(17),fill=FG)
        return im

def write_data(e,out,render_settings=None):
    p=e.p
    meta=dict(parameters=asdict(p),alpha=p.alpha,beta=p.beta,render_settings=render_settings,rng='Mulberry32 midpoint / per-path seed',
              origin_time='integral_0^t 1{B_N(s)=0} ds',
              local_time_steps='sum_{j=0}^{m} 1{X_j=0}, ALEA local time',
              zero_hold_steps='sum_{j=0}^{m-1} 1{X_j=0 and X_{j+1}=0}',
              steps='All discrete transitions, including zero holding; frozen at death.',
              paths=[])
    arrays={}
    rows=['trajectory,total_steps,local_time_steps,zero_hold_steps,origin_time,death_step,death_time,alive_at_horizon']
    for i,path in enumerate(e.paths):
        s=metrics(e,path,p.T)
        meta['paths'].append(dict(trajectory=i+1,steps=s['steps'],origin_time=s['origin'],
                                 local_count=s['local_count'],zero_hold_steps=s['zero_hold_steps'],death_step=path.death_step,
                                 death_time=s['death'],alive_at_horizon=not s['dead']))
        arrays[f'x_{i+1}']=path.x;arrays[f'origin_completed_steps_{i+1}']=path.occupation;arrays[f'zero_hold_steps_{i+1}']=path.zero_holds
        rows.append(f'{i+1},{s["steps"]},{s["local_count"]},{s["zero_hold_steps"]},{s["origin"]:.12f},{path.death_step or ""},{s["death"] or ""},{not s["dead"]}')
    (out/'parametros_e_resultados.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf-8')
    (out/'resumo.csv').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    np.savez_compressed(out/'trajetorias.npz',**arrays)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--A',type=float,default=.65);parser.add_argument('--B',type=float,default=1.3)
    parser.add_argument('--N',type=int,default=180);parser.add_argument('--T',type=float,default=8)
    parser.add_argument('--x0',type=float,default=.5)
    parser.add_argument('--alpha',type=float,default=2)
    parser.add_argument('--beta',type=float,default=1)
    parser.add_argument('--trajetorias',type=int,default=5);parser.add_argument('--seed',type=int,default=None,help='Opcional: apenas para repetir uma realização específica. Por padrão, sorteia a semente a cada execução.')
    parser.add_argument('--duracao',type=float,default=30,help='Duração do vídeo em segundos reais.')
    parser.add_argument('--perfil',choices=PROFILES,default='leve',help='Leve: 720p60; menor: 720p30; alta: 1080p60.')
    parser.add_argument('--crf',type=int,default=None,help='Compressão H.264 de 0 a 51. Maior = arquivo menor.')
    parser.add_argument('--fps',type=int,default=None)
    parser.add_argument('--largura',type=int,default=None);parser.add_argument('--altura',type=int,default=None)
    parser.add_argument('--saida',type=Path,default=Path('output'))
    parser.add_argument('--so-imagem',action='store_true')
    args=parser.parse_args()
    settings=PROFILES[args.perfil]
    args.fps=settings['fps'] if args.fps is None else args.fps
    args.crf=settings['crf'] if args.crf is None else args.crf
    args.largura=settings['width'] if args.largura is None else args.largura
    args.altura=settings['height'] if args.altura is None else args.altura
    p=Parameters(args.A,args.B,args.N,args.T,args.x0,args.trajetorias,args.seed,args.alpha,args.beta)
    try:
        p.validate()
        if not 0<=args.crf<=51:
            raise ValueError('CRF deve estar entre 0 e 51.')
        if args.duracao<4 or not math.isfinite(args.duracao) or not 1<=args.fps<=120:
            raise ValueError('Use duração >= 4 segundos e fps entre 1 e 120.')
        if args.largura<1000 or args.altura<700 or args.largura%2 or args.altura%2:
            raise ValueError('Dimensões pares, largura >= 1000 e altura >= 700.')
    except ValueError as exc:
        parser.error(str(exc))
    args.saida.mkdir(parents=True,exist_ok=True)
    print('Simulando...',flush=True)
    e=simulate(p);p=e.p;r=Renderer(e,args.largura,args.altura)
    print(f'Nova realização: identificador aleatório {p.seed}',flush=True)
    r.frame(p.T).save(args.saida/'mixed_trajetorias.png')
    write_data(e,args.saida,dict(profile=args.perfil,width=args.largura,height=args.altura,
                               fps=args.fps,crf=args.crf,codec='H.264',audio=False,
                               marker='linear visual interpolation; counters remain discrete'))
    for i,path in enumerate(e.paths):print(f'X{i+1}: {metrics(e,path,p.T)}',flush=True)
    if args.so_imagem:return
    frames=round(args.duracao*args.fps)
    movie=args.saida/'mixed_trajetorias.mp4'
    command=[ffmpeg_executable(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
             '-s',f'{args.largura}x{args.altura}','-r',str(args.fps),'-i','-','-an','-c:v','libx264',
             '-preset','slow','-tune','animation','-crf',str(args.crf),'-g',str(args.fps*2),
             '-pix_fmt','yuv420p','-tag:v','avc1','-movflags','+faststart',str(movie)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for frame in range(frames):
            clock=frame/args.fps
            t=p.T*min(1,max(0,(clock-.8)/(args.duracao-2.8)))
            proc.stdin.write(r.frame(t).tobytes())
            if frame%(args.fps*5)==0:print(f'Renderizando {100*frame/frames:.0f}%',flush=True)
    except BaseException:
        proc.stdin.close();proc.wait();raise
    proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('FFmpeg falhou ao criar o vídeo.')
    print(f'Pronto: {movie.resolve()} ({movie.stat().st_size/1e6:.2f} MB)',flush=True)

if __name__=='__main__':main()
