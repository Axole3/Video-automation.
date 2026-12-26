"""Undertow audio: every sound is driven by the same path + contact events that draw the picture."""
import os, numpy as np
from scipy.signal import oaconvolve, butter, sosfilt, sosfiltfilt
SR=48000
_h=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kemar48.npz')); HAZ=_h['az']; HIR=_h['ir']
# grains: (count per px travelled, f0 lo, f0 hi, decay ms, gain)   fric: (lo, hi, gain)   ev: event kernels
MAT={
 'sand':   dict(grains=[(.9,3200,7500,1.6,.55),(.5,1400,3200,3,.6),(.10,500,1200,7,.7)], fric=[(900,5200,.35),(250,900,.30)], body=.55, settle=1.0),
 'velvet': dict(grains=[(.25,1800,4200,2.5,.18)], fric=[(500,3600,.75),(180,700,.65)], body=.45, settle=.15),
 'honey':  dict(grains=[(.03,1500,3200,5,.30)], fric=[(180,900,.40)], body=.70, bubbles=(.055,160,520,45,1.5), settle=.5),
 'snow':   dict(grains=[(.55,2200,5200,3,.55),(.35,700,1900,8,.9)], fric=[(500,3000,.35)], body=.6, crunch=.85, settle=.5),
 'moss':   dict(grains=[(.35,2500,6500,2,.35),(.12,800,2000,6,.35)], fric=[(700,4500,.55),(200,800,.35)], body=.45, settle=.4),
 'pins':   dict(grains=[(.02,2500,4500,2,.15)], fric=[(300,1200,.10)], body=.45, settle=.0, ev='pin'),
 'foam':   dict(grains=[(1.3,3500,9000,1.0,.40),(.35,1200,3000,3,.35)], fric=[(300,1600,.25)], body=.5, settle=2.2, tame=1.7),
 'mercury':dict(grains=[], fric=[(150,600,.22)], body=.6, bubbles=(.075,260,1150,38,1.6), settle=.6),
 'crust':  dict(grains=[(.10,2500,6000,2,.35),(.05,900,2200,5,.3)], fric=[(300,1500,.22)], body=.6, settle=.3, ev='crack'),
 'sequin': dict(grains=[(.12,3000,6500,2,.18)], fric=[(1200,4500,.16)], body=.4, settle=.1, ev='sequin'),
}
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,min(hi,23000)],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def pink(n,rng):
    m=1<<int(np.ceil(np.log2(max(n,2)))); f=np.fft.rfftfreq(m); f[0]=f[1]
    X=(rng.standard_normal(len(f))+1j*rng.standard_normal(len(f)))/np.sqrt(f); X[0]=0
    x=np.fft.irfft(X)[:n]; return (x/x.std()).astype(np.float32)
def slow(n,fc,rng):  # slow random modulation, mean 0 std 1
    k=max(8,int(n/SR*fc*6)); r=np.convolve(rng.standard_normal(k+8),np.hanning(9)[1:-1],'same')[4:4+k]; r/=r.std()+1e-9
    return np.interp(np.linspace(0,k-1,n),np.arange(k),r).astype(np.float32)
def kern(f,ms,rng,noise=.55):
    n=int(SR*ms*7/1000)+24; t=np.arange(n)/SR; a=(1-np.exp(-t/(.00022)))*np.exp(-t/(ms/1000))
    s=np.sin(2*np.pi*f*t+rng.uniform(0,6.28)); w=bp(rng.standard_normal(n+200),f*.6,min(f*1.6,20000),1)[200:]; w/=w.std()+1e-9
    k=a*(s*(1-noise)+w*noise*.8); return k/np.sqrt((k**2).sum())
