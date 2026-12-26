"""python3 make.py short <n|all> | block <name|all> | long <garden|tingle|descent> | sheet"""
import os,sys,subprocess as sp,numpy as np,soundfile as sf
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import choreo,sound
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.environ.get('OUT',HERE+'/../out'); TMP=OUT+'/work'; os.makedirs(TMP,exist_ok=True)
FPS=choreo.FPS; SR=sound.SR
SHORTS=[ # slug, material, seed, title
 ('01_black_sand','sand',11,'black sand'),('02_midnight_velvet','velvet',12,'midnight velvet'),('03_honeycomb','honey',13,'warm honey'),
 ('04_first_snow','snow',14,'first snow'),('05_deep_moss','moss',15,'deep moss'),('06_ten_thousand_pins','pins',16,'brass pins'),
 ('07_both_ears','foam',17,'both ears at once'),('08_liquid_lilac','mercury',18,'liquid lilac'),('09_kintsugi','crust',19,'kintsugi'),
 ('10_sequin_tide','sequin',20,'sequin tide')]
W2,H2=1920,1080
# name: (material, seed, style, cycles, slow)
BLOCKS={**{f'tingle_{m}':(m,40+i,None,4,1.0) for i,(_,m,_,_) in enumerate(SHORTS)},
 'garden_a':('sand',71,'rake',6,1.0),'garden_b':('sand',72,'rake_wave',6,1.0),'garden_c':('sand',73,'rake_arc',6,1.0),
 **{f'descent_{m}':(m,80+i,st,4,1.35) for i,(m,st) in enumerate([('snow','wave'),('honey','loops'),('mercury','cross'),('moss','wave'),('velvet','loops')])}}
def font(sz,w='Light'):
    return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',sz)
PALE={'snow','foam','pins','crust'}   # white type vanishes on these
def card(fn,W,H,lines,y,x=None,dark=False):
    """lines: (text,size,weight,alpha)"""
    im=Image.new('RGBA',(W,H),(0,0,0,0)); sh=Image.new('L',(W,H),0); a=Image.new('L',(W,H),0); ds,da=ImageDraw.Draw(sh),ImageDraw.Draw(a)
    for t,s,w,al in lines:
        f=font(s,w); tw=da.textlength(t,font=f); px=(W-tw)/2 if x is None else x
        ds.text((px,y),t,font=f,fill=200); da.text((px,y),t,font=f,fill=int(255*al)); y+=int(s*1.5)
    sh=sh.filter(ImageFilter.GaussianBlur(16)).point(lambda v:min(255,int(v*1.5)))
    g=(255,253,250,255) if dark else (0,0,0,150); im=Image.new('RGBA',(W,H),g); im.putalpha(sh.point(lambda v:int(v*(.8 if dark else .6))))
    top=Image.new('RGBA',(W,H),(34,30,34,0) if dark else (255,250,242,0)); top.putalpha(a); im.alpha_composite(top); im.save(fn)
def frames(m,c,name,start,count,venc,W,H,vf=None,extra=[]):
    p=f'{TMP}/{name}.path'; ev=f'{TMP}/{name}.ev'; choreo.write(c,p)
    r=sp.Popen([HERE+'/render',m,str(W),str(H),p,ev,str(choreo.LOOK[m]['ball']),'0',str(start)],stdout=sp.PIPE)
    sp.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',*extra,*(['-filter_complex',vf,'-map','[v]'] if vf else []),
            '-frames:v',str(count),*venc],stdin=r.stdout,check=True)
    r.stdout.close(); assert r.wait() in(0,-13,1)
    return ev
def extend(c,idx):   # frame index list -> new control dict
    d=dict(c); 
    for k in('x','y','v'): d[k]=c[k][:,idx]
    for k in('press','drop','hold','u','hush'): d[k]=c[k][idx]
    d['n']=len(idx); d['t']=np.arange(len(idx))/FPS; return d
V264=lambda crf,pre,mr:['-c:v','libx264','-preset',pre,'-crf',str(crf),'-maxrate',mr,'-bufsize','16M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','60','-bf','2']
def short(i):
    slug,m,seed,title=SHORTS[i]; W,H=1080,1920; c0=choreo.make(m,6,W,H,seed=seed); N=c0['n']; off=int(.8*FPS); pre=N if m=='sequin' else 2*N//6
    idx=np.arange(-pre+off,N+off)%N; c=extend(c0,idx)          # silent warm up cycles
    card(f'{TMP}/{slug}.png',W,H,[(title,76,'Light',.96),('headphones on',38,'Regular',.86),('the edge of the screen is your ear',38,'Regular',.86)],250,dark=m in PALE)
    vf="[0:v]format=yuv420p[b];[1:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st=3.6:d=0.9:alpha=1[t];[b][t]overlay=shortest=0:eof_action=pass[v]"
    v=f'{TMP}/{slug}.v.mp4'; ev=frames(m,c,slug,pre,N,V264(21,'faster','9M')+[v],W,H,vf,['-loop','1','-t','4.6','-r',str(FPS),'-i',f'{TMP}/{slug}.png'])
    if m!='sequin': head(i)
    finish(i,c,pre,ev)
