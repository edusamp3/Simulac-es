'use strict';
const $=id=>document.getElementById(id), canvas=$('chart');
let experiment, movie, time=0, playing=false, previous=0, recording=false, lastVideoURL=null;
const controls=[...document.querySelectorAll('aside input, aside button, aside select, #scrub')];
function parameters(){const p={};for(const id of ['A','B','N','T','x0','count','alpha','beta']){const input=$(id);if(!input.value.trim())throw Error('Preencha todos os parâmetros.');p[id]=Number(input.value)}return p}
function duration(){let s=Number($('duration').value);if(!Number.isFinite(s)||s<4||s>180)throw Error('Escolha duração entre 4 e 180 segundos.');return s}
function draw(){if(!movie)return;movie.draw(time);$('clock').textContent='t = '+time.toFixed(3);$('scrub').value=1000*time/experiment.p.T;const alive=experiment.paths.filter(p=>!MixedEngine.metrics(experiment,p,time).dead).length;$('summary').textContent=`${alive} de ${experiment.p.count} trajetórias vivas no tempo exibido.`}
function playLabel(){$('play').textContent=playing?'Ⅱ Pausar':'▶ Reproduzir'}
function selectedProfile(){return MixedDraw.PROFILES[$('profile').value]}
function profileHint(){const p=selectedProfile();$('formatHint').textContent=`${p.width} × ${p.height}, ${p.fps} fps solicitados, compressão de aproximadamente ${(p.bitrate/1e6).toFixed(1)} Mb/s e sem áudio. MP4 ou WebM conforme o navegador. O Python gera MP4 H.264 com compressão CRF; o tamanho depende das trajetórias e da duração.`}
function generate(){try{duration();const e=MixedEngine.simulate(parameters());experiment=e;movie=MixedDraw.renderer(canvas,e);time=0;playing=true;playLabel();$('error').textContent='';$('end').textContent=e.p.T.toFixed(2);const rates=MixedEngine.boundaryProbabilities(e.p),regime=MixedEngine.regime(e.p);$('rates').textContent=`No zero: P(Δ) = ${rates.kill.toPrecision(4)}; P(1/N) = ${rates.leave.toPrecision(4)}; P(espera) = ${Math.max(0,1-rates.kill-rates.leave).toPrecision(4)}.`;$('regimeBadge').textContent=`${regime} · α = ${e.p.alpha} β = ${e.p.beta}`;$('coeff').textContent=`Probabilidades: A/N^α, B/N^β e 1 − A/N^α − B/N^β. Regime limite indicado: ${regime}. O caso mixed usa α = 2 e β = 1. Início na malha: ${(Math.floor(e.p.x0*e.p.N+.5)/e.p.N).toFixed(4)}.`;draw()}catch(e){$('error').textContent=e.message}}