def sprinkle(rate,spec,rng,nk=10):
    """Poisson grains with time varying rate (per second) through a bank of nk kernels."""
    n=len(rate); lam=rate/SR/nk; y=np.zeros(n,np.float32); lo,hi,ms,g=spec
    for i in range(nk):
        hit=np.flatnonzero(rng.random(n)<lam)
        if not len(hit): continue
        tr=np.zeros(n,np.float32); np.add.at(tr,hit,np.exp(rng.normal(-.35,.8,len(hit))).clip(0,3.2)*rng.choice([-1,1],len(hit)))
        y+=oaconvolve(tr,kern(np.exp(rng.uniform(np.log(lo),np.log(hi))),ms*rng.uniform(.6,1.5),rng).astype(np.float32))[:n]
    return y*g
def place(y,t,k,a):
    i=int(t*SR)
    if i<0 or i>=len(y): return
    m=min(len(k),len(y)-i); y[i:i+m]+=k[:m]*a
def bubble(rng,lo,hi,ms):
    f=np.exp(rng.uniform(np.log(lo),np.log(hi))); d=ms/1000*rng.uniform(.6,1.6)*np.sqrt(500/f); n=int(SR*d*7); t=np.arange(n)/SR
    rise=1+rng.uniform(.15,.55)*(1-np.exp(-t/(d*.8))); ph=2*np.pi*np.cumsum(f*rise)/SR
    k=np.sin(ph)*np.exp(-t/d)*(1-np.exp(-t/.0015)); return (k/np.sqrt((k**2).sum())).astype(np.float32)
def evbank(kind,rng):
    out=[]
    for i in range(24):
        n=int(SR*.12); t=np.arange(n)/SR; k=np.zeros(n)
        if kind=='pin':     # soft little wooden/metal toks
            f=rng.uniform(420,980); 
            for r,g,d in((1,1,.016),(2.76,.45,.007),(5.4,.16,.0035)): k+=g*np.sin(2*np.pi*f*r*t)*np.exp(-t/d)
        elif kind=='crack': # crisp porcelain snap with a tiny tail of debris
            for j in range(rng.integers(3,8)):
                o=int(SR*rng.exponential(.012)) if j else 0; kk=kern(rng.uniform(1300,5200),rng.uniform(1.2,4),rng,.5); m=min(len(kk),n-o)
                if m>0: k[o:o+m]+=kk[:m]*rng.uniform(.2,.8 if j else 1.4)
            k+=.5*np.sin(2*np.pi*rng.uniform(260,520)*t)*np.exp(-t/.012)
        else:               # sequin flip: papery tick pair
            for o,g in((0,1),(int(SR*rng.uniform(.006,.014)),.55)):
                kk=kern(rng.uniform(1600,3800),rng.uniform(1.5,3),rng,.7); k[o:o+len(kk)]+=kk*g
        k*=(1-np.exp(-t/.0003)); out.append((k/np.sqrt((k**2).sum())).astype(np.float32))
    return out

def spatial(mono,az,near,block=1024):
    """Time varying binaural placement with measured KEMAR responses, plus near-field level cues."""
    n=len(mono); hop=block; win=np.hanning(2*hop+1)[:-1].astype(np.float32); L=HIR.shape[1]; N=4096
    x=np.concatenate([np.zeros(hop,np.float32),mono,np.zeros(3*hop,np.float32)]); nb=(n+2*hop)//hop
    idx=np.arange(nb)*hop; c=np.clip(idx,0,n-1); a=az[c]%360; nr=near[c]
    fr=np.lib.stride_tricks.sliding_window_view(x,2*hop)[idx]*win
    X=np.fft.rfft(fr,N,axis=1)
    H=np.fft.rfft(HIR,N,axis=1)               # az, f, ear
    j=np.searchsorted(HAZ,a,'right')-1; j2=(j+1)%len(HAZ); a2=np.where(j2==0,360,HAZ[j2]); w=((a-HAZ[j])/(a2-HAZ[j]))[:,None]
    side=np.sin(np.deg2rad(a))                # + = one ear; KEMAR data az>0 handled by EAR below
    f=np.fft.rfftfreq(N,1/SR); out=np.zeros((n+4*hop+N,2),np.float32)
    for e in(0,1):
        s=side if e==EAR else -side           # s=+1: this ear is the near one
        g=10**((np.clip(s,0,1)*5*nr-np.clip(-s,0,1)*11*nr)/20)      # near field: big level difference, lows included
        sh=np.exp(-np.clip(-s,0,1)[:,None]*nr[:,None]*(f/5000)[None])  # extra head shadow
        Y=X*(H[j,:,e]*(1-w)+H[j2,:,e]*w)*g[:,None]*sh; y=np.fft.irfft(Y,N,axis=1).astype(np.float32)
        for o in range(4):                    # overlap add in non overlapping strides
            sel=np.arange(o,nb,4)
            if len(sel): 
                seg=y[sel].reshape(-1); st=sel[0]*hop; m=min(len(seg),len(out)-st); out[st:st+m,e]+=seg[:m]
    return out[hop:hop+n]