def finish(i,c,pre,ev):
    slug,m,seed,title=SHORTS[i]; v=f'{TMP}/{slug}.v.mp4'
    a=sound.synth(c,m,ev,seed)[int(pre/FPS*SR):]; a=sound.master(a,-19,.02); sf.write(f'{TMP}/{slug}.wav',a,SR,subtype='PCM_24')
    sp.run(['ffmpeg','-loglevel','error','-y','-i',v,'-i',f'{TMP}/{slug}.wav','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart','-metadata','title='+title,f'{OUT}/shorts/{slug}.mp4'],check=True)
    print('done',slug,flush=True)
def head(i):
    """Close the loop. Pushed grains never return to where they were, so frame 0 cannot follow the last frame exactly.
    Render what really comes after the last frame, open the video with that, then dissolve into the original (same ball position)."""
    slug,m,seed,title=SHORTS[i]; W,H=1080,1920; c0=choreo.make(m,6,W,H,seed=seed); N=c0['n']; off=int(.8*FPS); pre=2*N//6; v=f'{TMP}/{slug}.v.mp4'
    k=sp.run(['ffprobe','-v','error','-select_streams','v','-skip_frame','nokey','-show_entries','frame=pts_time','-of','csv=p=0',v],capture_output=True,text=True).stdout.replace(',',' ').split()
    K=min(q for q in (round(float(t)*FPS) for t in k) if q>=180)
    c=extend(c0,np.arange(-pre+off,N+off+K)%N); card(f'{TMP}/{slug}.png',W,H,[(title,76,'Light',.96),('headphones on',38,'Regular',.86),('the edge of the screen is your ear',38,'Regular',.86)],250,dark=m in PALE)
    a,b=138/FPS,178/FPS
    vf=f"[0:v]format=yuv420p[n];[2:v]fps={FPS},format=yuv420p[o];[n][o]blend=all_expr='A+(B-A)*clip((T-{a})/({b}-{a}),0,1)':shortest=1[b];[1:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st=3.6:d=0.9:alpha=1[t];[b][t]overlay=eof_action=pass,format=yuv420p[v]"
    frames(m,c,slug+'_head',pre+N,K,V264(21,'faster','9M')+[f'{TMP}/{slug}.h.mp4'],W,H,vf,['-loop','1','-t','4.6','-r',str(FPS),'-i',f'{TMP}/{slug}.png','-i',v])
    sp.run(['ffmpeg','-loglevel','error','-y','-i',v,'-c','copy','-f','segment','-segment_times',str((K-.5)/FPS),'-reset_timestamps','1',f'{TMP}/{slug}.s%d.mp4'],check=True)
    with open(f'{TMP}/{slug}.txt','w') as fh: fh.write(f"file '{os.path.abspath(TMP)}/{slug}.h.mp4'\nfile '{os.path.abspath(TMP)}/{slug}.s1.mp4'\n")
    sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',f'{TMP}/{slug}.txt','-c','copy',f'{TMP}/{slug}.v2.mp4'],check=True); os.replace(f'{TMP}/{slug}.v2.mp4',v)
def reseam(name,D=45):
    """same idea for the long form scenes, which play several times in a row"""
    fn=f'{TMP}/{name}.mp4'; m,seed,style,ncy,slow=BLOCKS[name]
    if os.path.exists(fn+'.ok'): return
    if m not in('honey','pins','crust','sequin'):
        c0=choreo.make(m,ncy,W2,H2,seed=seed,style=style,slow=slow); N=c0['n']; pre=N//2 if ncy==4 else N//3
        frames(m,extend(c0,np.arange(-pre,N+D)%N),name+'_seam',pre+N,D,['-c:v','libx264','-preset','ultrafast','-qp','8','-pix_fmt','yuv420p',f'{TMP}/{name}_seam.mp4'],W2,H2)
        vf=f"[0:v]split[a][b];[a]trim=end_frame={D},setpts=PTS-STARTPTS[a1];[b]trim=start_frame={D},setpts=PTS-STARTPTS[b1];[1:v][a1]blend=all_expr='A+(B-A)*N/{D}'[h];[h][b1]concat=n=2[v]"
        sp.run(['ffmpeg','-loglevel','error','-y','-i',fn,'-i',f'{TMP}/{name}_seam.mp4','-filter_complex',vf,'-map','[v]','-frames:v',str(N),*V264(15,'veryfast','40M'),fn+'.tmp.mp4'],check=True); os.replace(fn+'.tmp.mp4',fn)
    open(fn+'.ok','w').close(); print('seam',name,flush=True)
