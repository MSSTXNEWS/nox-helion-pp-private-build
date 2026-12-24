/* ядро NOX — фон всех разделов */
(()=>{const c=document.createElement('canvas');c.id='nox-core-bg';c.setAttribute('aria-hidden','true');
c.style.cssText='position:fixed;inset:0;width:100vw;height:100vh;z-index:-2;pointer-events:none';
const still=!!(window.OPT&&OPT.still);const gl=c.getContext('webgl',{antialias:false,powerPreference:'low-power',preserveDrawingBuffer:still});if(!gl)return;
const FS=`precision highp float;uniform vec2 R;uniform float T;
vec3 scr(vec3 a,vec3 b){return 1.-(1.-a)*(1.-clamp(b,0.,1.));}
float h3(vec3 p){p=fract(p*.3183099+vec3(.1,.17,.23));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+1.),f.x),f.y),f.z);}
float f3(vec3 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n3(p);p=p*2.07+vec3(1.3,4.1,2.7);a*=.5;}return s;}
/* K: 0 лава, 1 жидкий металл, 2 жидкое солнце; C1 цвет тела, C2 свечение; I переливы; V жилы */
uniform float K,I,V;uniform vec3 C1,C2;
vec3 film(float t){t=fract(t)*4.;vec3 a=vec3(.85,.42,.14),b=vec3(.36,.09,.42),c=vec3(.05,.13,.30),d=vec3(.92,.70,.30);
 return t<1.?mix(a,b,t):t<2.?mix(b,c,t-1.):t<3.?mix(c,d,t-2.):mix(d,a,t-3.);}
vec3 tone(float t){return mix(C2,film(t),I*.75);}
float surf(vec3 p){vec3 w=vec3(f3(p*1.7+T*.032),f3(p*1.7+5.2-T*.027),f3(p*1.7+9.1));return f3(p*2.6+w*2.2);}
float nz1(float x){return n3(vec3(x,x*.37+4.1,1.7));}
/* отражения студии: тёмный зал, полосы софтбоксов, тёплый пол */
vec3 env(vec3 d){
 float a=exp(-pow((d.x+.62)*4.2,2.))*smoothstep(-.9,-.2,-abs(d.y));
 float b=exp(-pow((d.y+.72)*5.,2.))*smoothstep(1.,.2,abs(d.x));
 float c=exp(-pow((d.x-.78)*7.,2.));
 float fl=smoothstep(.15,.95,d.y);
 return vec3(.035)+vec3(1.,.96,.9)*(a*.95+b*1.15)+C2*(c*.9+fl*.55)+vec3(.12)*pow(max(d.z,0.),3.);}
float flow(vec3 q){vec3 w=vec3(n3(q*1.5+T*.05),n3(q*1.5+4.7-T*.043),n3(q*1.5+8.3+T*.031));
 return n3(q*1.9+w*2.6)+.42*n3(q*3.7+w*3.4-T*.02)+.1*n3(q*9.+w*4.);}
/* кольцо из потоков плазмы: ось хаотично плывёт, струи текут вдоль орбиты. dk=1: чёрная плазма с бледным краем */
vec3 pring(vec3 bg,vec2 v,float R,float r,float fi,float dk){
 float tm=T*.028;float tl=(nz1(tm+fi*7.3)*2.-1.)*2.6+fi*1.25;float sq=1.5+5.*nz1(tm*1.3+fi*13.1);
 vec2 rv=mat2(cos(tl),-sin(tl),sin(tl),cos(tl))*v/R;float side=rv.y*(mod(fi,2.)<.5?1.:-1.);rv.y*=sq;
 float th=atan(rv.y,rv.x),fl=th-T*(.10+.05*fi)*(mod(fi,2.)<.5?1.:-1.);vec2 cs=vec2(cos(fl),sin(fl));
 float wob=(n3(vec3(cs*2.2,tm*4.+fi*5.))-.5)*.34+(n3(vec3(cs*6.,tm*9.+fi))-.5)*.09;
 float rr=1.36+fi*.27+(nz1(tm*.9+fi*3.)-.5)*.22+wob;
 float d=(length(rv)-rr)*R/sqrt(1.+(sq*sq-1.)*pow(rv.y/max(length(rv),.001),2.));
 float back=(side<0.&&r<1.)?0.:1.;float W=R*.05*(.5+1.3*n3(vec3(cs*3.,fi*9.+T*.06)));
 float tur=n3(vec3(cs*7.,d/R*14.+T*.22));float tur2=n3(vec3(cs*19.,d/R*38.-T*.35));
 float x=d+(tur-.5)*W*2.6+(tur2-.5)*W;
 float glow=exp(-x*x/(W*W*2.6));float core=exp(-x*x/(W*W*.10+.6));
 float str=exp(-pow(d-(tur-.5)*W*5.,2.)/(1.+W*.12))*smoothstep(.45,.75,tur2);
 float clump=.25+1.2*smoothstep(.28,.8,n3(vec3(cs*2.6+fi,T*.07)));
 if(dk>.5){bg=mix(bg,vec3(.004,.004,.005),clamp(glow*(.35+1.1*tur)*clump,0.,.96)*back);
  float rim=exp(-pow(abs(x)-W*1.25,2.)/(2.+W*.3))*tur2+str*.6;
  return scr(bg,vec3(.94,.92,.89)*rim*clump*back*.85);}
 vec3 hot=mix(C2*.8,C2*.7+.3,tur);hot=mix(hot,film(fl*.16+fi*.23+T*.012),I*.4*(1.-core));
 bg=scr(bg,hot*glow*(.2+1.2*tur*tur2*2.)*clump*back*.85);
 return scr(bg,mix(C2,vec3(1.),.65)*(core*smoothstep(.3,.8,tur)+str*.55)*clump*back*.9);}
/* v: смещение от центра, R: радиус; bg: что за ядром */
vec3 orb(vec3 bg,vec2 v,float R){
 float ang=atan(v.y,v.x);float wb=1.;
 if(K>.5&&K<1.5)wb=1.+(n3(vec3(cos(ang)*1.8,sin(ang)*1.8,T*.11))-.5)*.11;
 if(K>1.5)wb=1.+(n3(vec3(cos(ang)*3.,sin(ang)*3.,T*.14))-.5)*.035;
 float r=length(v)/(R*wb);float pulse=1.+.05*sin(T*.9)+.025*sin(T*2.2);
 /* корона и лепестки плазмы */
 float t1=f3(vec3(cos(ang)*3.,sin(ang)*3.,r*2.2-T*.28));float t2=f3(vec3(cos(ang)*8.,sin(ang)*8.,r*4.-T*.5));
 float tong=pow(clamp(1.-(r-1.)/(.25+1.5*pow(t1,2.2)),0.,1.),2.6)*step(.985,r)*(.4+1.5*t2);
 bg=scr(bg,tone(t1*2.+T*.05)*tong*(K>.5&&K<1.5?.5:.9)*pulse);
 bg=scr(bg,C2*exp(-max(r-1.,0.)*2.1)*.5*pulse);
 bg=scr(bg,mix(C2,vec3(1.),.6)*exp(-abs(r-1.015)*55.)*.75);
 if(r<1.){vec3 N=vec3(v/(R*wb),sqrt(max(0.,1.-r*r)));
  float c=cos(T*.045),s=sin(T*.045);vec3 q=vec3(c*N.x+s*N.z,N.y,-s*N.x+c*N.z);
  float fr=pow(1.-N.z,2.);vec3 col;
  if(K<.5){
   float e=.012,h0=surf(q),hx=surf(q+vec3(e,0,0)),hy=surf(q+vec3(0,e,0)),hz=surf(q+vec3(0,0,e));
   vec3 g=(vec3(hx,hy,hz)-h0)/e;vec3 B=normalize(N-(g-N*dot(g,N))*.22);
   col=C1*.04+tone(h0*2.6+fr*1.1+T*.014)*(.06+.6*fr)*(.55+.9*smoothstep(.3,.7,h0));
   col+=env(reflect(vec3(0,0,-1),B))*C1*.25;
   float vein=pow(clamp(1.-abs(f3(q*3.3+vec3(h0*2.,0,T*.022))-.5)*7.,0.,1.),3.);
   float vein2=pow(clamp(1.-abs(f3(q*7.+h0*3.)-.5)*9.,0.,1.),4.);
   col+=mix(C2,mix(C2,vec3(1.),.6),vein)*(vein*.95+vein2*.3)*(.25+.75*N.z)*pulse*V;
   col+=C2*pow(r,9.)*.75;}
  else if(K<1.5){
   float e=.02,h0=flow(q),hx=flow(q+vec3(e,0,0)),hy=flow(q+vec3(0,e,0)),hz=flow(q+vec3(0,0,e));
   vec3 g=(vec3(hx,hy,hz)-h0)/e;vec3 B=normalize(N-(g-N*dot(g,N))*.42);
   vec3 rf=reflect(vec3(0,0,-1),B);
   col=env(rf)*C1*(.75+.45*smoothstep(.4,1.,h0));
   col+=film(h0*2.2+B.x*.6+B.y*.4+T*.02)*I*(.08+.5*pow(1.-abs(B.z),1.5));
   col+=vec3(1.,.95,.88)*pow(max(dot(rf,normalize(vec3(-.5,-.6,.62))),0.),90.)*.9;
   float vein=pow(clamp(1.-abs(h0-.78)*9.,0.,1.),3.);col+=C2*vein*V*pulse;
   col+=C2*fr*.55;}
  else{
   /* жидкое солнце: текучая плазма цвета темы, волокна, тёмные пятна, горячие всплески */
   vec3 w=vec3(f3(q*1.5+vec3(0.,T*.075,0.)),f3(q*1.5+5.2-T*.062),f3(q*1.5+9.1+T*.05));
   float h=f3(q*2.2+w*3.1-T*.03),h2=f3(q*4.6+w*4.2+vec3(T*.09,0.,-T*.07)),gr=n3(q*15.+w*5.+T*.22);
   col=mix(C1*.10,C1*.85,smoothstep(.30,.52,h));
   col=mix(col,C2,smoothstep(.50,.66,h));
   col=mix(col,mix(C2,vec3(1.),.75),smoothstep(.64,.78,h));
   float fil=pow(clamp(1.-abs(h2-.5)*6.5,0.,1.),3.);
   col+=mix(C2,vec3(1.),.45)*fil*(.35+.45*smoothstep(.35,.6,h))*pulse;
   col*=.78+.44*gr;
   col*=1.-.55*smoothstep(.46,.30,f3(q*1.7-w*1.4+T*.02));
   col+=film(h*3.+T*.03)*I*.22;
   col*=.72+.28*N.z;
   col+=C2*pow(r,7.)*.9;}
  bg=mix(bg,col,smoothstep(1.,.985,r));}
 for(int i=0;i<4;i++)bg=pring(bg,v,R,r,float(i),0.);
 return bg;}
uniform float S;vec2 SR;
/* тема «Чёрное солнце» */
vec3 blacksun(vec2 p,vec2 C,float R,float m){
 vec2 v=p-C;float r=length(v)/R,ang=atan(v.y,v.x);float pulse=1.+.05*sin(T*1.7)+.03*sin(T*4.1);
 vec2 sp=p/m;float w=f3(vec3(sp*2.4,T*.03));float cl=f3(vec3(sp*3.4+w*2.,T*.05));
 vec3 bg=vec3(.014,.013,.016)+vec3(.30,.29,.30)*exp(-max(r-1.,0.)*.62)*(.45+1.1*cl);
 float s1=f3(vec3(cos(ang)*5.,sin(ang)*5.,r*1.3-T*.12));float s2=f3(vec3(cos(ang)*17.,sin(ang)*17.,r*2.-T*.26));
 float stream=pow(clamp(1.-(r-1.)/(.2+2.2*pow(s1,2.4)),0.,1.),2.4)*(.35+1.7*s2*s2)*step(1.,r);
 bg=scr(bg,vec3(1.,.97,.93)*stream*1.15*pulse);
 bg=scr(bg,vec3(1.,.98,.95)*exp(-max(r-1.,0.)*9.)*.95*pulse*step(.99,r));
 bg=scr(bg,vec3(1.)*exp(-abs(r-1.012)*75.));
 if(r<1.){vec3 N=vec3(v/R,sqrt(max(0.,1.-r*r)));float c=cos(T*.03),s=sin(T*.03);vec3 q=vec3(c*N.x+s*N.z,N.y,-s*N.x+c*N.z);
  float h=surf(q);float fr=pow(r,7.);
  vec3 col=vec3(.002,.002,.003)+vec3(.035,.033,.036)*smoothstep(.45,.75,h)*(1.-r*.6)+mix(vec3(.8),film(h*2.+T*.04),.45)*fr*.33*(.4+h);
  bg=mix(bg,col,smoothstep(1.,.99,r));}
 for(int i=0;i<4;i++)bg=pring(bg,v,R,r,float(i),1.);
 vec2 g=p/(m*.014)+vec2(T*.08,T*.2);vec2 id=floor(g);float k=fract(sin(dot(id,vec2(12.99,78.23)))*43758.5);
 if(k>.975)bg=mix(bg,vec3(0.),exp(-dot(fract(g)-.5,fract(g)-.5)*55.)*.9);
 bg*=1.-.45*dot(p/SR-.5,p/SR-.5);
 bg+=(fract(sin(dot(p+T,vec2(41.3,17.7)))*9137.1)-.5)*.022;
 return bg;}

void main(){SR=R;vec2 p=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y);float m=min(R.x,R.y);
 if(S>.5){vec2 K=vec2(R.x*(R.x>R.y?.68:.55),R.y*(R.x>R.y?.44:.34))+vec2(sin(T*.17),cos(T*.21))*m*.018;gl_FragColor=vec4(blacksun(p,K,m*(R.x>R.y?.21:.23),m),1.);return;}
 vec2 C=vec2(R.x*(R.x>R.y?.70:.62),R.y*.36)+vec2(sin(T*.19),cos(T*.23))*m*.035;float rad=m*(R.x>R.y?.19:.24);
 vec2 sp=p/m;float w=f3(vec3(sp*2.2,T*.035));float cl=f3(vec3(sp*3.1+w*1.8,T*.05));
 vec3 bg=vec3(.006,.005,.008)+tone(w*3.2+sp.x*.3+T*.02)*pow(cl,3.)*.2*exp(-length(p-C)/(m*.95));
 vec2 g=p/(m*.012);vec2 id=floor(g);float k=fract(sin(dot(id,vec2(12.99,78.23)))*43758.5);
 if(k>.985)bg+=C2*exp(-dot(fract(g)-.5,fract(g)-.5)*40.)*(.35+.35*sin(T*2.+k*900.));
 bg=orb(bg,p-C,rad);
 bg+=(fract(sin(dot(p+T,vec2(41.3,17.7)))*9137.1)-.5)*.018;
 gl_FragColor=vec4(bg,1.);}`;
const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o};
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);
if(!gl.getProgramParameter(pr,gl.LINK_STATUS))return console.error(gl.getProgramInfoLog(pr));gl.useProgram(pr);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
const U={};['K','I','V','C1','C2'].forEach(n=>U[n]=gl.getUniformLocation(pr,n));
const core=()=>{const t=window.NOXCORES||{};return t[document.body.dataset.theme]||t.amber||[0,'#d9a45a',0,[1,.9,.8],[1,.45,.1],.3,1]};
const l=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);
const uR=gl.getUniformLocation(pr,'R'),uT=gl.getUniformLocation(pr,'T'),uS=gl.getUniformLocation(pr,'S');let last=0;
function draw(t){const d=Math.min(devicePixelRatio||1,1)*(innerWidth<700?.9:.7),W=Math.round(innerWidth*d),H=Math.round(innerHeight*d);if(c.width!=W||c.height!=H){c.width=W;c.height=H}gl.viewport(0,0,W,H);gl.uniform2f(uR,W,H);gl.uniform1f(uT,t);const m=core();gl.uniform1f(U.K,m[2]);gl.uniform3fv(U.C1,m[3]);gl.uniform3fv(U.C2,m[4]);gl.uniform1f(U.I,m[5]);gl.uniform1f(U.V,m[6]);gl.uniform1f(uS,document.body.dataset.theme==='blacksun'?1:0);gl.drawArrays(gl.TRIANGLES,0,3)}
const slow=matchMedia('(prefers-reduced-motion: reduce)').matches;
/* темы-сцены: неподвижный кадр с медленным наездом вместо ядра */
const sc=document.createElement('div');sc.id='nox-scene-bg';sc.setAttribute('aria-hidden','true');sc.style.cssText='position:fixed;inset:0;z-index:-1;pointer-events:none;display:none;background:center/cover no-repeat';
const scene=()=>{const m=(window.NOXSCENES||{})[document.body.dataset.theme];sc.style.display=m?'block':'none';if(m){sc.style.backgroundImage='linear-gradient(rgba(5,4,7,.30),rgba(5,4,7,.55)),url('+(m[3]&&innerHeight>innerWidth?m[3]:m[2])+')';motes.style.display='block';c.style.display='none';if(!sc.dataset.a&&!still&&!matchMedia('(prefers-reduced-motion: reduce)').matches){sc.dataset.a=1;sc.animate([{transform:'scale(1)'},{transform:'scale(1.12) translateY(-2%)'}],{duration:60000,direction:'alternate',iterations:Infinity,easing:'ease-in-out'})}}};
const motes=document.createElement('canvas');motes.style.cssText='position:absolute;inset:0;width:100%;height:100%';sc.appendChild(motes);
const mx=motes.getContext('2d'),P=Array.from({length:70},()=>({x:Math.random(),y:Math.random(),r:Math.random()*1.8+.4,v:Math.random()*.018+.006,f:Math.random()*6.3}));
let ml=0;const dust=ms=>{requestAnimationFrame(dust);const m=(window.NOXSCENES||{})[document.body.dataset.theme];if(!m||document.hidden||ms-ml<50)return;const dt=Math.min(.1,(ms-ml)/1000);ml=ms;
 const W=motes.width=innerWidth,H=motes.height=innerHeight;for(const p of P){p.y-=p.v*dt;p.x+=Math.sin(ms/2600+p.f)*.00025;if(p.y<-.02){p.y=1.02;p.x=Math.random()}
 mx.globalAlpha=.18+.3*(.5+.5*Math.sin(ms/900+p.f*3));mx.fillStyle=m[1];mx.beginPath();mx.arc(p.x*W,p.y*H,p.r,0,6.3);mx.fill()}};
