/* Canvas movie renderer: only curves, axes and the legend go into exports. */
(function(root) {
  'use strict';
  const COLORS = ['#69d6c3','#94afff','#e3b0ec','#e9bd79','#ed8d9e','#91c9a6',
                  '#77c5ec','#d2d68a','#be9fee','#eda775','#78bc9f','#d3b4a1'];
  const PROFILES={leve:{width:1280,height:720,fps:60,bitrate:1200000},menor:{width:1280,height:720,fps:30,bitrate:700000},alta:{width:1920,height:1080,fps:60,bitrate:5000000}};
  function renderer(canvas, experiment) {
    const c=canvas.getContext('2d'), {p,paths}=experiment;
    const width=canvas.width, height=canvas.height, scale=width/1600;
    const cols=Math.min(3,p.count), rows=Math.ceil(p.count/cols);
    const legendY=height-(rows*108+52)*scale, L=82*scale, R=width-45*scale;
    const U=48*scale, D=legendY-80*scale;
    let max=1;
    for (const path of paths) for (const x of path.x) if (x/p.N*1.07>max) max=x/p.N*1.07;
    const sx=t=>L+(R-L)*t/p.T, sy=x=>D-(D-U)*x/max;
    const curves=paths.map(path=>MixedEngine.plotPoints(path,Math.round(width*1.3)));
    const fmt=v=>v.toFixed(4);
    const text=(s,x,y,size,color)=>{c.font=`${size*scale}px system-ui, sans-serif`;c.fillStyle=color;c.fillText(s,x,y)};
    function draw(t) {
      c.fillStyle='#101b22';c.fillRect(0,0,width,height);c.textBaseline='top';
      c.lineWidth=1;c.strokeStyle='#263740';
      for(let j=0;j<=4;j++) {let y=D-j*(D-U)/4;c.beginPath();c.moveTo(L,y);c.lineTo(R,y);c.stroke();text((max*j/4).toFixed(1),13*scale,y-10*scale,18,'#94a5ad')}
      for(let j=0;j<=8;j++) {let x=sx(p.T*j/8);c.beginPath();c.moveTo(x,U);c.lineTo(x,D);c.stroke();text((p.T*j/8).toFixed(1),x-8*scale,D+15*scale,17,'#94a5ad')}
      text('x(t)',L,10*scale,18,'#94a5ad');text('α = '+p.alpha+'   β = '+p.beta,L+260*scale,10*scale,18,'#94a5ad');text('t = '+fmt(t),R-170*scale,10*scale,18,'#94a5ad');
      text('time t',R-60*scale,D+44*scale,17,'#94a5ad');
      c.beginPath();c.moveTo(L,legendY-16*scale);c.lineTo(R,legendY-16*scale);c.stroke();
      text('Local time: visits to 0. Zero-hold steps: 0 → 0 transitions. × = death.',L,height-30*scale,16,'#94a5ad');
      paths.forEach((path,i)=>{
        const s=MixedEngine.metrics(experiment,path,t), color=COLORS[i], ids=curves[i];
        c.strokeStyle=color;c.lineWidth=2*scale;c.beginPath();
        let first=true;
        for(const k of ids){if(k>s.k)break;const x=sx(k/p.N**2),y=sy(path.x[k]/p.N);if(first){c.moveTo(x,y);first=false}else c.lineTo(x,y)}
        const tx=sx(s.dead?s.death:t),ty=sy(MixedEngine.visualPosition(experiment,path,t));
        c.lineTo(tx,ty);c.stroke();
        const rad=6.5*scale;c.fillStyle=color;
        if(s.dead){c.beginPath();c.moveTo(tx-rad,ty-rad);c.lineTo(tx+rad,ty+rad);c.moveTo(tx-rad,ty+rad);c.lineTo(tx+rad,ty-rad);c.stroke()}
        else {const glow=c.createRadialGradient(tx,ty,rad*.6,tx,ty,rad*2.6);glow.addColorStop(0,color+'66');glow.addColorStop(1,color+'00');c.fillStyle=glow;c.beginPath();c.arc(tx,ty,rad*2.6,0,2*Math.PI);c.fill();c.fillStyle=color;c.beginPath();c.arc(tx,ty,rad,0,2*Math.PI);c.fill();c.fillStyle='#eafbf5';c.beginPath();c.arc(tx-rad*.23,ty-rad*.23,rad*.32,0,2*Math.PI);c.fill()}
        const lx=L+(i%cols)*(R-L)/cols, ly=legendY+Math.floor(i/cols)*108*scale;
        c.lineWidth=3*scale;c.beginPath();c.moveTo(lx,ly+12*scale);c.lineTo(lx+24*scale,ly+12*scale);c.stroke();
        text(`X${i+1} · Total steps: ${s.steps.toLocaleString('en-US')}`,lx+34*scale,ly,20,color);
        text('Local time at 0: '+s.localCount.toLocaleString('en-US')+' steps',lx+34*scale,ly+27*scale,17,'#e2eae6');
        text('Zero-hold steps: '+s.zeroHoldSteps.toLocaleString('en-US'),lx+34*scale,ly+51*scale,17,'#e2eae6');
        const death=s.dead?path.deathStep.toLocaleString('en-US')+' (t = '+fmt(s.death)+')':'— (alive)';
        text('Death step: '+death,lx+34*scale,ly+75*scale,17,'#e2eae6');
      });
    }
    return {draw};
  }
  root.MixedDraw={renderer,COLORS,PROFILES};
})(typeof window!=='undefined'?window:globalThis);