def block(name):
    fn=f'{TMP}/{name}.mp4'
    if os.path.exists(fn): return
    m,seed,style,ncy,slow=BLOCKS[name]; c0=choreo.make(m,ncy,W2,H2,seed=seed,style=style,slow=slow); N=c0['n']; pre=N//2 if ncy==4 else N//3
    c=extend(c0,np.arange(-pre,N)%N); frames(m,c,name,pre,N,V264(15,'veryfast','40M')+[fn+'.tmp.mp4'],W2,H2); os.rename(fn+'.tmp.mp4',fn)
    print('done',name,flush=True)
def seg_audio(a):
    """audio for `passes` loops of a block: picture path repeats, every grain of sound is new"""
    name,passes,seed,dark=a; m,sd,style,ncy,slow=BLOCKS[name]; c0=choreo.make(m,ncy,W2,H2,seed=sd,style=style,slow=slow); N=c0['n']; pre=N//2 if ncy==4 else N//3
    c=extend(c0,np.arange(N*passes)%N); e=np.fromfile(f'{TMP}/{name}.ev',np.float32).reshape(-1,4); e=e[e[:,0]>=pre/FPS]; e[:,0]-=pre/FPS
    E=np.concatenate([e+np.array([k*N/FPS,0,0,0],np.float32) for k in range(passes)]); fn=f'{TMP}/{name}_{seed}.ev'; E.tofile(fn)
    n=int(round(c['n']/FPS*SR)); d=np.linspace(dark[0],dark[1],n).astype(np.float32) if dark[1]>0 else 0.0
    x=sound.synth(c,m,fn,seed,d); x*=10**((-22-sound.loud(x))/20); f=int(1.2*SR); r=np.sin(np.linspace(0,np.pi/2,f))[:,None]; x[:f]*=r; x[-f:]*=r[::-1]
    out=f'{TMP}/{name}_{seed}.npy'; np.save(out,x.astype(np.float32)); return out
LONG={
 'garden':dict(file='A_black_sand_garden',title=['black sand garden'],plan=[('garden_a',3),('garden_b',3),('garden_c',3),('garden_a',3),('garden_c',3),('garden_b',3),('garden_a',2)],lufs=-23),
 'tingle':dict(file='B_find_your_tingle',title=['find your tingle'],plan=[(f'tingle_{m}',3) for m in('sand','pins','velvet','honey','crust','moss','foam','sequin','snow','mercury')],lufs=-23),
 'descent':dict(file='C_the_descent',title=['the descent'],plan=[('descent_snow',5),('descent_honey',5),('descent_mercury',5),('descent_moss',5),('descent_velvet',8)],lufs=-25)}