if(!still&&!matchMedia('(prefers-reduced-motion: reduce)').matches)requestAnimationFrame(dust);
addEventListener('resize',()=>scene());
function loop(ms){requestAnimationFrame(loop);const k=document.body.dataset.theme,on=k==='blacksun'||!!(window.NOXCORES||{})[k];c.style.display=on?'block':'none';if(!on||document.hidden||ms-last<66)return;last=ms;draw(ms/1000)}
/* стекло: плашки и карточки поверх ядра */
const glass=()=>{const keys=['blacksun',...Object.keys(window.NOXCORES||{}),...Object.keys(window.NOXSCENES||{}),...Object.keys(window.NOXFORMS||{})];
const on='body:is('+keys.map(k=>'[data-theme='+k+']').join(',')+')';
const pane=':is(.h05-col,.w,.tl,.card,.m2-n,.h8-card,.kpi,.hm > *,#trust,#foot,#mr,#sheet > div,.s1-card,.dash-card,.stat,form.ask,.h03-h-box)';
return on+'{background:transparent!important}'+on+' section{background-color:transparent!important}'
+on+' '+pane+'{background-color:rgba(18,16,22,.34)!important;-webkit-backdrop-filter:blur(14px) saturate(160%);backdrop-filter:blur(14px) saturate(160%);border:1px solid rgba(255,255,255,.13)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 8px 28px rgba(0,0,0,.35)}'};
const go=()=>{const st=document.createElement('style');
/* темы-сцены: главный блок прозрачный, чтобы картина темы была видна */
const open_=document.createElement('style');open_.textContent=Object.keys(window.NOXSCENES||{}).map(k=>'body[data-theme='+k+'] :is(#start .st-hero,#home .hero){background:linear-gradient(transparent 60%,rgba(5,4,7,.6))!important;box-shadow:none!important}body[data-theme='+k+'] :is(#start .st-hero,#home .hero) > :is(canvas,video,b,i,img,.st-vid){display:none!important}').join('');document.head.appendChild(open_);const hud=(window.NOXHUD||[]).map(k=>'body[data-theme='+k+'] :is(.tl,.card,.h8-card,.kpi,.s1-card,.dash-card,.stat,.hm > *){clip-path:polygon(14px 0,100% 0,100% calc(100% - 14px),calc(100% - 14px) 100%,0 100%,0 14px);border-radius:2px!important;border-color:var(--ac,#35c8ff)!important;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--ac,#35c8ff) 55%,transparent),inset 0 0 22px color-mix(in srgb,var(--ac,#35c8ff) 22%,transparent)!important}').join('')+(window.NOXHUD||[]).map(k=>{const c=(window.NOXCORES[k]||[])[1]||'#35c8ff',b='body[data-theme='+k+']';return b+'::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient('+c+'1f 1px,transparent 1px) 0 0/44px 44px,linear-gradient(90deg,'+c+'1f 1px,transparent 1px) 0 0/44px 44px,repeating-radial-gradient(circle at 50% 42%,transparent 0 58px,'+c+'2b 59px 60px,transparent 61px 96px),radial-gradient(circle at 50% 42%,'+c+'55,transparent 62%)}'+b+'::after{content:"";position:fixed;left:50%;top:42%;width:92vmin;height:92vmin;margin:-46vmin 0 0 -46vmin;z-index:-1;pointer-events:none;border-radius:50%;background:conic-gradient(transparent 0 62%,'+c+'66 92%,transparent 0);-webkit-mask:radial-gradient(circle,transparent 30%,#000 31% 70%,transparent 71%);mask:radial-gradient(circle,transparent 30%,#000 31% 70%,transparent 71%);animation:hudspin 9s linear infinite}'}).join('')+'@keyframes hudspin{to{transform:rotate(360deg)}}@media(prefers-reduced-motion:reduce){body::after{animation:none!important}}';st.textContent=glass()+hud;document.head.appendChild(st);document.body.prepend(c);document.body.prepend(sc);scene();new MutationObserver(scene).observe(document.body,{attributes:true,attributeFilter:['data-theme']});if(still||slow){const once=()=>{const k=document.body.dataset.theme,on=k==='blacksun'||!!(window.NOXCORES||{})[k];c.style.display=on?'block':'none';if(on)draw(still?31:4)};once();new MutationObserver(once).observe(document.body,{attributes:true,attributeFilter:['data-theme']})}else requestAnimationFrame(loop)};
window.noxCoreBg={canvas:c,draw};if(document.body)go();else addEventListener('DOMContentLoaded',go);
})();
