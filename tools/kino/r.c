/* кинокадры NOX: чёрное солнце, монолиты, дымка. SDF raymarch, один ключевой свет. usage: r seed type out.ppm W H */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct{float x,y,z;}v3;
static inline v3 V(float x,float y,float z){return (v3){x,y,z};}
static inline v3 add(v3 a,v3 b){return V(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline v3 sub(v3 a,v3 b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline v3 mul(v3 a,float s){return V(a.x*s,a.y*s,a.z*s);}
static inline float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline v3 nrm(v3 a){return mul(a,1.f/sqrtf(dot(a,a)+1e-20f));}
static int T; static float S,SEED;
static inline float hsh(float a,float b){union{float f;unsigned u;}x={a+0.f},y={b+0.f};unsigned h=x.u*0x9E3779B1u^(y.u+(unsigned)(SEED*7919))*0x85EBCA77u;h^=h>>15;h*=0x2C1B3C6Du;h^=h>>13;h*=0x297A2D39u;h^=h>>16;return (h>>8)*(1.f/16777216.f);}
static float noise(float x,float y){float ix=floorf(x),iy=floorf(y),fx=x-ix,fy=y-iy;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
 float a=hsh(ix,iy),b=hsh(ix+1,iy),c=hsh(ix,iy+1),d=hsh(ix+1,iy+1);return a+(b-a)*fx+(c-a)*fy+(a-b-c+d)*fx*fy;}
static float fbm(float x,float y){float s=0,a=.5f;for(int i=0;i<5;i++){s+=a*noise(x,y);x*=2.03f;y*=2.03f;a*=.5f;}return s;}
static inline float box(v3 p,v3 b){v3 q=V(fabsf(p.x)-b.x,fabsf(p.y)-b.y,fabsf(p.z)-b.z);v3 m=V(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0));return sqrtf(dot(m,m))+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0);}
/* монолит с сужением, горизонтальными швами и вертикальными нишами */
static float slab(v3 p,float w,float h,float d){float t=1.f-.35f*fminf(fmaxf(p.y/h,0),1);float b=box(V(p.x,p.y-h*.5f,p.z),V(w*t,h*.5f,d*t))-.04f;
 float g=fabsf(fmodf(p.y+40.f,1.3f)-.65f)-.6f; b=fmaxf(b,fminf(g,b+.07f));
 float fx=fabsf(fmodf(p.x+40.f,.9f)-.45f); b=fmaxf(b,-fmaxf(fx-.11f,fmaxf(b+.16f,fabsf(p.y-h*.45f)-h*.32f)));return b;}
static float map(v3 p){
 float g=p.y+ (p.z>2?0:0) - .04f*noise(p.x*.7f,p.z*.7f);
 float d=g;
 if(T==0){ /* ущелье монолитов */
  float cz=7.f,i=floorf(p.z/cz); for(int k=-1;k<=1;k++){float j=i+k; if(j<0)continue; for(int s=-1;s<=1;s+=2){float h=5+13*hsh(j,s),x=s*(5.5f+4*hsh(j,s+3)+j*.25f);
   d=fminf(d,slab(V(p.x-x,p.y,p.z-(j+.5f)*cz),1.2f+hsh(j,s+5),h,1.4f+hsh(j,s+7)));}}
 }else if(T==1){ /* колоннада зала */
  float cz=4.2f; float z=p.z-cz*floorf(p.z/cz+.5f); float x=fabsf(p.x)-4.6f;
  d=fminf(d,fmaxf(sqrtf(x*x+z*z)-.62f+.035f*cosf(atan2f(z,x)*16),p.y-11));
  d=fminf(d,box(V(x,p.y-11.4f,p.z),V(1.1f,.45f,400)));
  d=fminf(d,box(V(x,p.y-.3f,z),V(.95f,.3f,.95f)));
  d=fminf(d,box(V(fabsf(p.x)-9.5f,p.y-6,p.z),V(.4f,6,400)));
 }else if(T==2){ /* город-крепость: ступенчатые башни */
  float c=6.f,ix=floorf(p.x/c+.5f),iz=floorf(p.z/c+.5f); v3 q=V(p.x-c*ix,p.y,p.z-c*iz); float r=hsh(ix,iz);
  float h=(fabsf(ix)<1.5f&&iz<4)?.6f:1.5f+11*r*r+(iz>6?4*r:0);
  float b=slab(q,1.6f,h,1.6f); b=fminf(b,slab(V(q.x,q.y-h,q.z),.7f,h*.35f,.7f)); b=fminf(b,box(V(q.x,q.y-h*1.35f,q.z),V(.05f,h*.18f,.05f)));
  d=fminf(d,fminf(b,c*.5f-fmaxf(fabsf(q.x),fabsf(q.z))+.6f));
 }else if(T==3){ /* кольцо-портал и лестница */
  float R=6.2f; v3 q=V(p.x,p.y-6.4f,p.z-24); float l=sqrtf(q.x*q.x+q.y*q.y)-R;
  float a=atan2f(q.y,q.x); float ring=fmaxf(fabsf(l)-.95f-.12f*(fmodf(a+10.f,.3927f)<.2f),fabsf(q.z)-.75f);
  d=fminf(d,ring); d=fminf(d,fmaxf(fabsf(l+1.25f)-.09f,fabsf(q.z)-.2f));
  for(int k=0;k<7;k++) d=fminf(d,box(V(p.x,p.y-k*.17f,p.z-(17+k*.75f)),V(5.f-k*.35f,.17f,.45f)));
  for(int s=-1;s<=1;s+=2)for(int k=0;k<4;k++) d=fminf(d,slab(V(p.x-s*(10+k*3.2f),p.y,p.z-(18+k*6)),.9f,9+3*k+4*hsh(k,s),.9f));
 }else{ /* статуя-обелиск и ряды стражи */
  v3 q=V(p.x,p.y,p.z-34);
  d=fminf(d,slab(q,4.2f,5,3.5f)); d=fminf(d,slab(V(q.x,q.y-5,q.z),1.9f,12,1.5f)); float hx=q.x,hy=q.y-18.3f;
  d=fminf(d,(fabsf(hx)*.9f+fabsf(hy)*.6f+fabsf(q.z)-1.9f)*.6f);
  d=fminf(d,box(V(fabsf(q.x)-2.6f,q.y-11,q.z),V(.35f,4.5f,.5f)));
  if(p.z>6&&p.z<27&&fabsf(p.x)>1.6f&&fabsf(p.x)<15){float c=1.15f,ix=floorf(p.x/c),iz=floorf(p.z/c); v3 m=V(p.x-(ix+.5f)*c,p.y,p.z-(iz+.5f)*c);
   float h=.95f+.12f*hsh(ix,iz); float fig=box(V(m.x,m.y-h*.42f,m.z),V(.13f,h*.42f,.09f))-.04f; float hd=sqrtf(m.x*m.x+(m.y-h)*(m.y-h)+m.z*m.z)-.11f; d=fminf(d,fminf(fig,hd));}
  for(int s=-1;s<=1;s+=2)for(int k=0;k<5;k++){v3 m=V(p.x-s*17.f,p.y,p.z-(8+k*7)); d=fminf(d,box(V(m.x,m.y-5,m.z),V(.12f,5,.12f)));d=fminf(d,box(V(m.x,m.y-7.4f,m.z),V(1.f,2.4f,.04f)));}
 }
 return d;}
static v3 sund; static float sunr;
static v3 sky(v3 rd,int refl){
 float h=fmaxf(rd.y,0); float m=dot(rd,sund); float ang=acosf(fminf(1,fmaxf(-1,m)));
 v3 c=add(mul(V(.020f,.011f,.009f),1),mul(V(.36f,.14f,.045f),powf(1-h,7)));
 v3 a=nrm(sub(rd,mul(sund,m))); float th=atan2f(a.y,a.x);
 float cl=fbm(rd.x*3.f/(h+.25f),rd.z*3.f/(h+.25f)+SEED); c=add(c,mul(V(.30f,.12f,.04f),powf(fmaxf(cl-.45f,0),1.4f)*(.25f+powf(fmaxf(m,0),6)*3)));
 float e=ang-sunr;
 if(refl){c=add(c,mul(V(1.f,.45f,.15f),exp(-fmaxf(e,0)*14)*.7f));}
 else if(e>0){float st=fbm(cosf(th)*7+SEED,sinf(th)*7+e*5);
  c=add(c,mul(V(1.f,.55f,.2f),exp(-e*230)*3.2f));
  c=add(c,mul(V(1.f,.40f,.12f),exp(-e*(9+22*(1-st)))*(.25f+1.1f*st*st)));
  c=add(c,mul(V(.5f,.2f,.07f),exp(-e*2.6f)*.35f));
  float star=hsh(floorf(rd.x*900/(rd.z+.2f)),floorf(rd.y*900/(rd.z+.2f))); if(star>.9985f&&h>.15f)c=add(c,mul(V(.8f,.6f,.45f),(star-.9985f)*300*h));
 } else c=mul(c,.04f);
 return c;}
static float march(v3 ro,v3 rd,float mx){float t=.05f;for(int i=0;i<170;i++){float d=map(add(ro,mul(rd,t)));if(d<.0012f*t)return t;t+=d*.82f;if(t>mx)return mx;}return t;}
static float shadow(v3 ro,v3 rd){float r=1,t=.08f;for(int i=0;i<40;i++){float d=map(add(ro,mul(rd,t)));r=fminf(r,9*d/t);if(r<.01f)return 0;t+=fmaxf(d,.12f);if(t>50)break;}return fmaxf(r,0);}
static v3 shade(v3 ro,v3 rd){
 float mx=170,t=march(ro,rd,mx); v3 bg=sky(rd,0); if(t>=mx)return bg;
 v3 p=add(ro,mul(rd,t)); float e=.0025f*t+.001f; float d0=map(p);
 v3 n=nrm(V(map(add(p,V(e,0,0)))-d0,map(add(p,V(0,e,0)))-d0,map(add(p,V(0,0,e)))-d0));
 int ground=p.y<.12f;
 float grain=fbm(p.x*3.1f+p.y*1.7f,p.z*3.1f+p.y*4.3f);
 v3 alb=ground?mul(V(.11f,.075f,.055f),.6f+.8f*grain):mul(V(.14f,.105f,.085f),.55f+.9f*grain);
 v3 ld=nrm(add(sund,V(T%2? .25f:-.3f,.12f,-.12f)));
 float dif=fmaxf(dot(n,ld),0),sh=dif>0?shadow(add(p,mul(n,.02f)),ld):0;
 float ao=0;for(int i=1;i<=4;i++){float h=.18f*i;ao+=(h-map(add(p,mul(n,h))))/h;} ao=fmaxf(0,1-ao*.24f);
 float rim=powf(fmaxf(1+dot(n,rd),0),3)*fmaxf(dot(rd,sund),0);
 v3 c=V(alb.x*(dif*sh*6.f+ao*.22f),alb.y*(dif*sh*3.2f+ao*.20f),alb.z*(dif*sh*1.5f+ao*.24f));
 c=add(c,mul(V(1.f,.42f,.13f),rim*.55f*ao));
 if(ground){v3 rf=V(rd.x,-rd.y,rd.z);float fr=powf(1-fmaxf(-rd.y,0),5);c=add(c,mul(sky(rf,1),fr*.35f*(.4f+grain)));}
 /* тёплые огни в нишах */
 if(!ground&&fabsf(n.y)<.3f){float wx=floorf((p.x+p.z)*2.2f),wy=floorf(p.y*1.3f);if(hsh(wx,wy)>.987f&&fmodf(p.y*1.3f,1.f)<.3f&&p.y>.8f)c=add(c,V(1.6f,.75f,.25f));}
 float fog=1-exp(-fmaxf(t-6,0)*(T==1?.020f:.013f)*(1.f+.9f*exp(-fmaxf(p.y,0)*.35f)));
 v3 fc=add(V(.050f,.024f,.014f),mul(V(.55f,.22f,.07f),powf(fmaxf(dot(rd,sund),0),5)));
 return add(mul(c,1-fog),mul(fc,fog));}
static float aces(float x){x*=.72f;x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f);return powf(fminf(fmaxf(x,0),1),1/2.2f);}
int main(int c,char**v){
 SEED=atof(v[1]);T=atoi(v[2]);int W=atoi(v[4]),H=atoi(v[5]);
 float a=hsh(1,2),b=hsh(3,4),e=hsh(5,6);
 v3 ro=V((a-.5f)*2.4f,1.4f+b*2.6f,-3-e*3);
 if(T==1)ro.y=1.6f+b*1.5f; if(T==2)ro=V((a-.5f)*2,3.5f+b*3,-9); if(T==4)ro.y=2.6f+b*2;
 v3 ta=V((a-.5f)*1.5f,ro.y+2.0f+e*2.0f,22);
 v3 f=nrm(sub(ta,ro)),r=nrm(V(f.z,0,-f.x)),u=V(f.y*r.z-f.z*r.y,f.z*r.x-f.x*r.z,f.x*r.y-f.y*r.x);
 float side=(T==3||T==4)?0:(hsh(9,9)-.5f)*.5f;
 sund=nrm(V(side,(T==3?.20f:T==4?.34f:.17f+.14f*b),1));sunr=(T==3?.15f:T==4?.13f:.07f+.05f*e);
 int mono=((int)SEED)%5==4; unsigned char*img=malloc(W*H*3);
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  v3 sum=V(0,0,0);float px=(2.f*(x+.5f)-W)/H,py=(H-2.f*(y+.5f))/H;
  v3 rd=nrm(add(add(mul(r,px),mul(u,py)),mul(f,1.7f)));
  sum=shade(ro,rd);
  float vg=1-.18f*(px*px*.35f+py*py*.6f); float gr=(hsh(x*.37f,y*.91f)-.5f)*.012f;
  int i=(y*W+x)*3; float cc[3]={sum.x,sum.y,sum.z}; if(mono){float l=.3f*cc[0]+.55f*cc[1]+.15f*cc[2];cc[0]=l*1.04f;cc[1]=l;cc[2]=l*.95f;}for(int k=0;k<3;k++)img[i+k]=(unsigned char)(255*fminf(1,fmaxf(0,aces(powf(cc[k],1.18f)*vg*1.12f)+gr)));}
 FILE*o=fopen(v[3],"wb");fprintf(o,"P6\n%d %d\n255\n",W,H);fwrite(img,1,W*H*3,o);fclose(o);return 0;}
