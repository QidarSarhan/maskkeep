(() => {
'use strict';
const $=id=>document.getElementById(id), c=$('c'), g=c.getContext('2d');
const ar=document.documentElement.lang==='ar', t=(en,arabic)=>ar?arabic:en;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const values=['fake@example.com','sk-ant-FAKE','010 0000 0000','+20 10 0000 0000','0500000000','egy_sk_test_FAKEFAKE1234'];
const clean=['GET /health 200','cache hit','worker idle','POST /api/v1/events 201','db pool ok','metrics flushed'];
let w,h,state,rows,sparks,focus,visible=false,raf=0,last=0,notice,clock=0;
const rand=array=>array[Math.floor(Math.random()*array.length)];
const clamp=(a,b,x)=>Math.min(b,Math.max(a,x));
function reset(){
  state={score:0,streak:0,combo:1,wave:1,leaks:0,hits:0,misses:0,comboLeft:0,cooldown:0,spawn:1.2,running:false,paused:false};
  rows=[];sparks=[];notice=null;focus={x:w/2,y:h*.66};
  for(let i=0;i<4;i++)spawn(h-36-i*Math.min(76,(h-168)/3),i!==1);
  hud();
}
function hud(){
  const s=state;
  $('sc').textContent=s.score;$('wv').textContent=s.wave;$('hp').textContent=s.leaks+'/3';$('cb').textContent='×'+s.combo;
  $('pause').textContent=s.paused?t('Resume','متابعة'):t('Pause','إيقاف');
  $('pause').setAttribute('aria-pressed',s.paused);
  $('pause').disabled=!s.running;$('start').disabled=s.running;
  $('stamp').disabled=$('aim').disabled=!s.running||s.paused;
  $('start').querySelector('span').textContent=s.over?t('Retry','أعد اللعب'):t('Start','ابدأ');
  $('live').textContent=t('Score ','النقاط ')+s.score+t(', leaks ', '، التسريبات ')+s.leaks+(s.over?t('. Game over.','، انتهت الجولة'):'');
}
function spawn(y,has=Math.random()<.7){
  const count=has?(w>830?1+Math.floor(Math.random()*3):1):0;
  const tokens=Array.from({length:count},()=>({value:rand(values),masked:false}));
  const text=rand(clean),slot=w/(count+1);
  tokens.forEach((token,i)=>{
    token.width=Math.min((count===1?w-36:slot-14),token.value.length*(w<620?8:9.5)+26);
    token.x=count>1?slot*(i+1):clamp(token.width/2+12,w-token.width/2-12,(.24+Math.random()*.57)*w);
  });
  rows.push({tokens,text,y});
}
function aim(){
  const target=rows.filter(row=>row.y>70&&row.y<h&&row.tokens.some(tok=>!tok.masked)).sort((a,b)=>a.y-b.y)[0];
  if(!target)return;
  focus={x:target.tokens.find(tok=>!tok.masked).x,y:target.y};stamp();
}
function comboEnd(){state.combo=1;state.streak=0;state.comboLeft=0}
function effect(x,y,label,good){
  notice={label,x,y,life:.64,good};
  if(reduced.matches)return;
  for(let i=0;i<25;i++){
    const a=Math.random()*Math.PI*2,v=50+Math.random()*155;
    sparks.push({x,y,vx:v*Math.cos(a),vy:v*Math.sin(a),life:.48,good});
  }
}
function stamp(){
  const s=state;
  if(!s.running||s.paused||s.cooldown>0)return;
  s.cooldown=.15;
  let hits=0;
  for(const row of rows)for(const tok of row.tokens){
    if(!tok.masked && Math.abs(focus.x-tok.x)<tok.width/2+Math.min(90,w*.12) && Math.abs(focus.y-row.y)<36){
      tok.masked=true;hits++;
    }
  }
  if(!hits){
    s.misses++;s.score=Math.max(0,s.score-25);comboEnd();effect(focus.x,focus.y,t('Miss','خطأ'),false);
  }else{
    s.hits++;s.streak++;s.combo=Math.min(12,1+Math.floor(s.streak/3));s.comboLeft=2;
    s.score+=10*s.combo;effect(focus.x,focus.y,'+'+10*s.combo,true);
    if(s.wave<10&&s.hits>=s.wave*8){s.wave++;effect(w/2,h/2,t('Wave ','الموجة ')+s.wave,true)}
  }
  hud();draw();
}
function update(dt){
  const s=state;
  s.cooldown-=dt;
  if(s.comboLeft>0 && (s.comboLeft-=dt)<=0){comboEnd();hud()}
  for(const row of rows){
    row.y-=dt*(48+(s.wave-1)*6);
    if(row.y<=72)for(const token of row.tokens)if(!token.masked){
      token.masked=true;s.leaks++;comboEnd();effect(token.x,78,t('Leak','تسرّب'),false);
      if(s.leaks>=3){
        const acc=Math.round(100*s.hits/Math.max(1,s.hits+s.misses));
        s.over={acc,grade:acc>=95?'A':acc>=85?'B':acc>=70?'C':'D'};s.running=false;hud();return;
      }
      hud();
    }
  }
  rows=rows.filter(r=>r.y>20);
  if((s.spawn-=dt)<=0){spawn(h+24);s.spawn=Math.max(.5,1.2-(s.wave-1)*.08)}
  for(const p of sparks){p.x+=p.vx*dt;p.y+=p.vy*dt;p.life-=dt}
  sparks=sparks.filter(p=>p.life>0);
  if(notice)notice.life-=dt;
}
function box(x,y,a,b,r,fill,line){
  g.beginPath();g.roundRect(x,y,a,b,r);
  if(fill){g.fillStyle=fill;g.fill()}
  if(line){g.strokeStyle=line;g.stroke()}
}
function label(text,x,y,size,color,max=w-20,font='Consolas,monospace'){
  g.direction=/[\u0600-\u06ff]/.test(text)?'rtl':'ltr';g.font='bold '+size+'px '+font;g.fillStyle=color;g.textAlign='center';g.textBaseline='middle';g.fillText(text,x,y,max);
}
function draw(){
  const s=state,green='#39ffa2',white='#f5fff9',ui='Space,Vazir,sans-serif';
  g.fillStyle='#001611';g.fillRect(0,0,w,h);
  g.fillStyle='#174035';
  for(let x=14;x<w;x+=24)for(let y=20;y<h;y+=24)g.fillRect(x,y,1.6,1.6);
  g.save();g.beginPath();g.rect(0,60,w,h-60);g.clip();
  for(const row of rows){
    const y=reduced.matches?Math.round(row.y/14)*14:row.y;
    box(10,y-23,w-20,46,4,'#06261ff2','#154338');
    // Fill only the free intervals between live targets with complete log fragments.
    let left=20;
    for(const item of [...row.tokens,{x:w-12,width:0}]){
      const end=item.x-item.width/2-8;
      const pool=['[INFO]  '+row.text,row.text,'[INFO]','OK'];
      g.font='bold 14px Consolas,monospace';
      while(left<end){
        const part=pool.find(v=>g.measureText(v).width<=end-left);
        if(!part)break;
        const len=g.measureText(part).width;
        label(part,left+len/2,y,14,'#94bcac',end-left);
        left+=len+30;
      }
      left=item.x+item.width/2+10;
    }
    for(const token of row.tokens){
      const a=token.width;
      if(token.masked){box(token.x-a/2,y-19,a,38,5,'#00140d','#247855');label('[REDACTED]',token.x,y,14,green,a-12)}
      else{
        g.shadowColor='#00ff8d77';g.shadowBlur=15;
        box(token.x-a/2,y-19,a,38,6,green);g.shadowBlur=0;
        label(token.value,token.x,y,16,'#001b10',a-12);
      }
    }
  }
  g.restore();
  g.fillStyle='#0b412e';g.fillRect(0,0,w,60);
  label(t('AI prompt','رسالة النموذج'),w/2,29,18,white,w-16,ui);
  g.fillStyle=green;g.fillRect(0,58,w,2);
  for(let x=14;x<w;x+=20)g.fillRect(x,51,2,6);
  if(s.running){
    const a=Math.min(90,w*.12);
    g.lineWidth=2;box(focus.x-a,focus.y-19,a*2,38,5,'#ffffff14',white);g.lineWidth=1;
    label('+',focus.x,focus.y,22,white);
  }
  for(const p of sparks){g.globalAlpha=p.life*2;g.fillStyle=p.good?green:'#ffba83';g.fillRect(p.x,p.y,4,4)}
  g.globalAlpha=1;
  if(notice&&notice.life>0)label(notice.label,clamp(55,w-55,notice.x),notice.y<130?notice.y+34:Math.max(76,notice.y-36-(reduced.matches?0:25*(.64-notice.life))),21,notice.good?white:'#ffba83',w-24,ui);
  if(!s.running||s.paused){
    g.fillStyle='#001510a6';g.fillRect(0,0,w,h);
    box(12,h/2-66,w-24,132,12,'#062e23f7','#268c5f');
    label(s.paused?t('Paused','متوقّف'):s.over?t('Game over','انتهت الجولة'):t('Redaction Relay','سباق الإخفاء'),w/2,h/2-17,Math.min(38,w/11),green,w-50,ui);
    const sub=s.over?t('Accuracy ','الدقة ')+s.over.acc+'%   ·   '+t('Grade ','التقدير ')+s.over.grade:s.paused?t('Press P to resume','اضغط P للمتابعة'):t('Press Enter or tap Start','اضغط Enter أو زر ابدأ');
    label(sub,w/2,h/2+28,17,white,w-45,ui);
  }
}
function frame(ts){
  raf=0;if(!visible||document.hidden||!state.running||state.paused)return;
  const dt=Math.min(.05,(ts-last)/1000);last=ts;update(dt);clock+=dt;
  if(!reduced.matches || clock>.2 || !state.running){draw();clock=0}
  if(state.running)raf=requestAnimationFrame(frame);
}
function resumeFrame(){
  cancelAnimationFrame(raf);last=performance.now();
  if(state.running&&visible&&!document.hidden&&!state.paused)raf=requestAnimationFrame(frame);
}
function start(){if(state.running)return;reset();state.running=true;hud();draw();c.focus({preventScroll:true});resumeFrame()}
function pause(){if(!state.running)return;state.paused=!state.paused;hud();draw();resumeFrame()}
function move(e){
  if(!state.running||state.paused)return;
  const rect=c.getBoundingClientRect();focus={x:e.clientX-rect.left,y:e.clientY-rect.top};draw();
}
c.onpointermove=move;c.onpointerdown=e=>{move(e);stamp()};
$('start').onclick=start;$('pause').onclick=pause;$('stamp').onclick=stamp;$('aim').onclick=aim;
window.addEventListener('keydown',e=>{
  if(['BUTTON','A'].includes(e.target.tagName)&&['Enter',' '].includes(e.key))return;
  if(e.key==='Enter')return start();
  const k=e.key.toLowerCase();
  if(k==='p')return pause();
  if(!state.running||state.paused)return;
  if(k===' '){e.preventDefault();return stamp()}
  const delta={arrowleft:[-24,0],arrowright:[24,0],arrowdown:[0,24],arrowup:[0,-24],a:[-24,0],d:[24,0],s:[0,24],w:[0,-24]}[k];
  if(delta){e.preventDefault();focus.x=clamp(12,w-12,focus.x+delta[0]);focus.y=clamp(65,h-10,focus.y+delta[1]);draw()}
});
function resize(){
  const oldW=w,oldH=h,dpr=Math.min(2,devicePixelRatio);
  w=c.clientWidth;h=c.clientHeight;c.width=w*dpr;c.height=h*dpr;g.setTransform(dpr,0,0,dpr,0,0);
  if(!state||!state.running&&!state.over)reset();
  else {for(const row of rows){row.y*=h/oldH;for(const tok of row.tokens){tok.x*=w/oldW;tok.width=Math.min(row.tokens.length===1?w-36:w/(row.tokens.length+1)-14,tok.width*w/oldW)}}
    focus.x*=w/oldW;focus.y*=h/oldH}
  draw();
}
resize();new ResizeObserver(resize).observe(c);
document.fonts.ready.then(draw);
new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;resumeFrame()}).observe(c);
document.addEventListener('visibilitychange',resumeFrame);
window.__LW={act:stamp,start,state:()=>({score:state.score,combo:state.combo,wave:state.wave,leaks:state.leaks,hits:state.hits})};
})();