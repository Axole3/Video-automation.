// Undertow ASMR renderer: a simulated material (heightfield) touched by heavy balls.
// usage: render <material> <W> <H> <path.bin> <events.bin> <ball 0chrome 1brass 2glass 3stone 4pearl> [every_nth] [first_frame] > rgb24 stream
// path.bin: int32 nframes, nballs; float32 fps; then per frame: float dim; per ball float x,y,press,R (texels)
// events.bin: float32 t, x(texels), strength, kind
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
#include <omp.h>
using namespace std;
typedef vector<float> F;
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V norm(V a){return a*(1.f/sqrtf(dot(a,a)+1e-12f));}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float cl(float x,float a=0,float b=1){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
static inline float p5(float x){float y=x*x;return y*y*x;}
static inline V mix(V a,V b,float t){return a*(1-t)+b*t;}
static inline unsigned hs(unsigned x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
static inline float hf(int a,int b,int c=0){return (hs(a*73856093u^b*19349663u^c*83492791u)&0xffffff)/16777216.f;}

enum{SAND,VELVET,HONEY,SNOW,MOSS,PINS,FOAM,MERCURY,CRUST,SEQUIN};
const char*names[]={"sand","velvet","honey","snow","moss","pins","foam","mercury","crust","sequin"};
int M,W,H,GW,GH;float GX0,GY0; // grid origin (texel coords of cell 0)
const int TN=1024;
F Tcell,Tfbm,Tstrand,Tfine; // tileable
static inline float tex(const F&T,float x,float y){ // bilinear tile
  int ix=(int)floorf(x),iy=(int)floorf(y);float fx=x-ix,fy=y-iy;
  int x0=ix&(TN-1),x1=(ix+1)&(TN-1),y0=(iy&(TN-1))*TN,y1=((iy+1)&(TN-1))*TN;
  return (T[y0+x0]*(1-fx)+T[y0+x1]*fx)*(1-fy)+(T[y1+x0]*(1-fx)+T[y1+x1]*fx)*fy;}
static inline float texn(const F&T,int x,int y){return T[(y&(TN-1))*TN+(x&(TN-1))];}
void cells(F&T,int cs,int seed,float rmin,float rmax,bool cone){
  T.assign(TN*TN,0);int n=TN/cs;
  #pragma omp parallel for
  for(int y=0;y<TN;y++)for(int x=0;x<TN;x++){float best=0;int cx=x/cs,cy=y/cs;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int a=((cx+i)%n+n)%n,b=((cy+j)%n+n)%n;
      float px=(cx+i+hf(a,b,seed))*cs,py=(cy+j+hf(a,b,seed+1))*cs,r=cs*mixf(rmin,rmax,hf(a,b,seed+2));
      float d=sqrtf((x-px)*(x-px)+(y-py)*(y-py))/r;
      if(d<1){float v=(cone?(1-d):sqrtf(1-d*d))*mixf(.55f,1,hf(a,b,seed+3));best=max(best,v);}}
    T[y*TN+x]=best;}}
void fbm(F&T,int base,int oct,int seed){T.assign(TN*TN,0);
  #pragma omp parallel for
  for(int y=0;y<TN;y++)for(int x=0;x<TN;x++){float s=0,a=.5f;int c=base;
    for(int o=0;o<oct;o++,c/=2,a*=.5f){if(c<1)break;int n=TN/c;int ix=x/c,iy=y/c;float fx=(x%c)/(float)c,fy=(y%c)/(float)c;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
      auto g=[&](int i,int j){return hf((i%n),(j%n),seed+o*7);};
      s+=a*(mixf(mixf(g(ix,iy),g(ix+1,iy),fx),mixf(g(ix,iy+1),g(ix+1,iy+1),fx),fy)*2-1);}
    T[y*TN+x]=s;}}

// environment: dark studio, one long softbox, one rim strip
V KL,KU,KVv;V envTint={1,1,1};
V env(V d,float rough){
  float w=.05f+rough*.9f;
  V c=mix({.012f,.012f,.016f},{.10f,.11f,.14f},cl(d.z*.5f+.5f));
  c=c+V{.10f,.07f,.05f}*(cl(1-fabsf(d.z)*3)*.6f);
  float l=dot(d,KL);
  if(l>0){float u=dot(d,KU)/l,v=dot(d,KVv)/l;
    float hw=M==MERCURY?.16f:.30f;float b=ss(.75f+w,.75f-w,fabsf(u))*ss(hw+w,hw-w,fabsf(v));c=c+V{5.2f,4.9f,4.5f}*(b/(1+rough*3));}
  V r=norm({.85f,-.25f,.38f});l=dot(d,r);
  if(l>0){V a=norm(cross({0,0,1},r));V b2=cross(r,a);float u=dot(d,a)/l,v=dot(d,b2)/l;
    c=c+V{.75f,1.05f,1.7f}*(ss(.12f+w,.12f-w,fabsf(u))*ss(.8f+w,.8f-w,fabsf(v))/(1+rough*3));}
  return c*envTint;}

struct Ball{float x,y,p,R,z;float vx,vy;float m[9];};
vector<Ball> B;int ballMat;
// sim state
F h,q,nx_,ny_,a_,Z,NX,NY,Sh,AO,tmp;
vector<int> cid;F cr,ced;vector<float> cs1,cs2,cs3,cs4,ccx,ccy; // cell state
F w0,w1;int HW,HH; // wave half res
F low;int LW,LH; // low res radiance rgb

struct SurfOut{V c;};
static inline float bil(const F&f,float x,float y){x=cl(x,0,GW-2.001f);y=cl(y,0,GH-2.001f);int ix=x,iy=y;float fx=x-ix,fy=y-iy;const float*p=&f[iy*GW+ix];
  return (p[0]*(1-fx)+p[1]*fx)*(1-fy)+(p[GW]*(1-fx)+p[GW+1]*fx)*fy;}

float ballShadow(V P,float&ao){float s=1;ao=1;for(auto&b:B){V d=V{b.x,b.y,b.z}-P;float t=dot(d,KL);float d2=dot(d,d);
    if(t>-b.R*.3f){float c=sqrtf(max(0.f,d2-t*t))-b.R;float w=4+max(t,0.f)*.16f;s*=ss(-w,w,c);}
    float dist=sqrtf(d2);float k=b.R/max(dist,b.R);ao*=1-.75f*k*k*cl(.35f+.65f*d.z/dist);}
  return s;}
V KEY={3.3f,3.05f,2.7f};V AMB={.34f,.38f,.48f};
static inline float ggx(V N,V Vw,V L,float r){V Hh=norm(Vw+L);float nh=cl(dot(N,Hh)),a=r*r,a2=a*a;float d=nh*nh*(a2-1)+1;float nl=cl(dot(N,L)),nv=cl(dot(N,Vw))+.02f;
  float D=a2/(3.1416f*d*d);float k=a*.5f;float G=1/((nl*(1-k)+k)*(nv*(1-k)+k));return min(D*G*.25f*nl,30.f);}
V refl(V d,V n){return d-n*(2*dot(d,n));}

// shade ground at grid coord (gx,gy), view vector Vw (towards camera)
V shade(float gx,float gy,float z,V Vw,bool lowq,float layer=1){
  V N=norm({-bil(NX,gx,gy),-bil(NY,gx,gy),1});float s=bil(Sh,gx,gy),ao=bil(AO,gx,gy),bao;
  s*=ballShadow({gx,gy,z},bao);ao*=bao;int i=(int)cl(gy+.5f,0,GH-1)*GW+(int)cl(gx+.5f,0,GW-1);
  float nl=cl(dot(N,KL));V c;float fr=p5(1-cl(dot(N,Vw)));
  int X=(int)gx,Y=(int)gy;
  if(M==SAND){
    float g=texn(Tfine,X*1+311,Y+97);V al=mix({.013f,.012f,.015f},{.052f,.044f,.043f},g);
    float q0=q[i];float sp=hf(X/2+(int)(q0*3)*131,Y/2,7);
    c=al*(KEY*(nl*mixf(.10f,1,s))+AMB*(1.9f*ao*(.5f+.5f*N.z)));
    c=c+KEY*(ggx(N,Vw,KL,.42f)*.05f*s);
    if(sp>.988f&&!lowq){float k=powf(cl(dot(norm(Vw+KL),norm(N+V{hf(X/2,Y/2,1)-.5f,hf(X/2,Y/2,2)-.5f,0}*1.0f))),30);c=c+V{1,.82f,.55f}*(k*3.2f*(.15f+.85f*s));}
  }else if(M==VELVET){
    float ax=nx_[i],ay=ny_[i];float st=tex(Tstrand,gx*.9f,gy*.9f);
    V T=norm({ax*1.1f+N.x*.6f+(texn(Tfine,X,Y)-.5f)*.5f,ay*1.1f+N.y*.6f+(texn(Tfine,Y+77,X)-.5f)*.5f,.75f});
    float tl=dot(T,KL),tv=dot(T,Vw);float sheen=powf(sqrtf(cl(1-tl*tl)),3)*powf(sqrtf(cl(1-tv*tv)),2);
    float facing=cl(.5f-.62f*(ax*KL.x+ay*KL.y));
    V deep={.012f,.020f,.085f},hi={.16f,.24f,.95f};
    c=mix(deep,hi,facing*facing*.55f)*(KEY*(s*(.10f+.5f*nl))+AMB*ao)*(.55f+.6f*st);
    c=c+V{.35f,.42f,.95f}*(sheen*(.25f+s*.75f)*ao*(.12f+.55f*facing)*(.5f+.7f*st));
  }else if(M==HONEY){
    float th=max(6.f,70+z);V Rf=norm(V{-Vw.x,-Vw.y,-Vw.z}+N*.35f);float t=th/max(.3f,-Rf.z);
    float fx=gx+Rf.x*t,fy=gy+Rf.y*t; // honeycomb floor seen through amber
    float s3=1.7320508f,sz=46;float u=fx/sz,v=fy/(sz*s3);
    auto hd=[&](float a,float b){a-=roundf(a);b-=roundf(b);b*=s3;return a*a+b*b;};
    float ax1=u-roundf(u),ay1=(v-roundf(v))*s3,ax2=u-.5f-roundf(u-.5f),ay2=(v-.5f-roundf(v-.5f))*s3;
    if(hd(u-.5f,v-.5f)<hd(u,v)){ax1=ax2;ay1=ay2;}
    float hx=max(fabsf(ax1),fabsf(ax1*.5f)+fabsf(ay1)*.8660254f);float wall=ss(.40f,.47f,hx);
    V fl=mix({.52f,.36f,.13f},{1.15f,.95f,.55f},wall);float cav=mixf(.55f,1,ss(.1f,.45f,hx));
    V ab={expf(-t*.0028f),expf(-t*.0085f),expf(-t*.034f)};
    float cau=1+.9f*cl(-(NX[i]*KL.x+NY[i]*KL.y)*3,-.6f,1.5f);
    c=fl*ab*cav*(KEY*(.36f*s*cau+.09f)+AMB*(.5f*ao));
    c=c+V{.55f,.22f,.03f}*(.16f*cl(.2f+nl)*(.4f+.6f*s));
    V R=refl(Vw*-1,N);float f=.035f+.965f*fr;c=c+env(R,.06f)*(f*(.35f+.65f*s*ao));
  }else if(M==SNOW||M==FOAM){
    bool sn=M==SNOW;float wrap=cl((dot(N,KL)+.45f)/1.45f);float ss2=mixf(.22f,1,s);
    V al=sn?V{.86f,.90f,.96f}:V{.95f,.66f,.70f};
    V shc=sn?V{.10f,.20f,.42f}:V{.50f,.13f,.19f};
    c=al*(KEY*(wrap*ss2*.40f))+shc*(KEY*((1-ss2*wrap)*.16f))+al*AMB*(.55f*ao*ao);
    c=c*(.55f+.45f*ao);
    if(sn&&!lowq){float sp=hf(X/2,Y/2,(int)(q[i]*2));if(sp>.985f)c=c+V{1,1.05f,1.2f}*(1.3f*powf(hf(X/2,Y/2,9),2)*(.2f+.8f*s));}
    if(!sn){V R=refl(Vw*-1,N);c=c+env(R,.35f)*((.03f+.35f*fr)*ao*(.3f+.7f*s));}
  }else if(M==MOSS){
    float l2=layer;V al=mix({.008f,.020f,.006f},{.10f,.25f,.045f},powf(l2,1.6f));
    float hue=tex(Tfbm,gx*.5f,gy*.5f);al=mix(al,al*V{1.7f,1.05f,.5f},cl(.3f+hue));
    float ax=nx_[i],ay=ny_[i];V T=norm({ax*1.2f,ay*1.2f,.8f});float tl=dot(T,KL);float df=sqrtf(cl(1-tl*tl));
    c=al*(KEY*(mixf(.25f,1,s)*(.25f+.6f*df)*(.25f+.75f*l2))+AMB*(ao*(.25f+.75f*l2)));
    V Hh=norm(Vw+KL);float th=dot(T,Hh);c=c+V{.55f,.62f,.25f}*(powf(sqrtf(cl(1-th*th)),40)*.35f*l2*s);
    c=c+al*V{1.2f,1.5f,.4f}*(.6f*l2*powf(cl(dot(Vw*-1,KL)*.5f+.5f),2)*s);
  }else if(M==PINS){
    int k=cid[i];float top=cl((z+80-0)/80);bool isTop=cr[i]<19.5f;
    if(isTop){float dn=cl(-cs1[k]/70);V R=refl(Vw*-1,N);V f0=mix({.95f,.60f,.30f},{.98f,.42f,.24f},dn);
      c=env(R,.16f)*f0*(.35f+.65f*s)*(.3f+.7f*ao)+f0*KEY*(ggx(N,Vw,KL,.34f)*.5f*s)+f0*(AMB*(.35f*ao));}
    else c=V{.02f,.017f,.022f}*(KEY*(nl*s*.6f)+AMB*(ao*.5f));
    c=c*mixf(.25f,1,top);
  }else if(M==MERCURY){
    V R=refl(Vw*-1,N);V tint=mix({.85f,.55f,.98f},{.45f,.82f,1.0f},cl(.5f+N.x*2.2f));
    V e=env(norm({R.x,R.y-.10f,fabsf(R.z)}),.16f);c=V{e.x/(1+e.x*.75f),e.y/(1+e.y*.75f),e.z/(1+e.z*.75f)}*tint;
    c=c+tint*V{.16f,.12f,.30f}*(.5f+.5f*cl(1+N.y*4));c=c*(.45f+.55f*s)*(.4f+.6f*bao);
  }else if(M==CRUST){
    int k=cid[i];float e=ced[i],b=cs1[k];float gap=1.2f+b*7;float in=ss(gap,gap+3.0f,e);
    float vein=tex(Tfbm,gx*.9f+cs3[k]*200*0,gy*.9f);V al=mix({.78f,.77f,.74f},{.42f,.45f,.50f},ss(.06f,.0f,fabsf(vein))*.35f);
    V R=refl(Vw*-1,N);float f=.045f+.955f*fr;
    V pc=al*(KEY*(nl*s*.34f)+AMB*(ao*.8f))+env(R,.05f)*(f*1.3f*(.3f+.7f*s));
    float g=.25f+.75f*b;V gold={1.0f,.62f,.20f};
    V R2=refl(Vw*-1,norm(N+V{texn(Tfine,X,Y)-.5f,texn(Tfine,Y,X)-.5f,0}*.6f));
    V gc=gold*(env(R2,.3f)*.8f+KEY*(.25f*nl*s)+AMB*.4f)+V{2.6f,.95f,.16f}*(b*b*1.0f);
    c=mix(gc*g,pc,in);
  }else{ // sequin
    int k=cid[i];float t=cs1[k];float r=cr[i];float f=t*.5f+.5f;
    V A={.05f,.30f,.30f},Bc={.62f,.26f,.13f};V f0=mix(A,Bc,ss(.35f,.65f,f));
    V R=refl(Vw*-1,N);c=env(R,.30f)*f0*(.3f+.7f*s)*mixf(1,.5f,f)*(.4f+.6f*ao)+f0*mixf(1,.36f,f)*(KEY*(ggx(N,Vw,KL,.38f)*.7f*s)+AMB*(.55f*ao)+KEY*(.10f*nl*s));
    if(r<3.2f)c=c*.12f; if(r>24)c=c*.45f;
  }
  return c;}

V sampleLow(float gx,float gy){float x=cl(gx/8-.5f,0,LW-1.01f),y=cl(gy/8-.5f,0,LH-1.01f);int ix=x,iy=y;float fx=x-ix,fy=y-iy;auto g=[&](int i,int j){float*p=&low[(j*LW+i)*3];return V{p[0],p[1],p[2]};};
  return mix(mix(g(ix,iy),g(ix+1,iy),fx),mix(g(ix,iy+1),g(ix+1,iy+1),fx),fy);}
V world(V P,V d,float rough){ // reflection/refraction lookup
  V e=env(d,rough);if(d.z<.03f){float t=P.z/max(.02f,-d.z);if(P.z<0)t=0;float gx=P.x+d.x*t,gy=P.y+d.y*t;V g=sampleLow(gx,gy);float f=ss(.03f,-.06f,d.z)*ss(3500,900,t);return mix(e,g,f);}return e;}
V shadeBall(const Ball&b,V P,V Vw){V N=(P-V{b.x,b.y,b.z})*(1/b.R);V l={dot(N,{b.m[0],b.m[1],b.m[2]}),dot(N,{b.m[3],b.m[4],b.m[5]}),dot(N,{b.m[6],b.m[7],b.m[8]})};
  float fr=p5(1-cl(dot(N,Vw)));V R=refl(Vw*-1,N);float nl=cl(dot(N,KL));
  float cont=ss(-.98f,-.35f,N.z);float hz=P.z;float occ=ss(-2,b.R*.35f,hz)*.65f+.35f;
  if(ballMat==0)return world(P,R,.015f)*V{.90f,.92f,.95f}*occ;
  if(ballMat==1){float sc=tex(Tfine,l.x*400+l.z*170,l.y*400)-.5f;V N2=norm(N+V{sc,-sc,sc}*.05f);V Rr=refl(Vw*-1,N2);return (world(P,Rr,.12f)*V{1.0f,.72f,.34f}+V{1,.72f,.34f}*KEY*(ggx(N2,Vw,KL,.3f)*.3f))*occ;}
  if(ballMat==2){ // glass: refract twice
    float eta=1/1.45f,ci=dot(N,Vw);float k=1-eta*eta*(1-ci*ci);V T=norm(Vw*-eta+N*(eta*ci-sqrtf(k)));
    V rel=P-V{b.x,b.y,b.z};float tt=-2*dot(rel,T);V P2=P+T*tt;V N2=(V{b.x,b.y,b.z}-P2)*(1/b.R);float c2=-dot(T,N2)*-1;c2=dot(T*-1,N2);
    float k2=1-1.45f*1.45f*(1-c2*c2);V D=k2>0?norm(T*1.45f+N2*(1.45f*c2-sqrtf(k2))):refl(T,N2);
    V in=(P2.z<2&&D.z<.3f)?sampleLow(P2.x,P2.y)*1.15f:world(P2,D,.03f);
    float f=.04f+.96f*fr;return in*V{.93f,.97f,.98f}*(1-f)+world(P,R,.01f)*f;}
  if(ballMat==3){float n=tex(Tfbm,l.x*260+l.z*90+500,l.y*260+l.z*140+500);float v=ss(.05f,.0f,fabsf(n));V al=mix({.018f,.018f,.022f},{.55f,.50f,.44f},v*.8f);
    float f=.05f+.95f*fr;return al*(KEY*(nl*.4f)+AMB*(.5f+.5f*N.z)+sampleLow(P.x,P.y)*cl(-N.z*.8f+.2f))*occ+world(P,R,.02f)*(f*occ);}
  // pearl
  {float wr=cl((dot(N,KL)+.4f)/1.4f);V ir=mix({1.0f,.86f,.84f},{.80f,.92f,1.0f},cl(.5f+.5f*sinf(dot(N,Vw)*7)));V al=V{.80f,.76f,.72f}*ir;
   float f=.06f+.94f*fr;return al*(KEY*(wr*.30f)+AMB*(.6f+.4f*N.z)+sampleLow(P.x+N.x*b.R,P.y+N.y*b.R)*cl(.35f-N.z*.6f))*occ+world(P,R,.09f)*(f*1.2f*occ);}}

void blur3(F&im,int w,int hgt,int r){ // box blur on rgb, separable
  F t(im.size());
  #pragma omp parallel for
  for(int y=0;y<hgt;y++)for(int c=0;c<3;c++){float s=0;auto g=[&](int x){return im[(y*w+min(max(x,0),w-1))*3+c];};for(int x=-r;x<=r;x++)s+=g(x);for(int x=0;x<w;x++){t[(y*w+x)*3+c]=s/(2*r+1);s+=g(x+r+1)-g(x-r);}}
  float inv=1.f/(2*r+1);int nt=omp_get_max_threads(),w3=w*3;
  #pragma omp parallel for
  for(int b=0;b<nt;b++){int a=(long)w3*b/nt,e=(long)w3*(b+1)/nt;vector<float> acc(e-a,0.f);auto row=[&](int y){return &t[(size_t)min(max(y,0),hgt-1)*w3];};
    for(int y=-r;y<=r;y++){float*p=row(y);for(int x=a;x<e;x++)acc[x-a]+=p[x];}
    for(int y=0;y<hgt;y++){float*o=&im[(size_t)y*w3],*p=row(y+r+1),*q=row(y-r);for(int x=a;x<e;x++){o[x]=acc[x-a]*inv;acc[x-a]+=p[x]-q[x];}}}}

static double TT[8];static double T0;static inline void tk(int i){double n=omp_get_wtime();if(i>=0)TT[i]+=n-T0;T0=n;}
int main(int ac,char**av){
  for(int i=0;i<10;i++)if(!strcmp(av[1],names[i]))M=i;
  W=atoi(av[2]);H=atoi(av[3]);ballMat=atoi(av[6]);int skip=ac>7?atoi(av[7]):0,start=ac>8?atoi(av[8]):0; // skip: emit only every Nth frame (preview)
  FILE*fp=fopen(av[4],"rb");int nf,nb;float fps;if(!fp||fread(&nf,4,1,fp)!=1||fread(&nb,4,1,fp)!=1||fread(&fps,4,1,fp)!=1)return 1;
  F path((size_t)nf*(1+nb*4));if(fread(path.data(),4,path.size(),fp)!=path.size())return 1;fclose(fp);FILE*fe=fopen(av[5],"wb");
  cells(Tcell,M==FOAM?8:M==SNOW?5:4,11,.55f,.95f,false);cells(Tstrand,M==MOSS?6:3,31,.75f,1.1f,true);fbm(Tfbm,256,7,5);
  Tfine.resize(TN*TN);for(int i=0;i<TN*TN;i++)Tfine[i]=hf(i&1023,i>>10,77);
  // camera (texel units, x right, y away, z up)
  float th=(M==MERCURY?46:40)*3.14159f/180,D=4000;V C={0,-D*sinf(th),D*cosf(th)},fw=norm(C*-1),rt={1,0,0},up=cross(rt,fw);
  auto ray=[&](float i,float j){return norm(fw*D+rt*(i-W*.5f+.5f)+up*(H*.5f-j-.5f));};
  float x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(int c=0;c<4;c++){V d=ray(c&1?W:0,c&2?H:0);float t=-C.z/d.z;V p=C+d*t;x0=min(x0,p.x);x1=max(x1,p.x);y0=min(y0,p.y);y1=max(y1,p.y);}
  float mg=120;GX0=x0-mg;GY0=y0-mg;GW=((int)(x1-x0+2*mg)+7)/8*8;GH=((int)(y1-y0+2*mg)+7)/8*8;size_t N=(size_t)GW*GH;
  KL=norm({-.52f,.70f,.47f});if(M==PINS||M==SEQUIN||M==CRUST)KL=norm({-.45f,.65f,.62f});KU=norm(cross({0,0,1},KL));KVv=cross(KL,KU);
  h.assign(N,0);q.assign(N,0);nx_.assign(N,0);ny_.assign(N,0);a_.assign(N,0);Z.assign(N,0);NX.assign(N,0);NY.assign(N,0);Sh.assign(N,1);AO.assign(N,1);tmp.assign(N,0);
  LW=GW/8;LH=GH/8;low.assign(LW*LH*3,0);
  if(M==VELVET||M==MOSS)for(size_t i=0;i<N;i++){int x=i%GW,y=i/GW;nx_[i]=.25f*tex(Tfbm,x*.6f,y*.6f);ny_[i]=-.35f+.3f*tex(Tfbm,x*.6f+300,y*.6f);}
  F nx0=nx_,ny0=ny_;
  HW=GW/2;HH=GH/2;if(M==MERCURY||M==HONEY){w0.assign(HW*HH,0);w1.assign(HW*HH,0);}
  float sp=M==PINS?46:M==SEQUIN?46:M==CRUST?84:0;
  if(sp){cid.assign(N,0);cr.assign(N,0);ced.assign(N,99);int cw=GW/sp+4,chh=GH/(sp*.866f)+4;ccx.resize(cw*chh);ccy.resize(cw*chh);cs1.assign(cw*chh,M==SEQUIN?-1:0);cs2.assign(cw*chh,0);cs3.assign(cw*chh,0);cs4.assign(cw*chh,0);
    for(int j=0;j<chh;j++)for(int i=0;i<cw;i++){float jt=M==CRUST?.75f:0;ccx[j*cw+i]=(i-1+(j&1)*.5f+jt*(hf(i,j,3)-.5f))*sp;ccy[j*cw+i]=(j-1+jt*(hf(i,j,4)-.5f))*sp*.866f;cs3[j*cw+i]=hf(i,j,5);cs4[j*cw+i]=hf(i,j,6);if(M==SEQUIN)cs2[j*cw+i]=-1;}
    #pragma omp parallel for
    for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){int cj=y/(sp*.866f)+1,ci=x/sp+1;float b1=1e9,b2=1e9;int k1=0,k2=0;
      for(int j=cj-2;j<=cj+2;j++)for(int i=ci-2;i<=ci+2;i++){if(i<0||j<0||i>=cw||j>=chh)continue;int k=j*cw+i;float dx=x-ccx[k],dy=y-ccy[k];float d=dx*dx+dy*dy;if(d<b1){b2=b1;k2=k1;b1=d;k1=k;}else if(d<b2){b2=d;k2=k;}}
      size_t o=(size_t)y*GW+x;cid[o]=k1;cr[o]=sqrtf(b1);float ex=ccx[k2]-ccx[k1],ey=ccy[k2]-ccy[k1];ced[o]=(b2-b1)*.5f/sqrtf(ex*ex+ey*ey+1e-3f)+(M==CRUST?tex(Tfbm,x*2.f,y*2.f)*3:0);}
  }
  vector<float> GL(4098),DN(65536);for(int i=0;i<4098;i++)GL[i]=powf(min(1.f,i/4095.f),2/2.2f);for(int i=0;i<65536;i++)DN[i]=(hf(i&255,i>>8,3)+hf(i&255,i>>8,4)-1)*1.1f;
  B.resize(nb);vector<V> hp(W*H);F im(W*H*3);vector<unsigned char> out(W*H*3);
  vector<float> ev;auto emit=[&](float t,float x,float s,float k){ev.push_back(t);ev.push_back(x+GX0);ev.push_back(s);ev.push_back(k);};
  float dt=1/fps;
  for(int f=0;f<nf;f++){
    float*p=&path[(size_t)f*(1+nb*4)];float dim=p[0];
    for(int b=0;b<nb;b++){Ball&o=B[b];float x=p[1+b*4]-GX0,y=p[2+b*4]-GY0;if(f==0){o.x=x;o.y=y;float I[9]={1,0,0,0,1,0,0,0,1};memcpy(o.m,I,36);}
      o.vx=x-o.x;o.vy=y-o.y;o.x=x;o.y=y;o.p=p[3+b*4];o.R=p[4+b*4];o.z=o.R-o.p;
      float v=sqrtf(o.vx*o.vx+o.vy*o.vy);if(v>1e-4f){float a=-v/o.R;V ax={o.vy/v,-o.vx/v,0};float c=cosf(a),s=sinf(a);for(int r=0;r<3;r++){V l={o.m[r*3],o.m[r*3+1],o.m[r*3+2]};V n=l*c-cross(ax,l)*s*1.f+ax*(dot(ax,l)*(1-c));n=norm(n);o.m[r*3]=n.x;o.m[r*3+1]=n.y;o.m[r*3+2]=n.z;}}}
    // ---- simulate
    tk(-1);
    float kh=M==SAND?1/15.f:M==SNOW?1/8.f:M==FOAM?1/5.f:M==VELVET?1/2.5f:M==MOSS?1/4.5f:0;
    if(kh>0){float k=1-expf(-dt*kh);
      #pragma omp parallel for
      for(size_t i=0;i<N;i++)h[i]-=h[i]*k;}
    if(M==VELVET||M==MOSS){float k=1-expf(-dt/(M==MOSS?5.f:9.f));
      #pragma omp parallel for
      for(size_t i=0;i<N;i++){nx_[i]+=(nx0[i]-nx_[i])*k;ny_[i]+=(ny0[i]-ny_[i])*k;}}
    if(M==MERCURY||M==HONEY){
      // ball footprints on half grid
      int sub=M==MERCURY?8:4;for(int s=0;s<sub;s++){
        #pragma omp parallel for
        for(int y=1;y<HH-1;y++){float*u=&w0[y*HW],*o=&w1[y*HW];
          if(M==MERCURY)for(int x=1;x<HW-1;x++){float l=u[x-1]+u[x+1]+u[x-HW]+u[x+HW]-4*u[x];{float lo=o[x-1<1?1:x-1]+o[x+1]+o[x-HW]+o[x+HW]-4*o[x];(void)lo;o[x]=(u[x]*2-o[x]+.06f*l)*.9982f+.02f*l;}}
          else for(int x=1;x<HW-1;x++){float l=u[x-1]+u[x+1]+u[x-HW]+u[x+HW]-4*u[x];o[x]=u[x]+.22f*l-u[x]*.0045f;}}
        swap(w0,w1);
        for(auto b:B){float bk=1-(s+1.f)/sub;b.x-=b.vx*bk;b.y-=b.vy*bk;int R=b.R/2+2;int cx=b.x/2,cy=b.y/2;for(int y=max(1,cy-R);y<min(HH-1,cy+R);y++)for(int x=max(1,cx-R);x<min(HW-1,cx+R);x++){float dx=x*2-b.x,dy=y*2-b.y,d2=dx*dx+dy*dy;if(d2<b.R*b.R){float zb=b.z-sqrtf(b.R*b.R-d2);float&u=w0[y*HW+x];if(M==MERCURY){if(zb<0){float e=.10f*ss(b.R*b.R,b.R*b.R*.35f,d2);u+=(zb*.75f-u)*e;w1[y*HW+x]+=(zb*.75f-w1[y*HW+x])*e;}}else if(u>zb){u=zb;}}
            else if(M==HONEY&&d2<b.R*b.R*1.0f){}}}
        if(M==HONEY)for(auto&b:B){ // meniscus rim that piles in front
          float rc=sqrtf(max(1.f,b.R*b.R-b.z*b.z));int R=rc/2+30;int cx=b.x/2,cy=b.y/2;float v=sqrtf(b.vx*b.vx+b.vy*b.vy)+1e-3f;for(int y=max(1,cy-R);y<min(HH-1,cy+R);y++)for(int x=max(1,cx-R);x<min(HW-1,cx+R);x++){float dx=x*2-b.x,dy=y*2-b.y,d=sqrtf(dx*dx+dy*dy);if(d>rc){float e=expf(-(d-rc)/16);w0[y*HW+x]+=e*(.10f+.28f*max(0.f,(dx*b.vx+dy*b.vy)/(d*v))*min(1.f,v/4));}}}
      }
      #pragma omp parallel for
      for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){float gx=x*.5f,gy=y*.5f;int ix=min((int)gx,HW-2),iy=min((int)gy,HH-2);float fx=gx-ix,fy=gy-iy;float*u=&w0[iy*HW+ix];h[y*GW+x]=(u[0]*(1-fx)+u[1]*fx)*(1-fy)+(u[HW]*(1-fx)+u[HW+1]*fx)*fy;}
    }
    if(M<=SNOW||M==FOAM||M==MOSS)if(M!=HONEY)for(auto&b0:B){
      if(b0.p<=0)continue;float v0=sqrtf(b0.vx*b0.vx+b0.vy*b0.vy);int ns=min(5,1+(int)(v0/(b0.R*.09f)));for(int si=0;si<ns;si++){Ball b=b0;b.x-=b.vx*(1-(si+1.f)/ns);b.y-=b.vy*(1-(si+1.f)/ns);float R=b.R,rc=sqrtf(max(1.f,R*R-b.z*b.z));float mr=rc*1.0f+60;int xa=max(1.f,b.x-mr),xb=min(GW-1.f,b.x+mr),ya=max(1.f,b.y-mr),yb=min(GH-1.f,b.y+mr);if(xa>=xb||ya>=yb)continue;
      float v=sqrtf(b.vx*b.vx+b.vy*b.vy);float ux=v>1e-3f?b.vx/v:0,uy=v>1e-3f?b.vy/v:0;double rem=0,wt=0;float rw=M==SAND?max(7.f,rc*.22f):M==SNOW?12:14;
      #pragma omp parallel for reduction(+:rem,wt)
      for(int y=ya;y<yb;y++)for(int x=xa;x<xb;x++){float dx=x-b.x,dy=y-b.y,d2=dx*dx+dy*dy;size_t i=(size_t)y*GW+x;
        if(d2<R*R){float zb=b.z-sqrtf(R*R-d2);if(M==MOSS)zb+=0;if(h[i]>zb){rem+=h[i]-zb;h[i]=zb;}}
        float d=sqrtf(d2);if(d>rc*.9f){float e=expf(-max(0.f,d-rc)/rw);float fwd=(dx*ux+dy*uy)/(d+1e-3f);wt+=e*(.55f+.45f*fwd);}
        float in=ss(rc+rw,rc*.8f,d);if(in>0){q[i]+=in*(v*.05f/ns);a_[i]=max(a_[i],in*min(1.f,v*.3f));
          if((M==VELVET||M==MOSS)&&d<rc+rw){float k=in*min(1.f,v*.22f);nx_[i]+=(ux-nx_[i])*k;ny_[i]+=(uy-ny_[i])*k;}
          if(M==MOSS&&v<2){float k=in*.05f;nx_[i]+=(dx/(d+8)-nx_[i])*k;ny_[i]+=(dy/(d+8)-ny_[i])*k;}}}
      float keep=M==SAND?.9f:M==SNOW?.35f:M==FOAM?.7f:0;if(keep>0&&wt>0&&rem>0){float am=min(6.0,rem*keep/wt);
        #pragma omp parallel for
        for(int y=ya;y<yb;y++)for(int x=xa;x<xb;x++){float dx=x-b.x,dy=y-b.y,d=sqrtf(dx*dx+dy*dy);if(d>rc*.9f){float e=expf(-max(0.f,d-rc)/rw);float fwd=(dx*ux+dy*uy)/(d+1e-3f);h[(size_t)y*GW+x]+=am*e*(.55f+.45f*fwd);}}}
      // slump
      int it=M==SAND?3:M==FOAM?3:1;float ms=M==SAND?.62f:M==FOAM?.8f:1.6f;for(int n=0;n<it;n++){
        #pragma omp parallel for
        for(int y=ya;y<yb;y++)for(int x=xa;x<xb;x++){size_t i=(size_t)y*GW+x;float s=0;for(int o:{-1,1,-GW,GW}){float e=h[(size_t)((long)i+o)]-h[i];if(e>ms)s+=e-ms;else if(e<-ms)s+=e+ms;}tmp[i]=h[i]+s*.22f;}
        #pragma omp parallel for
        for(int y=ya;y<yb;y++)memcpy(&h[(size_t)y*GW+xa],&tmp[(size_t)y*GW+xa],(xb-xa)*4);}
    }}
    if(M==FOAM||M==SNOW){}
    if(sp){int nc=cs1.size();for(int k=0;k<nc;k++){float tgt=0,x=ccx[k],y=ccy[k];
        if(M==PINS){for(auto&b:B){float d2=(x-b.x)*(x-b.x)+(y-b.y)*(y-b.y);if(d2<b.R*b.R)tgt=min(tgt,max(-74.f,b.z-sqrtf(b.R*b.R-d2)));}
          float o=cs1[k];if(tgt<o){cs1[k]=tgt;if(o>-5&&tgt<=-5)emit(f*dt+dt*hf(k,f),x,min(1.f,(o-tgt)/14),0);}else{cs1[k]+= (tgt-o)*(1-expf(-dt/(.35f+.9f*cs3[k])));if(o<-2.5f&&cs1[k]>=-2.5f)emit(f*dt+dt*hf(k,f),x,.35f,1);}}
        else if(M==SEQUIN){for(auto&b:B){float d2=(x-b.x)*(x-b.x)+(y-b.y)*(y-b.y);float rc=sqrtf(max(1.f,b.R*b.R-b.z*b.z))*.95f;if(d2<rc*rc&&fabsf(b.vx)>.4f){float n=b.vx>0?1:-1;if(n!=cs2[k]){cs2[k]=n;emit(f*dt+dt*hf(k,f),x,min(1.f,.3f+fabsf(b.vx)/14),0);}}}
          cs1[k]+=(cs2[k]-cs1[k])*(1-expf(-dt/.07f));}
        else {float br=0;for(auto&b:B){float d2=(x-b.x)*(x-b.x)+(y-b.y)*(y-b.y);float rc=b.R*.62f;if(d2<rc*rc)br=1;}
          if(br&&cs2[k]<.35f)emit(f*dt+dt*hf(k,f),x,.5f+.5f*cs4[k],0);
          if(br){cs2[k]=1;cs1[k]+=(1-cs1[k])*(1-expf(-dt/.05f));}else{cs2[k]*=expf(-dt/2.8f);cs1[k]+=(cs2[k]*cs2[k]*.9f-cs1[k])*(1-expf(-dt/.8f));}}}
    }
    fwrite(ev.data(),4,ev.size(),fe);ev.clear();
    // texture decay belongs to the simulation: it must also run on frames that are not drawn
    if(M==SNOW||M==FOAM||M==SAND){float k=expf(-dt/6);
      #pragma omp parallel for
      for(size_t i=0;i<N;i++)a_[i]*=k;}
    if(f<start||(skip&&f%skip!=skip-1))continue;
    tk(0);// ---- compose height
    float amp=M==SAND?3.4f:M==SNOW?3.0f:M==FOAM?2.2f:M==VELVET?1.2f:0;
    #pragma omp parallel for
    for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){size_t i=(size_t)y*GW+x;float z=h[i];
      if(amp>0){float qq=q[i];int k=(int)qq;float fr=qq-k;auto T=[&](int k){return texn(Tcell,x+k*137,y+k*211);};float g=fr<1e-3f?T(k):max(T(k)*(1-fr)*1.0f,T(k+1)*fr)*(1+ .5f*(1-fabsf(2*fr-1)));z+=g*amp;
        z+=(M==SAND?5:M==SNOW?16:M==FOAM?12:2)*texn(Tfbm,x,y);if(M==SNOW)z+=a_[i]*7*texn(Tfbm,x*5+k*50,y*5);}
      if(M==PINS){int k=cid[i];float r=cr[i];z=r<20?cs1[k]-(r*r)*.012f-(r>16?(r-16)*(r-16)*.45f:0):-90;}
      else if(M==SEQUIN){int k=cid[i];float t=cs1[k],r=cr[i],dx=x-ccx[k],dy=y-ccy[k];z=t*.30f*dx*(1)+ (1-t*t)*10*(1-r/26)-.10f*dy-(r*r)*.004f+(cs3[k]-.5f)*.16f*dx+(cs4[k]-.5f)*.16f*dy;if(r>23.5f)z-=(r-23.5f)*2.2f;if(r<3.2f)z-=2;
        for(auto&b:B){float d2=(x-b.x)*(x-b.x)+(y-b.y)*(y-b.y);if(d2<b.R*b.R){float zb=b.z-sqrtf(b.R*b.R-d2);if(z>zb)z=zb;}}}
      else if(M==CRUST){int k=cid[i];float b=cs1[k],e=ced[i],dx=x-ccx[k],dy=y-ccy[k];float gap=1.2f+b*7;z=b*((cs3[k]-.5f)*.34f*dx+(cs4[k]-.5f)*.34f*dy-9)+ (e<gap+5?-(gap+5-e)*(gap+5-e)*.10f:0)+2.5f*texn(Tfbm,x,y);z=max(z,-26.f);
        for(auto&bb:B){float d2=(x-bb.x)*(x-bb.x)+(y-bb.y)*(y-bb.y);if(d2<bb.R*bb.R){float zb=bb.z-sqrtf(bb.R*bb.R-d2);if(z>zb)z=zb;}}}
      Z[i]=z;}
    tk(1);// normals
    #pragma omp parallel for
    for(int y=1;y<GH-1;y++){float*z=&Z[(size_t)y*GW];for(int x=1;x<GW-1;x++){NX[(size_t)y*GW+x]=(z[x+1]-z[x-1])*.5f;NY[(size_t)y*GW+x]=(z[x+GW]-z[x-GW])*.5f;}}
    tk(2);// shadow horizon sweep, light from +y
    {float sx=KL.x/KL.y,dz=KL.z/KL.y;static F hz;hz.assign(N,-1e6f);float soft=M==SAND?9:M==PINS?5:M==MERCURY?60:7;
      for(int y=GH-2;y>=0;y--){float*o=&hz[(size_t)y*GW],*pz=&Z[(size_t)(y+1)*GW],*ph=&hz[(size_t)(y+1)*GW];float s0=sx;int i0=(int)floorf(s0);float fx=s0-i0;int a=max(0,-i0),b=min(GW,GW-1-i0);
        for(int x=a;x<b;x++){float e0=max(pz[x+i0],ph[x+i0]),e1=max(pz[x+i0+1],ph[x+i0+1]);o[x]=e0*(1-fx)+e1*fx-dz;}}
      #pragma omp parallel for
      for(size_t i=0;i<N;i++)Sh[i]=1-ss(-1.0f,soft,hz[i]-Z[i]);}
    tk(3);// AO from 4x downsampled blur
    {int w=GW/4,hh=GH/4;static F d,e;d.assign(w*hh,0);e.assign(w*hh,0);
      #pragma omp parallel for
      for(int y=0;y<hh;y++)for(int x=0;x<w;x++){float s=0;for(int j=0;j<4;j++)for(int i=0;i<4;i++)s+=Z[(size_t)(y*4+j)*GW+x*4+i];d[y*w+x]=s/16;}
      for(int n=0;n<3;n++){
        #pragma omp parallel for
        for(int y=0;y<hh;y++)for(int x=0;x<w;x++){int a=max(0,x-2),b=min(w-1,x+2),c=max(0,x-1),g=min(w-1,x+1);e[y*w+x]=(d[y*w+a]+d[y*w+b]+d[y*w+c]+d[y*w+g]+d[y*w+x])*.2f;}
        #pragma omp parallel for
        for(int y=0;y<hh;y++)for(int x=0;x<w;x++){int a=max(0,y-2),b=min(hh-1,y+2),c=max(0,y-1),g=min(hh-1,y+1);d[y*w+x]=(e[a*w+x]+e[b*w+x]+e[c*w+x]+e[g*w+x]+e[y*w+x])*.2f;}}
      float sc=M==PINS?.018f:M==SAND?.055f:.045f;
      #pragma omp parallel for
      for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){float gx=cl((x-1.5f)*.25f,0,w-1.01f),gy=cl((y-1.5f)*.25f,0,hh-1.01f);int ix=gx,iy=gy;float fx=gx-ix,fy=gy-iy;float*u=&d[iy*w+ix];float m=(u[0]*(1-fx)+u[1]*fx)*(1-fy)+(u[w]*(1-fx)+u[w+1]*fx)*fy;AO[(size_t)y*GW+x]=cl(1-(m-Z[(size_t)y*GW+x])*sc,.18f,1.12f);}}
    tk(4);// low res radiance for reflections
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<LH;y++)for(int x=0;x<LW;x++){V s={0,0,0};auto sv=B;for(int k=0;k<4;k++){float gx=x*8+1+(k&1)*4,gy=y*8+1+(k>>1)*4;float z=Z[(size_t)gy*GW+(int)gx];s=s+shade(gx,gy,z,norm({0,-.4f,.9f}),true,.6f);}float*o=&low[(y*LW+x)*3];o[0]=s.x*.25f;o[1]=s.y*.25f;o[2]=s.z*.25f;}
    tk(5);// ---- pixels
    float zt0=M==MOSS?72:M==HONEY?40:M==SAND?45:M==SNOW||M==FOAM?45:M==MERCURY?70:M==VELVET?25:14,zbm=M==PINS?-92:M==CRUST?-30:-110;
    V Cg=C-V{GX0,GY0,0};int TW=GW/32+1,TH=GH/32+1;static F tm,t2;tm.assign(TW*TH,-1e9f);t2=tm;
    if(M==MOSS){
      #pragma omp parallel for
      for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){size_t i=(size_t)y*GW+x;tmp[i]=max(56+h[i]*.62f+10*texn(Tfbm,x,y),h[i]+18);}}
    F&ZZ=M==MOSS?tmp:Z;
    #pragma omp parallel for
    for(int ty=0;ty<TH;ty++)for(int y=ty*32;y<min(GH,ty*32+32);y++)for(int x=0;x<GW;x++){float&m=tm[ty*TW+x/32];m=max(m,ZZ[(size_t)y*GW+x]);}
    for(int y=0;y<TH;y++)for(int x=0;x<TW;x++){float m=-1e9f;for(int b=max(0,y-3);b<=min(TH-1,y+2);b++)for(int a=max(0,x-1);a<=min(TW-1,x+1);a++)m=max(m,tm[b*TW+a]);t2[y*TW+x]=m+1;}
    #pragma omp parallel for schedule(dynamic,8)
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){V d=ray(i,j);float iz=-1/d.z;float sx=d.x*iz,sy=d.y*iz;V A=Cg+d*((zt0-Cg.z)/d.z);V c;float zt=min(zt0,t2[(int)cl(A.y/32,0,TH-1)*TW+(int)cl(A.x/32,0,TW-1)]);A=A+d*((zt-zt0)/d.z);
      float z=zt,gx=A.x,gy=A.y,layer=1;bool hit=false;
      if(M==MOSS){float st=2.8f;float j0=0;for(z=zt-j0;z>-60;z-=st){gx=A.x+sx*(zt-z);gy=A.y+sy*(zt-z);int I=(int)cl(gy,0,GH-1)*GW+(int)cl(gx,0,GW-1);float b=h[I],top=tmp[I],base=b-6;float u=(z-base)/(top-base);if(u<0){layer=0;hit=true;break;}if(u>1)continue;
            float bn=u*u*44;float s=texn(Tstrand,(int)(gx-nx_[I]*bn+.5f),(int)(gy-ny_[I]*bn+.5f));if(s>u*.86f+.06f){layer=u;hit=true;break;}}
        if(!hit)layer=0;
      }else{ float st=M==PINS?4:3.f,pz=zt;for(;z>zbm;z-=st){gx=A.x+sx*(zt-z);gy=A.y+sy*(zt-z);int I=(int)cl(gy+.5f,0,GH-1)*GW+(int)cl(gx+.5f,0,GW-1);if(Z[I]>=z){float lo=z,hi=min(zt,z+st);for(int k=0;k<4;k++){float m=(lo+hi)*.5f;gx=A.x+sx*(zt-m);gy=A.y+sy*(zt-m);if(bil(Z,gx,gy)>=m)lo=m;else hi=m;}z=lo;break;}}
        gx=A.x+sx*(zt-z);gy=A.y+sy*(zt-z);(void)pz;}
      V Vw=d*-1;V P={gx,gy,z};float tg=dot(P-Cg,d);int bi=-1;float bt=1e9;float edge=0;for(int b=0;b<nb;b++){V o=V{B[b].x,B[b].y,B[b].z}-Cg;float t=dot(o,d);float d2=dot(o,o)-t*t;float R2=B[b].R*B[b].R;if(d2<R2){float t0=t-sqrtf(R2-d2);if(t0<tg&&t0<bt){bt=t0;bi=b;edge=cl((B[b].R-sqrtf(d2))/1.2f);}}}
      if(bi>=0){c=shadeBall(B[bi],Cg+d*bt,Vw);if(edge<1)c=mix(shade(gx,gy,z,Vw,false,layer),c,edge);}
      else c=shade(gx,gy,z,Vw,false,layer);
      float*o=&im[(j*W+i)*3];o[0]=min(c.x,12.f);o[1]=min(c.y,12.f);o[2]=min(c.z,12.f);}
    tk(6);// ---- post: tilt-shift focus, bloom, vignette, filmic
    int w2=W/2,h2=H/2;F half(w2*h2*3),blm(w2*h2*3);
    #pragma omp parallel for
    for(int y=0;y<h2;y++)for(int x=0;x<w2;x++)for(int c=0;c<3;c++){float s=0;for(int k=0;k<4;k++)s+=im[((y*2+(k>>1))*W+x*2+(k&1))*3+c];s*=.25f;half[(y*w2+x)*3+c]=s;blm[(y*w2+x)*3+c]=max(0.f,s-1.0f);}
    F b2=half;blur3(half,w2,h2,2);blur3(half,w2,h2,2);b2=half;blur3(b2,w2,h2,6);blur3(b2,w2,h2,6);blur3(blm,w2,h2,9);blur3(blm,w2,h2,9);blur3(blm,w2,h2,14);
    #pragma omp parallel for
    for(int j=0;j<H;j++){float v=(j/(float)H-.54f)*2;float coc=ss(.42f,1.05f,fabsf(v))*(v<0?1.f:.85f);float c1=ss(0,.75f,coc),c2=cl(coc*2-1);
      for(int i=0;i<W;i++){float hx=cl(i*.5f-.25f,0,w2-1.01f),hy=cl(j*.5f-.25f,0,h2-1.01f);int ix=hx,iy=hy;float fx=hx-ix,fy=hy-iy;float u=(i/(float)W-.5f)*2;float vg=1-.34f*cl(u*u*.6f+v*v*.6f);
        for(int c=0;c<3;c++){auto g=[&](F&a){float*p=&a[(iy*w2+ix)*3+c];return (p[0]*(1-fx)+p[3]*fx)*(1-fy)+(p[w2*3]*(1-fx)+p[w2*3+3]*fx)*fy;};
          float x=im[(j*W+i)*3+c];if(c1>0)x=mixf(x,g(half),c1);if(c2>0)x=mixf(x,g(b2),c2);x+=g(blm)*.30f;x*=vg*dim*1.12f;
          x=cl((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));{float g=sqrtf(x)*4095;int k=(int)g;x=GL[k]+(GL[k+1]-GL[k])*(g-k);}
          float n=DN[((j&255)<<8|(i&255))];out[(j*W+i)*3+c]=(unsigned char)cl(x*255+n+.5f,0,255);}}}
    tk(7);
    if(fwrite(out.data(),1,out.size(),stdout)!=out.size())break;
  }
  if(getenv("PROF"))fprintf(stderr,"%s sim %.0f comp %.0f nrm %.0f shad %.0f ao %.0f low %.0f px %.0f post %.0f ms/frame\n",names[M],TT[0]*1e3/nf,TT[1]*1e3/nf,TT[2]*1e3/nf,TT[3]*1e3/nf,TT[4]*1e3/nf,TT[5]*1e3/nf,TT[6]*1e3/nf,TT[7]*1e3/nf);
  fclose(fe);return 0;}