EAR=int(np.argmax((HIR[np.argmin(abs(HAZ-90))]**2).sum(0)))   # ear index that is loud for az=+90

def synth(c,material,evfile,seed=0,dark=0.0):
    """dark 0..1 : overall darkness offset (used by the sleep video)"""
    M=MAT[material]; rng=np.random.default_rng(seed+1000); fps=1/(c['t'][1]-c['t'][0]); n=int(round(c['n']/fps*SR)); ts=np.arange(n)/SR
    up=lambda a: np.interp(ts,c['t'],a).astype(np.float32)
    drop=up(c['drop']); hush=up(c['hush']); press=up(c['press']/c['press'].max()); land=c['W']>c['H']
    # highs leave ~0.35 s before the press is felt: the 5 kHz dip precedes the tingle
    d=np.interp(ts+.30,c['t'],c['drop']).astype(np.float32); D=np.clip(np.maximum(d,dark if np.isscalar(dark) else dark[:n]),0,1)
    nb=len(c['x']); bs=[0,nb//2,nb-1] if nb>2 else range(nb); out=np.zeros((n,2),np.float32)
    ev=np.fromfile(evfile,np.float32).reshape(-1,4) if 'ev' in M else np.zeros((0,4)); bank=evbank(M['ev'],rng) if 'ev' in M else []
    g0=1/np.sqrt(len(bs))
    for b in bs:
        v=up(c['v'][b]); v=np.sqrt(np.maximum(lp(v**2,12),0)); vv=v*(540/ (c['W']/2)*.5+.5); rel=np.clip(vv/260,0,2.2)
        y=np.zeros(n,np.float32)
        for r,lo,hi,ms,g in M['grains']: y+=sprinkle(r*vv,(lo,hi,ms,g),rng)
        flut=np.exp(.28*slow(n,9,rng)+.22*slow(n,28,rng))
        for lo,hi,g in M['fric']: y+=bp(pink(n,rng),lo,hi)*g*1.5*rel**1.15*flut
        if 'crunch' in M:            # snow: stick-slip packing at ~26 per s of travel
            ph=np.cumsum(vv)/SR/9.5; tr=np.flatnonzero(np.diff(np.floor(ph+.12*slow(n,20,rng)))>0)
            ks=[lp(kern(rng.uniform(500,1700),rng.uniform(7,16),rng,.85),4200) for _ in range(16)]
            for i in tr: place(y,i/SR,ks[rng.integers(16)],M['crunch']*rng.lognormal(0,.35)*min(1.3,rel[i]+.25))
        if 'bubbles' in M:
            r,lo,hi,ms,g=M['bubbles']; hit=np.flatnonzero(rng.random(n)<(r*vv+drop*4.5+hush*1.1)/SR)
            for i in hit: k=.55 if drop[i]>.5 else 1; place(y,i/SR,bubble(rng,lo*k,hi*k,ms),g*rng.lognormal(-.3,.5)*(1-.45*hush[i]))
        if len(ev) and b==bs[0] or (len(ev) and nb>1):
            for t,x,s,k in ev:
                if nb>1 and (x>0)!=(c['x'][b][min(int(t*fps),c['n']-1)]>0): continue
                g={'pin':.95,'crack':1.5,'sequin':.8}[M['ev']]*(.35+.65*s)*(.45 if k==1 else 1); place(y,t,bank[rng.integers(len(bank))],g*rng.lognormal(0,.25))
        if 'tame' in M:              # dense fizz: round off the treble spikes so it never prickles at the ear
            h=hp(y,2200); r=np.sqrt((h[rel>.1]**2).mean()+1e-12)*M['tame']; y=lp((y-h)+.8*r*np.tanh(h/r),8500,1)
        # the DROP: same texture heard through skin - lows bloom, highs are gone
        body=lp(pink(n,rng),150,2)+.6*bp(pink(n,rng),150,420)
        rough=1+.55*np.sin(2*np.pi*40*ts+1.5*slow(n,3,rng))                      # 40 Hz band energy
        swell=.62+.38*np.sin(2*np.pi*(ts/1.6))
        body=body*rough*(M['body']*(.16*np.minimum(rel,1)*press+.95*drop*swell*(.75+.25*np.minimum(rel*4,1))))
        hiss=bp(pink(n,rng),250,1000)*drop*.20*flut
        dk=lp(y,620,2)*2.6; bright=y*(1-D)**1.6; low=dk*(D*(.55+.45*drop))+hiss
        # the HUSH: a few settling grains, then nothing
        if M['settle']: 
            s=sprinkle(26*M['settle']*hush*np.exp(-2.6*np.interp(ts,c['t'],np.clip(c['u']-7.2,0,9))),(900,3800,3,.32),rng)
        # balance: the drop must feel as loud as the glide, only darker
        gl=(drop<.05)&(hush<.05)&(rel>.1); dr=drop>.7; rms=lambda q,m: np.sqrt((q[m]**2).mean()+1e-12) if m.any() else 1
        G=np.clip(1.0*rms(bright,gl)/rms(low+body,dr),.2,12) if np.max(dark)<.05 else np.clip(.09/rms(low+body,dr),.3,8)
        bg=1+(G-1)*np.maximum(drop,D if np.max(dark)>=.05 else 0)
        y=bright+(low+body)*bg+(s if M['settle'] else 0)
        xn=up(c['x'][b])/(c['W']/2); yn=up(c['y'][b])/(c['H']/2)
        lat=np.clip(xn/.80,-1,1); az=np.rad2deg(np.arcsin(lat*.985)); az=az+np.clip(-yn*28*np.abs(lat),-14,24)*np.sign(lat)
        near=np.abs(lat)**1.5; dist=.50+.50*near        # loudness looms as it reaches the ear
        out+=spatial(y*dist*g0,az if EAR==1 else -az,near)
    return out
def master(x,target,fade=0):
    """gentle low cut, loudness target (LUFS-ish via K-weight), soft ceiling, faint room bed"""
    rng=np.random.default_rng(7); x=np.stack([hp(x[:,e],28)+0 for e in(0,1)],1)
    bed=np.stack([lp(pink(len(x),rng),500,1) for _ in(0,1)],1); 
    k=loud(x); x=x*10**((target-k)/20); x+=bed*10**(-66/20)
    pk=.60; a=np.abs(x); x=np.where(a>pk,np.sign(x)*(pk+(.84-pk)*np.tanh((a-pk)/(.84-pk))),x)
    if fade: 
        m=int(fade*SR); r=np.sin(np.linspace(0,np.pi/2,m))[:,None]; x[:m]*=r; x[-m:]*=r[::-1]
    return x.astype(np.float32)
def loud(x):
    e=0
    for c in(0,1):
        y=hp(x[:,c],60); y=y+.58*hp(y,1700); m=len(y)//19200; p=(y[:m*19200].reshape(m,-1)**2).mean(1); e=e+p
    p=e[e>1e-7]; p=p[p>p.mean()*.1]; return -.691+10*np.log10(p.mean())
