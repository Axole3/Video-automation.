"""Undertow choreography: Glide (crisp, 1.6 s pulses) -> Drop (press + highs vanish at one ear) -> Hush (tingle window)."""
import numpy as np
CYC, GLIDE, DROP, PULSE = 9.6, 5.2, 2.0, 1.6
FPS = 30

# material: ball material, radius, glide press, drop press, balls, motion style
LOOK = {
 'sand':   dict(ball=1, R=48,  p0=19, p1=30,  style='rake'),
 'velvet': dict(ball=3, R=150, p0=9,  p1=24,  style='wave'),
 'honey':  dict(ball=2, R=135, p0=26, p1=62,  style='wave'),
 'snow':   dict(ball=0, R=130, p0=44, p1=74,  style='loops'),
 'moss':   dict(ball=4, R=150, p0=30, p1=62,  style='loops'),
 'pins':   dict(ball=0, R=185, p0=46, p1=72,  style='wave'),
 'foam':   dict(ball=4, R=105, p0=40, p1=68,  style='twin'),
 'mercury':dict(ball=3, R=120, p0=34, p1=66,  style='wave'),
 'crust':  dict(ball=1, R=165, p0=12, p1=22,  style='cross'),
 'sequin': dict(ball=2, R=170, p0=20, p1=30,  style='zigzag'),
}
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)

def make(material, ncyc, W, H, seed=0, style=None, slow=1.0):
    """slow>1 stretches the whole cycle. Returns dict of per-frame arrays."""
    L=LOOK[material]; style=style or L['style']; rng=np.random.default_rng(seed)
    cyc=CYC*slow; n=int(round(cyc*ncyc*FPS)); t=np.arange(n)/FPS
    land=W>H; E=(W/2)*(0.80 if land else 0.86); Yh=H*(0.33 if land else 0.33)
    ci=np.minimum((t/cyc).astype(int),ncyc-1); u=(t-ci*cyc)/slow
    g=np.clip(u/GLIDE,0,1)
    # pulsing progress: advances in 1.6 s strokes; last stroke lands exactly on the ear
    def prog(u):
        k=2*np.pi/PULSE; a=.80
        f=lambda s: s-a*np.sin(k*(s-.15))/k
        w=np.clip(u,0,GLIDE); return (f(w)-f(0))/(f(GLIDE)-f(0))
    p=prog(u); p=.75*p+.25*smooth(g)
    lanes=rng.uniform(-1,1,ncyc+1)*.75; lanes[1::2]=np.abs(lanes[1::2])*np.sign(rng.uniform(-1,1)); lanes[::2]=-np.sign(lanes[1])*np.abs(lanes[::2]); lanes[-1]=lanes[0]
    drop=smooth((u-(GLIDE-.55))/.75)*(1-smooth((u-(GLIDE+DROP))/.9))
    hold=smooth((u-GLIDE+.3)/.5)*(1-smooth((u-(GLIDE+DROP-.2))/.6))
    env=np.sin(np.pi*g)  # 0 at both ends so paths join smoothly
    balls=[]
    sgn=np.where(ci%2==0,1.,-1.)      # travel direction
    if style=='twin':                 # both ears at once: apart, then back together
        x=np.where(ci%2==0,mix(.17,.86 if not land else .8,p),mix(.86 if not land else .8,.17,p))*W/2
        y0=lanes[ci]+(lanes[ci+1]-lanes[ci])*p
        for s in(-1,1):
            balls.append((s*x+hold*16*np.cos(u*2.4), y0*Yh*.7+s*env*Yh*.45*np.sin(g*np.pi*2)+hold*16*np.sin(u*2.4)))
    else:
        x=sgn*(-1+2*p)*E; y=(lanes[ci]+(lanes[ci+1]-lanes[ci])*p)*Yh
        if 'wave' in style: y=y+env*np.sin(p*np.pi*3)*Yh*.42
        if style=='zigzag': y=y+env*np.sin(p*np.pi*6)*Yh*.55
        if 'arc' in style: y=y*.6-sgn*env*Yh*.75
        if 'loops' in style:
            a=p*np.pi*2*(4 if land else 3); r=(130 if not land else 170)*env
            x=x-sgn*np.sin(a)*r; y=y+(1-np.cos(a))*r*.9*np.sign(-lanes[ci]+1e-9)
        x=x+hold*18*np.cos(u*2.4)*1.0; y=y+hold*18*np.sin(u*2.4)
        if 'rake' in style:
            k=5; sp=L['R']*2.5
            for j in range(k): balls.append((x*(.97),y*.8+(j-(k-1)/2)*sp+0*x))
        else: balls.append((x,y))
    press=L['p0']+(L['p1']-L['p0'])*drop
    lift=1-.45*smooth((u-(GLIDE+DROP))/1.2)*(1-smooth((u-9.0)/.6))
    XY=np.array(balls)                 # nb,2,n
    v=np.linalg.norm(np.gradient(XY,axis=2),axis=1)*FPS   # px/s
    return dict(t=t,x=XY[:,0],y=XY[:,1],v=v,press=press*lift,drop=drop,hold=hold,u=u,ci=ci,W=W,H=H,R=L['R'],n=n,
                hush=smooth((u-(GLIDE+DROP))/.8),cyc=cyc)
def mix(a,b,t): return a+(b-a)*t

def write(c, fn, dim=None):
    nb=len(c['x']); n=c['n']; a=np.zeros((n,1+nb*4),np.float32); a[:,0]=1 if dim is None else dim
    for b in range(nb): a[:,1+b*4]=c['x'][b]; a[:,2+b*4]=c['y'][b]; a[:,3+b*4]=c['press']; a[:,4+b*4]=c['R']
    with open(fn,'wb') as f: np.array([n,nb],np.int32).tofile(f); np.array([FPS],np.float32).tofile(f); a.tofile(f)
