/* живой кадр: фото + маска неба + WebGL-шейдер (небо, ядро NOX, знамёна, туман, искры) */
window.noxLiveHero=function(box,photo,maskSrc,opt){
 opt=opt||{};const c=document.createElement('canvas');c.className='nox-live';
 c.style.cssText='position:absolute;inset:0;width:100%;height:100%;display:block;pointer-events:none';
 const gl=c.getContext('webgl',{antialias:false,powerPreference:'low-power',preserveDrawingBuffer:!!opt.still});if(!gl)return null;
 const VS='attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
 const FS=`precision highp float;
uniform sampler2D P,M;uniform float S;uniform vec2 R;uniform float T;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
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
vec3 darksun(vec3 bg,vec2 v,float R){float r=length(v)/R,a=atan(v.y,v.x);
 float s=f3(vec3(cos(a)*9.,sin(a)*9.,r*1.6-T*.6));
 bg=scr(bg,vec3(1.,.97,.93)*(pow(clamp(1.-(r-1.)/(.2+2.*s*s),0.,1.),2.4)*step(1.,r)*(.4+s)+exp(-abs(r-1.01)*40.)));
 bg=mix(bg,vec3(.003),smoothstep(1.,.97,r));
 for(int i=0;i<4;i++)bg=pring(bg,v,R,r,float(i),1.);
 return bg;}
vec2 core(){return vec2(800.+sin(T*.11)*70.+sin(T*.29)*14.,500.+sin(T*.15)*75.+cos(T*.37)*9.);}
float sky(vec2 q){return texture2D(M,q/vec2(1600.,900.)).r;}
vec3 banner(vec3 col,vec2 q,float x0,float ph){
 float ys=(q.y-120.)/420.;if(ys<-.02||ys>1.05)return col;
 float k=clamp(ys,0.,1.);
 float sw=(sin(T*1.7+ys*4.+ph)*16.+sin(T*3.1+ys*9.+ph)*5.)*k;
 float u=(q.x-x0-sw)/84.+.5;float notch=1.-.09*clamp(1.-abs(u-.5)*2.,0.,1.);
 float sh=smoothstep(.62,.3,abs((q.x-x0-sw-16.)/84.))*step(0.,ys)*step(ys,1.-.09*clamp(1.-abs((q.x-x0-sw-16.)/84.)*2.,0.,1.));col*=1.-.4*sh;
 float m=smoothstep(0.,.02,u)*smoothstep(1.,.98,u)*step(0.,ys)*smoothstep(notch+.003,notch-.003,ys);
 float fold=.62+.38*sin(u*17.+ys*3.2+ph+sin(T*.9+ys*4.+ph)*2.2*k)+.16*sin(u*41.-ys*7.+sin(T*.6+ys*5.)*1.6*k);
 vec3 b=vec3(.36,.045,.032)*fold*(1.15-.45*k)*(.9+.2*n(q*.7));
 vec2 l=vec2((u-.5)*84.,q.y-271.);float e=max(1.-smoothstep(2.,3.5,abs(length(l)-23.)),max(step(abs(l.x),2.)*step(abs(l.y),52.),step(abs(abs(u-.5)-.43),.018)));
 b=mix(b,vec3(.72,.56,.38)*fold*.85,e);
 col=mix(col,b,m);
 float rod=step(abs(q.x-x0),52.)*(1.-smoothstep(2.,3.,abs(q.y-120.)));return mix(col,vec3(.62,.42,.2),rod);}
void main(){
 vec2 uv=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y);
 float s=max(R.x/1600.,R.y/900.);vec2 q=(uv-R*.5)/s+vec2(800.,min(450.,70.+R.y/(2.*s)));
 vec2 C=core();float d=length((q-C)*vec2(1.,1.05));float pulse=1.+.09*sin(T*2.3)+.06*n(vec2(T*5.,0.));
 vec3 amb=mix(C2,vec3(1.,.8,.6),.12);
 /* небо */
 vec2 sp=q/260.;float w=fbm(sp*1.4+vec2(T*.05,-T*.02));
 float cl=fbm(vec2(sp.x*1.1+T*.07,sp.y*2.2)+w*1.3);
 vec3 bg=mix(vec3(.010,.008,.012),vec3(.17,.085,.055),smoothstep(100.,820.,q.y));
 bg=mix(bg,mix(C2*.45,tone(w*3.+T*.03)*.5,.35),smoothstep(.45,.85,cl)*exp(-d/520.));
 bg*=.75+.5*cl;
 /* ядро */
 vec2 v=q-C;float ang=atan(v.y,v.x),r=length(v);float ball=step(r,88.);
 bg=scr(bg,amb*exp(-d/190.)*.8*pulse);
 if(S<.5)bg=orb(bg,v,88.);else bg=darksun(vec3(dot(bg,vec3(.333)))*.55,v,74.);
 /* камень поверх неба */
 float m=sky(q);vec3 ph=texture2D(P,q/vec2(1600.,900.)).rgb;
 float near=exp(-d/300.)*pulse;
 vec3 st=pow(ph,vec3(1.45))*(.5+.55*near*amb)+ph*amb*near*.2;
 float rim=clamp((sky(q+normalize(C-q+.001)*7.)-m),0.,1.);
 st=scr(st,amb*rim*exp(-d/380.)*1.25*pulse);
 vec3 col=mix(st,bg,m);
 /* живые лучи из-за камня */
 float ray=0.;vec2 p=q;vec2 step_=(C-q)/28.;float jit=h(q+fract(T));p+=step_*jit;
 for(int i=0;i<28;i++){p+=step_;ray+=sky(p)*smoothstep(150.,30.,length(p-C))*(1.-float(i)/60.);}
 float beam=.75+.5*fbm(vec2(ang*7.+T*.25,T*.1));
 col=scr(col,amb*ray/14.*beam*pulse*(1.-ball*m)*mix(.35,1.,m));
 if(S>.5)col=mix(col,vec3(dot(col,vec3(.3,.55,.15))),.92);
 col=banner(col,q,440.,0.);col=banner(col,q,1180.,2.4);
 /* туман */
 float f=exp(-pow((q.y-800.)/120.,2.))*smoothstep(.25,.85,fbm(vec2(q.x/230.-T*.12,q.y/80.)));
 col=mix(col,vec3(.42,.24,.13)*(.55+near*.8),f*.75);
 float f2=exp(-pow((q.y-890.)/90.,2.))*fbm(vec2(q.x/150.+T*.2,q.y/60.-T*.05));
 col=mix(col,vec3(.07,.045,.035),clamp(f2*1.4,0.,.85));
 /* искры */
 for(int i=0;i<3;i++){float fi=float(i);float sc=46.+fi*31.;vec2 g=q+vec2(sin(T*.6+q.y/90.+fi)*22.-T*(9.+fi*6.),T*(34.+fi*27.));
  vec2 id=floor(g/sc),f_=fract(g/sc)-.5;float k=h(id+fi*7.3);if(k>.8){vec2 o=(vec2(h(id+1.3),h(id+4.1))-.5)*.7;
  float dd=length((f_-o)*sc*vec2(1.,.7));float tw=.5+.5*sin(T*6.*k+k*40.);
  col=scr(col,vec3(1.,.55,.18)*exp(-dd*dd/(2.+fi*1.6))*tw*smoothstep(80.,520.,q.y)*1.3);}}
 col*=1.-.4*dot((q/vec2(1600.,900.)-.5)*1.4,(q/vec2(1600.,900.)-.5)*1.4);
 col+=(h(uv+fract(T*7.))-.5)*.028;
 gl_FragColor=vec4(col,1.);}`;
 const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;};
 const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,VS));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);
 if(!gl.getProgramParameter(pr,gl.LINK_STATUS)){console.error(gl.getProgramInfoLog(pr));return null;}gl.useProgram(pr);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 const l=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);
 const uR=gl.getUniformLocation(pr,'R'),uT=gl.getUniformLocation(pr,'T'),uS=gl.getUniformLocation(pr,'S');let ready=0,vis=true,last=0;
 const tex=(src,u,name)=>{const i=new Image();i.onload=()=>{gl.activeTexture(gl.TEXTURE0+u);const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,i);for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  gl.uniform1i(gl.getUniformLocation(pr,name),u);if(++ready==2){const a=box.querySelector(opt.after||'video');a?a.after(c):box.prepend(c);c.dataset.ready=1;opt.onready&&opt.onready();if(opt.still)draw(0);else requestAnimationFrame(loop);}};i.src=src;};
 function draw(t){const w=box.clientWidth,hh=box.clientHeight,dpr=Math.min(devicePixelRatio||1,opt.dpr||1.5);
  const W=Math.max(1,Math.round(w*dpr)),H=Math.max(1,Math.round(hh*dpr));if(c.width!=W||c.height!=H){c.width=W;c.height=H;}
  gl.viewport(0,0,W,H);gl.uniform2f(uR,W,H);gl.uniform1f(uT,t);const N=window.NOXCORES||{},k=document.body.dataset.theme,m=N[k]||N.amber||[0,'',0,[1,.9,.8],[1,.45,.1],.3,1];gl.uniform1f(gl.getUniformLocation(pr,'K'),m[2]);gl.uniform3fv(gl.getUniformLocation(pr,'C1'),m[3]);gl.uniform3fv(gl.getUniformLocation(pr,'C2'),m[4]);gl.uniform1f(gl.getUniformLocation(pr,'I'),m[5]);gl.uniform1f(gl.getUniformLocation(pr,'V'),m[6]);gl.uniform1f(uS,document.body.dataset.theme==='blacksun'?1:0);gl.drawArrays(gl.TRIANGLES,0,3);}
 function loop(ms){if(!c.isConnected)return;requestAnimationFrame(loop);if(!vis||document.hidden||ms-last<32)return;last=ms;draw(matchMedia('(prefers-reduced-motion: reduce)').matches?4:ms/1000);}
 new IntersectionObserver(e=>vis=e[0].isIntersecting).observe(box);
 tex(photo,0,'P');tex(maskSrc,1,'M');
 return {canvas:c,draw};
};
/* подключение к главным экранам */
(()=>{const go=()=>document.querySelectorAll('#start .st-hero, #home .hero').forEach(h=>{if(h.dataset.live)return;h.dataset.live=1;
 window.noxLiveHero(h,'pics/live_gate.jpg','pics/live_mask.jpg',{after:'.st-vid, video, b',onready:()=>h.querySelectorAll('video').forEach(v=>{v.pause();v.removeAttribute('src');v.remove();})});});
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();addEventListener('load',go);})();
