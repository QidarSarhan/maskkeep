(() => {
'use strict';
const $=id=>document.getElementById(id), ar=document.documentElement.lang==='ar', t=(en,arabic)=>ar?arabic:en;
const examples=['4111 1111 1111 1111','SA0380000000608010167519','fake@example.com','egy_sk_test_FAKEFAKE1234'];
const broken='4111 1111 1111 1112', input=$('sample-input'), raw=$('raw'), masked=$('masked');
const canvas=$('stream'), ctx=canvas.getContext('2d'), motion=matchMedia('(prefers-reduced-motion: reduce)');
const logs=['[INFO]  GET /health 200','[DEBUG]  mobile 010 0000 0000','[WARN]  card 4111111111111111','[INFO]  iqama 2000000006','[DEBUG]  fake@example.com','[INFO]  POST /api/v1/events 201','[WARN]  sk-ant-FAKE','[INFO]  IBAN SA0380000000608010167519','[DEBUG]  cache hit','[INFO]  nid 30001010100000','[WARN]  card 5555555555554444','[INFO]  +20 10 0000 0000','[DEBUG]  fictional.customer@example.com','[INFO]  378282246310005','[DEBUG]  worker idle'];
let paused=motion.matches, visible=false, frame=0, last=0, time=0, width=0,height=0,mobile=false,streams=[], pulse=0;
let active, selected=0;
const mono='Consolas,"Courier New",monospace';
const rng=i=>{const v=Math.sin(i*142.385+4.02)*11327.47;return v-Math.floor(v)};
const clamp=v=>Math.max(0,Math.min(1,v));
function prepare(){
  const ratio=Math.min(devicePixelRatio,2);
  width=canvas.clientWidth;height=canvas.clientHeight;mobile=width<=680;
  canvas.width=width*ratio;canvas.height=height*ratio;ctx.setTransform(ratio,0,0,ratio,0,0);
  streams=[];
  const n=mobile?12:16;
  for(let j=-n;j<=n;j++){
    const key=j+48;
    const size=9+Math.floor(rng(key)*7)+(Math.abs(j)%5===0?3:0);
    const records=Array.from({length:6},(_,i)=>{
      const before=logs[Math.floor(rng(115*key+i)*logs.length)];
      return {before,after:MaskKeep.scan(before).output};
    });
    streams.push({j,key,size,speed:32+rng(key+11)*88,lines:[records.map(x=>x.before).join("   ")+"   ",records.map(x=>x.after).join("   ")+"   "]});
  }
  draw();
}
// A row follows a curved path into the scanner. The glyphs to its right
// come from the actual masked records, including unchanged log fragments.
function draw(){
  if(!width)return;
  const w=width,h=height,cx=w/2,cy=h/2;
  ctx.clearRect(0,0,w,h);
  ctx.textBaseline='middle';ctx.textAlign='center';
  const halo=ctx.createRadialGradient(cx,cy,0,cx,cy,w*.48);
  halo.addColorStop(0,'#00eb7955');halo.addColorStop(.47,'#00bd640f');halo.addColorStop(1,'#00bd6400');
  ctx.fillStyle=halo;ctx.fillRect(0,0,w,h);
  for(const row of streams){
    const {j,key,size,speed}=row,step=size*.61;
    const lines=row.lines.slice();
    if(!j && active){lines[0]=active.before+'    ';lines[1]=active.after+'    '}
    const shift=(time*speed+key*43)/step,phase=shift%1;
    const lum=rng(key+31);
    ctx.font=(lum>.58?'700 ':'400 ')+size+'px '+mono;
    ctx.fillStyle=lum>.83?'#8bffd0':lum>.46?'#34ffa0':'#00d884';
    const limit=Math.ceil(cx/step)+1;
    for(let a=-limit;a<=limit;a++){
      const x=cx+(a+phase)*step,d=(x-cx)/cx,u=Math.abs(d);
      const str=lines[+(x>=cx)],k=a-Math.floor(shift)+str.length*256;
      const char=str[(k%str.length+str.length)%str.length];
      if(char===' ')continue;
      const scale=.22+.95*Math.pow(u,1.55);
      const y=cy+j*(mobile?14:12.4)*scale+Math.sin(d*4.9+time*.49+j*.14)*u*24+Math.sin(d*3.5-time*.5)*j*.77;
      let alpha=clamp((cy-Math.abs(y-cy))/46)*(.26+.68*lum)*(.55+.45*u);
      if(mobile)alpha*=(.09+.73*clamp((u-.45)*2.15))*(.55+.45*clamp((u-.58)*4))+.55*clamp(1-Math.abs(y-cy)/42);
      else {
        const safe=clamp((Math.abs(y-cy)-30)/36);
        const ends=clamp((u-.74)*6.2);
        alpha*=.045+.95*Math.max(ends,safe,clamp((.16-u)*9));
        if(y<cy && cy-y<62 && u<.46)alpha*=.38;
      }
      if(alpha<.018)continue;
      ctx.globalAlpha=alpha;
      ctx.fillText(char,x,y);
    }
  }
  // Fast glints and loose characters follow the same focus as the log lines.
  ctx.globalCompositeOperation='lighter';
  for(let i=0;i<(mobile?180:470);i++){
    const seed=rng(i+500), p=((time*(.08+seed*.24)+rng(i+800))%1)*2-1;
    const d=Math.sign(p)*Math.pow(Math.abs(p),1.65);
    const x=cx+d*cx,y=cy+(rng(i+900)-.5)*(h*.67+Math.abs(d)*145)+Math.sin(time+i)*6;
    const intensity=(1-Math.abs(y-cy)/cy);
    if(intensity<=0)continue;
    ctx.globalAlpha=(mobile?.36:.84)*intensity*(.19+.72*seed)*(1-Math.abs(d)*.52);
    ctx.fillStyle=i%4?'#00ed78':'#b5ffe4';
    if(i%5===0){ctx.font=(9+seed*6)+'px '+mono;ctx.fillText('01[]_#*'[i%7],x,y)}
    else ctx.fillRect(x,y,i%6===0?8+seed*29:1+seed*2,1+seed);
  }
  ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';
  if((pulse>0 || time%5<1.2) && !paused && !motion.matches){
    const f=pulse>0?1-pulse:time%5/1.2;
    // Break the focused input into moving glyphs, then emit the detector output.
    const inward=f<.5;
    const particleText=Array.from(inward?active.before:active.after);
    ctx.save();
    ctx.font='bold 14px '+mono;
    for(let j=0;j<particleText.length;j++){
      const phase=clamp((f-.5)*2+(inward?1:0)-j*.008);
      const at=inward?phase:1-phase;
      const spread=(1-at)*(inward?-1:1);
      const x=mobile?cx+(j-particleText.length/2)*11*(1-at):cx+spread*(w*.39-j*4);
      const y=mobile?cy+spread*47:cy+(inward?1:-1)*(42+rng(j+8)*12)*(1-at);
      ctx.fillStyle=inward?'#f0fff8':'#60ff9e';
      ctx.globalAlpha=Math.sin(phase*Math.PI)*.64;
      ctx.fillText(particleText[j],x,y);
    }
    ctx.restore();
    const x=mobile?cx:cx+(f-.5)*w*.9,y=mobile?cy+(f-.5)*174:cy;
    const color=ctx.createRadialGradient(x,y,0,x,y,55);
    color.addColorStop(0,'#43ff9280');color.addColorStop(1,'#00ff9900');
    ctx.fillStyle=color;ctx.fillRect(x-55,y-55,110,110);
  }
}
function tick(now){
  frame=0;
  if(!visible||document.hidden||paused)return;
  if(now-last>=32){
    const dt=Math.min(.08,(now-last)/1000);time+=dt;pulse=Math.max(0,pulse-dt);last=now;
    draw();
  }
  frame=requestAnimationFrame(tick);
}
function schedule(){
  cancelAnimationFrame(frame);
  if(!document.hidden && visible && !paused){last=performance.now();frame=requestAnimationFrame(tick)}
}
function pauseUI(){
  const b=$('pause');
  b.querySelector('span').textContent=paused?t('Play stream','شغّل التدفق'):t('Pause stream','أوقف التدفق');
  b.querySelector('path').setAttribute('d',paused?'M7 4v16l12-8Z':'M8 5v14m8-14v14');
  schedule();
}
$('pause').onclick=()=>{paused=!paused;pauseUI()};
motion.onchange=()=>{paused=motion.matches;pauseUI();draw()};
new IntersectionObserver(([e])=>{visible=e.isIntersecting;schedule()}).observe(canvas);
document.addEventListener('visibilitychange',schedule);
new ResizeObserver(prepare).observe(canvas);
function setLane(el,value){
  const s=Array.from(value.replace(/\s+/gu,' '));
  el.textContent=s.length>26?s.slice(0,25).join('')+'…':s.join('')||'—';
  el.classList.toggle('small',s.length>20);
}
function update(){
  clearTimeout(update.timer);
  const text=input.value, result=MaskKeep.scan(text), span=result.spans[0], test=result.checks[0];
  const before=span?Array.from(text).slice(span.start,span.end).join(''):text,after=span?span.token:text;
  setLane(raw,before);setLane(masked,after);
  active={before:raw.textContent,after:masked.textContent};
  $('recorded-output').textContent=result.output;
  $('expanded').hidden=before===text && Array.from(text).length<=26 && !/[\r\n]/.test(text);
  const math=$('math');
  let msg,fail=false;
  if(test && (!span || test.start===span.start && test.kind===span.type)){
    math.dir='ltr';const card=test.kind==='CARD';
    fail=test.remainder!==(card?0:1);
    const arithmetic=card?'Luhn · '+test.sum+' mod 10 = '+test.remainder:'IBAN · '+test.expanded.slice(0,3)+'…'+test.expanded.slice(-3)+' mod 97 = '+test.remainder;
    msg=arithmetic+(fail?'  ✕ '+(card?t('No card','ليست بطاقة'):t('Invalid','غير صالح')):'  ✓');
    math.title=card?test.parts.join(' + ')+' = '+test.sum:test.expanded+' mod 97 = '+test.remainder;
  }else{
    msg=span?span.type+'  ✓':result.skipped?t('Low confidence · unchanged','ثقة منخفضة · بلا تغيير'):t('No match · unchanged','لا تطابق · بلا تغيير');
    math.title='';math.dir=ar?'rtl':'ltr';
  }
  math.textContent=msg;math.classList.toggle('fail',fail);
  $('status').textContent=msg+' '+(span?span.token:t('Unchanged','دون تغيير'));
  $('flip').querySelector('span').textContent=text===examples[0]?t('Change one digit','غيّر رقمًا واحدًا'):text===broken?t('Restore digit','أعِد الرقم'):t('Reset sample','أعِد المثال');
  $('flip').title=$('flip').textContent;
  document.querySelectorAll('[data-example]').forEach((b,i)=>b.setAttribute('aria-pressed',text===examples[i]||i===0&&text===broken));
  input.style.height='auto';input.style.height=Math.min(170,input.scrollHeight)+'px';
  if(test && test.kind==='CARD' && test.start===(span?.start??test.start) && !motion.matches && !paused){
    const expansion=test.parts.slice(0,3).join('+')+'+…+'+test.parts.at(-1)+' = '+test.sum;
    math.textContent='Luhn · '+expansion;
    clearTimeout(update.timer);
    update.timer=setTimeout(()=>{if(input.value===text)math.textContent=msg},720);
  }
  if(!paused && !motion.matches){
    pulse=1;
    for(const el of [raw,masked])el.animate([{transform:'translateX(-14px)',opacity:.5},{transform:'translateX(0)',opacity:1}],{duration:340,delay:el===raw?0:95,easing:'ease-out'});
  }
  draw();
}
input.oninput=update;window.addEventListener('resize',()=>{input.style.height='auto';input.style.height=Math.min(170,input.scrollHeight)+'px'});
document.querySelectorAll('[data-example]').forEach((b,i)=>b.onclick=()=>{selected=i;input.value=examples[i];update()});
$('flip').onclick=()=>{input.value=input.value===examples[0]?broken:input.value===broken?examples[0]:examples[selected];update()};
const menu=$('menu');
function close(){menu.setAttribute('aria-expanded','false');$('nav').classList.remove('open')}
menu.onclick=()=>menu.setAttribute('aria-expanded',$('nav').classList.toggle('open'));
$('nav').onclick=close;
document.addEventListener('keydown',e=>{if(e.key==='Escape' && $('nav').classList.contains('open')){close();menu.focus()}});
function choose(id){
  document.querySelectorAll('.tabs button').forEach(tab=>{
    const on=tab.getAttribute('aria-controls')===id;
    tab.setAttribute('aria-pressed',on);$(tab.getAttribute('aria-controls')).hidden=!on;
  });
}
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>choose(b.getAttribute('aria-controls')));
function linked(){
  if(/^#(panel|tab)-\d$/.test(location.hash))choose(location.hash.slice(1).replace('tab-','panel-'));
}
window.addEventListener('hashchange',linked);linked();
document.querySelectorAll('.copy').forEach(b=>b.onclick=async()=>{
  const value=b.closest('.clip,#expanded').querySelector('pre').textContent;
  try{await navigator.clipboard.writeText(value)}
  catch{
    const helper=document.createElement('textarea');helper.value=value;helper.className='sr';
    document.body.append(helper);helper.select();const ok=document.execCommand('copy');helper.remove();b.focus();
    if(!ok){$('status').textContent=t('Copy failed','تعذّر النسخ');return}
  }
  b.querySelector('path').setAttribute('d','M4 12l5 5L20 6');$('status').textContent=t('Copied','تم النسخ');
  setTimeout(()=>b.querySelector('path').setAttribute('d','M9 8h11v13H9zM5 16H3V3h11v2'),1400);
});
pauseUI();update();prepare();
})();