function download(data,type,name){const blob=data instanceof Blob?data:new Blob([data],{type});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
function results(){return {parameters:experiment.p,alpha:experiment.p.alpha,beta:experiment.p.beta,export_settings:{profile:$('profile').value,...selectedProfile(),marker:'linear visual interpolation; discrete counters'},rng:'Mulberry32 midpoint / per-path seed',local_time_steps:'sum_{j=0}^{m} 1{X_j=0}',zero_hold_steps:'number of completed 0 -> 0 transitions',paths:experiment.paths.map((path,i)=>{const m=MixedEngine.metrics(experiment,path,experiment.p.T);return {trajectory:i+1,steps:m.steps,origin_time:m.origin,local_count:m.localCount,zero_hold_steps:m.zeroHoldSteps,death_step:path.deathStep,death_time:m.death,alive_at_horizon:!m.dead}})}}
$('generate').onclick=generate;
$('play').onclick=()=>{if(!experiment)return;if(time>=experiment.p.T){time=0;playing=true}else playing=!playing;playLabel();draw()};
$('reset').onclick=()=>{time=0;draw()};
$('scrub').oninput=()=>{if(!experiment)return;playing=false;time=experiment.p.T*$('scrub').value/1000;playLabel();draw()};
$('png').onclick=()=>{if(!experiment)return;const output=document.createElement('canvas');output.width=selectedProfile().width;output.height=selectedProfile().height;MixedDraw.renderer(output,experiment).draw(experiment.p.T);output.toBlob(blob=>download(blob,'image/png','mixed_trajetorias.png'))};
$('config').onclick=()=>experiment&&download(JSON.stringify(results(),null,2),'application/json','parametros_e_resultados.json');
$('csv').onclick=()=>{if(!experiment)return;const rows=['trajectory,total_steps,local_time_steps,zero_hold_steps,origin_time,death_step,death_time,alive_at_horizon'];for(const p of results().paths)rows.push([p.trajectory,p.steps,p.local_count,p.zero_hold_steps,p.origin_time,p.death_step??'',p.death_time??'',p.alive_at_horizon].join(','));download(rows.join('\n')+'\n','text/csv','resumo.csv')};
$('record').onclick=()=>{
 if(!experiment||recording)return;
 let seconds;try{seconds=duration()}catch(e){$('error').textContent=e.message;return}
 const mime=['video/mp4;codecs=avc1.42E01E','video/mp4','video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(t=>window.MediaRecorder&&MediaRecorder.isTypeSupported(t));
 if(!mime){$('recordstate').textContent='Gravação indisponível neste navegador. Use o renderizador Python para criar o MP4.';return}
 const output=document.createElement('canvas');output.width=selectedProfile().width;output.height=selectedProfile().height;
 const renderer=MixedDraw.renderer(output,experiment);renderer.draw(0);
 const settings=selectedProfile();
 let stream=output.captureStream(0), videoTrack=stream.getVideoTracks()[0];const manualFrames=typeof videoTrack.requestFrame==='function';if(!manualFrames){stream.getTracks().forEach(t=>t.stop());stream=output.captureStream(settings.fps);videoTrack=stream.getVideoTracks()[0]}let recorder;
 try{recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:settings.bitrate})}catch(e){stream.getTracks().forEach(t=>t.stop());$('recordstate').textContent='Não foi possível iniciar a gravação: '+e.message;return}
 recording=true;playing=false;playLabel();controls.forEach(c=>c.disabled=true);
 const chunks=[];let start=null,aborted=false,frameId,scheduledFrames=0;
 const abort=()=>{if(document.hidden&&recorder.state!=='inactive'){aborted=true;recorder.stop()}};
 document.addEventListener('visibilitychange',abort);
 recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
 const cleanup=()=>{clearTimeout(frameId);stream.getTracks().forEach(t=>t.stop());controls.forEach(c=>c.disabled=false);recording=false;document.removeEventListener('visibilitychange',abort)};
 recorder.onerror=()=>{aborted=true;$('recordstate').textContent='A gravação falhou. Use o renderizador Python.'};
 recorder.onstop=()=>{cleanup();if(aborted){$('recordstate').textContent='Gravação interrompida. Mantenha esta aba visível durante toda a gravação.';return}const ext=mime.includes('mp4')?'mp4':'webm';if(lastVideoURL)URL.revokeObjectURL(lastVideoURL);const blob=new Blob(chunks,{type:mime});lastVideoURL=URL.createObjectURL(blob);const link=$('downloadVideo');link.href=lastVideoURL;link.download='mixed_trajetorias.'+ext;link.textContent='↓ Baixar vídeo final (.'+ext+')';link.hidden=false;link.click();time=experiment.p.T;draw();$('recordstate').textContent=`Vídeo pronto: ${(blob.size/1e6).toFixed(2)} MB, ${settings.width} × ${settings.height}, ${settings.fps} fps solicitados. Só o gráfico e as legendas.`};
 function recordFrame(){if(recorder.state==='inactive')return;const now=performance.now();if(start===null)start=now;const elapsed=(now-start)/1000;time=experiment.p.T*Math.min(1,Math.max(0,(elapsed-.8)/(seconds-2.8)));renderer.draw(time);if(manualFrames)videoTrack.requestFrame();draw();$('recordstate').textContent=`Gravando: ${Math.min(100,Math.floor(100*elapsed/seconds))}%. Mantenha esta aba visível.`;if(elapsed>=seconds){recorder.stop();return}scheduledFrames++;frameId=setTimeout(recordFrame,Math.max(0,start+scheduledFrames*1000/settings.fps-performance.now()))}
 recorder.start(1000);frameId=setTimeout(recordFrame,0);
};
function tick(now){if(experiment&&playing&&!recording){let seconds;try{seconds=duration()}catch{seconds=30}time=Math.min(experiment.p.T,time+Math.min((now-previous)/1000,.15)*experiment.p.T/seconds);if(time>=experiment.p.T){playing=false;playLabel()}draw()}previous=now;requestAnimationFrame(tick)}
$('profile').onchange=profileHint;profileHint();generate();requestAnimationFrame(tick);