RATE={'garden':'2400k','tingle':'2600k','descent':'2500k','tingle_moss':'3M'}   # keeps each long video under 400 MB
NAME={m:t for _,m,_,t in SHORTS}; NAME['foam']='soft foam'
def dur(b): _,_,_,n,s=BLOCKS[b]; return n*choreo.CYC*s
def longv(k):
    L=LONG[k]; plan=L['plan']; tot=sum(dur(b)*p for b,p in plan); t=0; jobs=[]; marks=[]
    for i,(b,p) in enumerate(plan):
        d=dur(b)*p; dk=(0,0) if k!='descent' else (max(0,t/tot*1.15-.12),max(.001,min(.92,(t+d)/tot*1.15-.12)))
        jobs.append((b,p,500+i,dk)); marks.append((t,b)); t+=d
    with ProcessPoolExecutor(1 if k=='descent' else 4) as e: A=list(e.map(seg_audio,jobs))
    x=np.concatenate([np.load(a) for a in A]); [os.remove(a) for a in A]
    if k=='descent': x*=(10**(np.interp(np.linspace(0,1,len(x)),[0,.3,.85,1],[0,-1.5,-9,-24])/20)).astype(np.float32)[:,None]
    x=sound.master(x,L['lufs'],2.0 if k!='descent' else 4.0); wav=f'{TMP}/{k}.wav'; sf.write(wav,x,SR,subtype='PCM_16'); del x
    parts=[]
    for i,(t0,b) in enumerate(marks):
        p=plan[i][1]; d=dur(b); lab=NAME[BLOCKS[b][0]]
        lines=[(L['title'][0],92,'Light',.96),('headphones on  ·  the edge of the screen is your ear',34,'Regular',.86)] if i==0 else [(lab,46,'Light',.9)]
        png=f'{TMP}/{k}_{i}.png'; dk=BLOCKS[b][0] in PALE; card(png,W2,H2,lines,400 if i==0 else 930,None if i==0 else 90,dk); show=i==0 or k=='tingle'
        if k=='tingle' and i==0: lines.append((lab,40,'Light',.8)); card(png,W2,H2,lines,390)
        for q in range(p):
            if k!='descent' and 0<q<p-1: key=f'{k}_mid_{b}'
            else: key=f'{k}_{i}_{q}'
            fn=f'{TMP}/{key}.seg.mp4'; parts.append(fn)
            if os.path.exists(fn): continue
            f=[]
            if q==0: f.append('fade=t=in:st=0:d=1.2')
            if q==p-1: f.append(f'fade=t=out:st={d-1.2}:d=1.2')
            if k=='descent':   # screen sinks to black over the video
                n0=(t0+q*d)/tot; n1=(t0+(q+1)*d)/tot; g=lambda u: float(np.interp(u,[0,.15,.55,.8,1],[.92,.80,.34,.07,0])); a,bb=g(n0),g(n1)
                df=d/max(a-bb,1e-6); S=(1-a)*df   # a slice of one long linear fade; shifted clock, because fade cannot start before 0
                f.append(f"setpts=PTS+{S:.5f}/TB,fade=t=out:st=0:d={df:.5f},setpts=PTS-{S:.5f}/TB")
            chain=(','.join(f) or 'null')
            vf=f'[0:v]{chain}[b]'
            inp=['-i',f'{TMP}/{b}.mp4']
            if q==0 and show: inp+=['-loop','1','-t','7','-r',str(FPS),'-i',png]; vf+=";[1:v]format=rgba,fade=t=in:st=1:d=1:alpha=1,fade=t=out:st=5.4:d=1.4:alpha=1[t];[b][t]overlay=eof_action=pass,format=yuv420p[v]"
            else: vf+=';[b]format=yuv420p[v]'
            sp.run(['ffmpeg','-loglevel','error','-y',*inp,'-filter_complex',vf,'-map','[v]','-frames:v',str(int(round(d*FPS))),*V264(23,'slow',RATE.get(b,RATE[k])),'-bufsize','5M','-g','150',fn+'.tmp.mp4'],check=True); os.rename(fn+'.tmp.mp4',fn)
    with open(f'{TMP}/{k}.txt','w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',f'{TMP}/{k}.txt','-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',f"{OUT}/long/{L['file']}.mp4"],check=True)
    print('done',k,[(f'{int(t//60)}:{int(t%60):02d}',NAME[BLOCKS[b][0]]) for t,b in marks],'total',tot,flush=True)
if __name__=='__main__':
    os.makedirs(OUT+'/shorts',exist_ok=True); os.makedirs(OUT+'/long',exist_ok=True); w,a=sys.argv[1],sys.argv[2]
    if w=='short': [short(i) for i in (range(10) if a=='all' else [int(a)-1])]
    if w=='head':   # patch finished shorts in place
        for i in (range(10) if a=='all' else [int(z)-1 for z in a.split(',')]):
            slug,m,seed,_=SHORTS[i]; head(i); v=f'{TMP}/{slug}.v.mp4'; t=f'{OUT}/shorts/{slug}.mp4'
            sp.run(['ffmpeg','-loglevel','error','-y','-i',v,'-i',t,'-map','0:v','-map','1:a','-c','copy','-movflags','+faststart','-metadata','title='+SHORTS[i][3],t+'.tmp.mp4'],check=True); os.replace(t+'.tmp.mp4',t); print('head',slug,flush=True)
    if w=='audio':   # new sound for one finished short, picture untouched
        i=int(a)-1; slug,m,seed,_=SHORTS[i]; c0=choreo.make(m,6,1080,1920,seed=seed); N=c0['n']; pre=N if m=='sequin' else 2*N//6
        finish(i,extend(c0,np.arange(-pre+int(.8*FPS),N+int(.8*FPS))%N),pre,f'{TMP}/{slug}.ev')
    if w=='block': [(block(b),reseam(b)) for b in (BLOCKS if a=='all' else [b for b in BLOCKS if b.startswith(a)])]
    if w=='long': longv(a)
