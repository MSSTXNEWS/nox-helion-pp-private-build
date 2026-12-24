/* NOX: живые абстрактные фигуры (WebGL, половинное разрешение) */
(()=>{const T={forms:[1.,.62,.22],formsb:[.82,.86,.95],formsr:[1.,.16,.1]};
/* WEB2: второй WebGL-контекст и тяжёлый шейдер создаются только при выборе темы forms* */
const mk=()=>{
const c=document.createElement('canvas');c.id='nox-forms-bg';c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;display:none';
const gl=c.getContext('webgl',{antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});if(!gl)return;
const fs=`precision highp float;uniform vec2 R;uniform float t;uniform vec3 C;
mat2 r2(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
float tor(vec3 p,float R_,float r){return length(vec2(length(p.xy)-R_,p.z))-r;}
float glow=0.;
float map(vec3 p){
 /* центральное текучее ядро */
 vec3 q=p-vec3(0.,.5,0.);float w=sin(q.x*4.+t*1.3)*sin(q.y*4.-t)*sin(q.z*4.+t*.7);
 float core=length(q)-.85-w*.1;glow+=.012/(.04+abs(core));
 float d=core;
 /* кольца-орбиты */
 vec3 a=q;a.yz*=r2(t*.23+.6);a.xz*=r2(t*.17);d=min(d,tor(a,1.45,.035));
 vec3 b=q;b.xz*=r2(-t*.19+1.);b.xy*=r2(t*.11);b.yz*=r2(1.2);d=min(d,tor(b,1.8,.022));
 /* витые живые фигуры по кругу */
 for(int i=0;i<5;i++){float fi=float(i),an=fi*1.2566+t*.07;
  vec3 s=p-vec3(sin(an)*3.3,0.,cos(an)*3.3);
  s.y-=.25*sin(t*.5+fi*2.);
  s.xz*=r2(s.y*(1.1+.3*sin(t*.3+fi))+t*.35+fi);
  s.x+=.22*sin(s.y*1.7+t*.9+fi);
  float k=clamp((s.y+2.)/4.6,0.,1.);
  float wd=(.5-.42*k)*(1.+.35*sin(s.y*3.-t*1.4+fi));
  vec3 e=abs(vec3(s.x,s.y-.2,s.z))-vec3(wd,2.2,wd*.28);
  float blade=(length(max(e,0.))+min(max(e.x,max(e.y,e.z)),0.))*.55-.04;
  vec3 h=s-vec3(0.,2.85+.15*sin(t+fi),0.);h.xz*=r2(t+fi);
  blade=min(blade,min(tor(h,.3,.035),length(h)-.11));
  d=smin(d,blade,.12);}
 return min(d,p.y+2.);
}
vec3 env(vec3 r){float s=smoothstep(.0,.9,r.y);vec3 c=mix(vec3(.09,.06,.07),vec3(.01,.01,.02),s);
 c+=C*pow(max(0.,1.-abs(r.y-.08)*3.),3.)*.55;c+=vec3(.9,.92,1.)*pow(max(dot(r,normalize(vec3(-.6,.5,-.3))),0.),70.);
 c+=C*pow(max(dot(r,normalize(vec3(.8,.15,.4))),0.),10.)*1.2;return c;}
vec3 nor(vec3 p){vec2 e=vec2(.004,-.004);return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx));}
void main(){
 vec2 u=(2.*gl_FragCoord.xy-R)/min(R.x,R.y);
 float an=sin(t*.06)*.5;vec3 ro=vec3(sin(an)*8.2,1.2,cos(an)*8.2),f=normalize(vec3(0.,.55,0.)-ro),s=normalize(cross(f,vec3(0.,1.,0.))),v=cross(s,f);
 vec3 rd=normalize(f*(R.x<R.y?1.7:2.1)+s*u.x+v*u.y);
 float d=0.,h=1.;for(int i=0;i<70;i++){h=map(ro+rd*d);if(h<.003||d>18.)break;d+=h;}
 float g=glow;vec3 col=env(rd);
 if(d<18.){vec3 p=ro+rd*d,n=nor(p),r=reflect(rd,n);
  col=env(r)*.85+C*pow(1.+dot(rd,n),3.)*.5;
  float cd=length(p-vec3(0.,.5,0.));col+=C*max(dot(n,normalize(vec3(0.,.5,0.)-p)),0.)*2.2/(1.+cd*cd*.45);
  if(p.y<-1.98){float rip=sin(length(p.xz)*5.-t*2.)*.5+.5;col=col*.35+C*rip*.5/(1.+cd*cd*.35);}
  if(cd<1.02){float fl=sin(p.x*5.+t*2.+sin(p.y*6.-t))*sin(p.y*5.-t*1.5+sin(p.z*6.))*sin(p.z*5.+t);
   col=C*(1.1+fl*1.6)+vec3(1.,.9,.7)*pow(max(fl,0.),2.)*1.5;}
  col=mix(col,env(rd),smoothstep(9.,18.,d));}
 col+=C*g*.09;
 col=col/(1.+col*.55);gl_FragColor=vec4(pow(col,vec3(.85)),1.);}`;
const sh=(k,s)=>{const o=gl.createShader(k);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o};
const pr=gl.createProgram();gl.attachShader(pr,sh(35633,'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'));gl.attachShader(pr,sh(35632,fs));gl.linkProgram(pr);
if(!gl.getProgramParameter(pr,gl.LINK_STATUS)){console.error(gl.getProgramInfoLog(pr));return}
gl.useProgram(pr);gl.bindBuffer(34962,gl.createBuffer());gl.bufferData(34962,new Float32Array([-1,-1,3,-1,-1,3]),35044);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,5126,false,0,0);
const U=n=>gl.getUniformLocation(pr,n),uR=U('R'),ut=U('t'),uC=U('C');
const still=(window.OPT&&OPT.still)||matchMedia('(prefers-reduced-motion: reduce)').matches;
let k=0,last=0,q=.55;
const key=()=>document.body.dataset.theme;
const draw=s=>{const col=T[key()]||T.forms;const w=Math.round(innerWidth*q),h=Math.round(innerHeight*q);if(c.width!==w||c.height!==h){c.width=w;c.height=h}gl.viewport(0,0,w,h);gl.uniform2f(uR,w,h);gl.uniform1f(ut,s);gl.uniform3fv(uC,col);gl.drawArrays(4,0,3)};
window.noxFormsBg={draw};
const upd=()=>{const on=key() in T;c.style.display=on?'block':'none';if(on){const core=document.getElementById('nox-core-bg');if(core)core.style.display='none';draw(31)}};
const loop=ms=>{requestAnimationFrame(loop);if(!(key() in T)||document.hidden||still||ms-last<41)return;
 const gap=ms-last;if(last&&gap<200){k=gap>60?k+1:0;if(k>20&&q>.3){q-=.08;k=0}}last=ms;draw(ms/1000)};
const go=()=>{document.body.prepend(c);upd();new MutationObserver(upd).observe(document.body,{attributes:true,attributeFilter:['data-theme']});requestAnimationFrame(loop)};
document.body?go():addEventListener('DOMContentLoaded',go)};
let made=false,ob;const chk=()=>{if(!made&&document.body.dataset.theme in T){made=true;ob.disconnect();mk()}};
const w=()=>{ob=new MutationObserver(chk);ob.observe(document.body,{attributes:true,attributeFilter:['data-theme']});chk()};
document.body?w():addEventListener('DOMContentLoaded',w)})();
