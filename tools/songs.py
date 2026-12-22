"""Arranges and renders the soundtrack. Needs tinysoundfont, numpy, ffmpeg and a General MIDI soundfont (tools/ms.sf3).
Notes are written as pitch=length in eighth notes (or the song's own unit); '-' is a rest, '~' joins bars for reading only.
python3 tools/songs.py [song ...]"""
import sys, re, os, subprocess, numpy as np, tinysoundfont as tsf
from tinysoundfont import Synth
SR=44100; N={'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}
def pit(t): m=re.match(r'([a-g])([#b]?)(-?\d)$',t); return N[m[1]]+{'#':1,'b':-1,'':0}[m[2]]+12*(int(m[3])+1)
def mel(s,tr=0):
    o=[];t=0
    for k in s.replace('~',' ').replace('|',' ').split():
        a,_,l=k.partition('='); l=float(l or 1)
        if a!='-':
            for q in a.split('+'): o.append((t,l,pit(q)+tr))
        t+=l
    return o,t
CH={'':(0,4,7),'m':(0,3,7),'5':(0,7,12),'7':(0,4,7,10),'dim':(0,3,6),'s':(0,5,7)}
def chd(c): m=re.match(r'([A-G][#b]?)(.*)',c); r=N[m[1][0].lower()]+{'#':1,'b':-1}.get(m[1][1:],0); return r,CH[m[2]]
class Song:
    def __init__(s,bpm,bar=8,unit=.5,kit=0,swing=0): s.bpm=bpm;s.bar=bar;s.u=60/bpm*unit;s.ev=[];s.ch={};s.kit=kit;s.len=0;s.sw=swing
    def tm(s,t):
        if s.sw and t%2>=1: t=t-(t%1)+ (t%1)+s.sw*(1-(t%1))
        return t*s.u
    def note(s,ins,t,l,p,v,pan=0,vol=100): s.ev.append((ins,s.tm(t),max(.03,l*s.u),int(p),min(1,v),pan,vol)); s.len=max(s.len,t+l)
    def lead(s,*a,**k): i=len(s.ev); s._lead(*a,**k); s.ev[i:]=[(*e,'L') for e in s.ev[i:]]
    def _lead(s,ins,at,m,v=.8,tr=0,leg=.95,pan=0,vol=100,acc=.1):
        o,_=mel(m) if isinstance(m,str) else m
        for t,l,p in o: s.note(ins,at*s.bar+t,l*leg,p+tr,v+(acc if t%(s.bar/2)==0 else 0)-(.06 if t%1 else 0),pan,vol)
    def bass(s,ins,at,prog,st,v=.8,o=36,vol=100):
        for i,c in enumerate(prog):
            for k,cc in enumerate(c.split('/')):
                r,q=chd(cc); n=len(c.split('/')); L=s.bar/n; r=(r-0)%12+o; r-=12 if r>o+7 else 0
                for t,l,d in st:
                    if t<L: s.note(ins,(at+i)*s.bar+k*L+t,l,r+(q[1] if d=='3' else d),v+(.1 if t==0 else 0),0,vol)
    def comp(s,ins,at,prog,st,v=.5,o=60,leg=.8,pan=0,vol=100,arp=None):
        for i,c in enumerate(prog):
            pr=c.split('/')
            for k,cc in enumerate(pr):
                r,q=chd(cc); L=s.bar/len(pr); P=sorted(((r+x-o+5)%12+o-5) for x in q) if ins not in(29,30) else [ (r+x) %12+ (o if j==0 else o+(12 if (r%12+7)>=12 and 0 else 0)) for j,x in enumerate(q[:1])]
                if ins in(29,30): b=(r%12)+o; b-=12 if b>o+7 else 0; P=[b,b+7,b+12]
                if arp:
                    t=0; j=0
                    while t<L-1e-6: a=arp[j%len(arp)]; s.note(ins,(at+i)*s.bar+k*L+t,st*leg,P[a%len(P)]+12*(a//len(P)),v+(.08 if j%4==0 else 0),pan,vol); t+=st; j+=1
                else:
                    for t,l in st:
                        if t<L:
                            for p in P: s.note(ins,(at+i)*s.bar+k*L+t,l*leg,p,v+(.08 if t==0 else 0),pan,vol)
    def drums(s,at,n,pat,v=.9,step=.5,fill=0):
        for b in range(n):
            for d,p in pat.items():
                p=p.replace(' ','')
                for i,c in enumerate(p*(int(s.bar/step)//len(p) or 1)):
                    if i*step>=s.bar: break
                    if fill and b==n-1 and i*step>=s.bar*.5 and d in(38,40,42,46,39): continue
                    if c!='.': s.note('dr',(at+b)*s.bar+i*step,.25,d,v*{'x':.85,'X':1,'o':.5}[c],0)
            if fill and b==n-1:
                k=int(s.bar*.5/step)
                for i in range(k): s.note('dr',(at+b)*s.bar+s.bar*.5+i*step,.25,(38,38,48,48,45,45,43,41)[i*8//k],v*(.55+.45*i/k))
    def crash(s,*at,v=.8):
        for a in at: s.note('dr',a*s.bar,1,49,v)
    def stem(s,evs,L,H):
        syn=Synth(gain=-8,samplerate=SR); sf=syn.sfload('tools/ms.sf3'); chs={}; nc=0; ev=[]; end=2*L+2*H
        for ins,t,l,p,v,pan,vol,*_ in evs:
            if ins not in chs:
                c=9 if ins=='dr' else nc+(nc>=9); chs[ins]=c
                if ins!='dr': nc+=1
                if ins=='dr': syn.program_select(c,sf,128,s.kit,True)
                else: syn.program_select(c,sf,0,ins,False)
                syn.control_change(c,7,int(vol)); syn.control_change(c,10,int(64+pan*50))
            for rep in(0,1): T=int(t*SR)+rep*L; ev+=[(T,1,chs[ins],p,v),(T+int(l*SR),0,chs[ins],p,0)]
        ev.sort(key=lambda e:(e[0],e[1])); pos=0; out=[]
        for T,on,c,p,v in ev:
            if T>end: break
            if T>pos: out.append(np.frombuffer(bytes(syn.generate(T-pos)),np.float32).copy()); pos=T
            (syn.noteon(c,p,int(max(1,min(127,v*118)))) if on else syn.noteoff(c,p))
        if end>pos: out.append(np.frombuffer(bytes(syn.generate(end-pos)),np.float32).copy())
        return np.concatenate(out).reshape(-1,2)
    def render(s,name,bars,gain=0):
        L=int(round(bars*s.bar*s.u*SR)); H=int(.3*SR); BS=(32,33,38,42,43); kind=lambda e:'lead' if len(e)>7 else 'dr' if e[0]=='dr' else 'bass' if e[0] in BS else 'comp'
        x=0; G=bars//4; TG={'lead':(-23,1),'dr':(-26,.8),'bass':(-28,.75),'comp':(-33,.8)}
        for k,(tg,am) in TG.items():
            evs=[e for e in s.ev if kind(e)==k]
            if not evs: continue
            y=s.stem(evs,L,H); m=y[L:2*L].mean(1); X=np.fft.rfft(m); f=np.fft.rfftfreq(L,1/SR); w=np.interp(f,[0,60,200,500,1000,5000,12000],[.05,.12,.35,.75,1,1.15,.8]); m=np.fft.irfft(X*w,L) # what the ear weighs
            lv=[10*np.log10((m[i*L//G:(i+1)*L//G]**2).mean()+1e-12) for i in range(G)]; g=[0 if v<-75 else max(-20,min(22,(tg-v)*am+(0 if am==1 else (1-am)*(tg+20-max(q for q in lv))))) for v in lv]
            t=np.arange(len(y))%L/L*G; e=np.interp(t,np.concatenate([[i+.0,i+.97] for i in range(G)]+[[G]]),np.concatenate([[v,v] for v in g]+[[g[0]]])); x=x+y*(10**(e/20))[:,None]
        # a short room, glue, level
        rng=np.random.default_rng(4); n=int(1.1*SR); ir=rng.standard_normal((n,2))*np.exp(-np.arange(n)/SR*5.5)[:,None]; ir[:int(.012*SR)]=0; ir=np.stack([np.convolve(ir[:,c],np.ones(5)/5,'same') for c in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); m=1<<int(np.ceil(np.log2(len(x)+n))); w=np.stack([np.fft.irfft(np.fft.rfft(x[:,c],m)*np.fft.rfft(ir[:,c],m),m)[:len(x)] for c in(0,1)],1); y=x+w*.13
        X=np.fft.rfft(y,axis=0); f=np.fft.rfftfreq(len(y),1/SR); X*=(f**4/(f**4+34.**4))[:,None]*(1+.22*(f>5000))[:,None]; y=np.fft.irfft(X,len(y),axis=0)
        y=y[L:2*L+2*H] ; r=np.sqrt((y**2).mean()); y*=.17/r; y=np.tanh(y*1.25)/1.25*1.12; pk=abs(y).max(); y/=max(1,pk/.97)
        # y starts at the loop point; keep .3 s before and after so the seam falls inside the file
        z=y[:L+2*H]; os.makedirs('assets/music',exist_ok=True); p=subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','112k',f'assets/music/{name}.mp3'],input=z.astype(np.float32).tobytes()); print(name,round(L/SR,2),'s',os.path.getsize(f'assets/music/{name}.mp3')//1024,'KB',flush=True); return L/SR
P8=[(i,.8,0) for i in range(8)]; GAL=[(t+o,.4,0) for t in(0,2,4,6) for o in(0,1,1.5)]; OCT=[(i,.8,0 if i%2==0 else 12) for i in range(8)]; HB=[(0,2.6,0),(3,.8,0),(4,1.7,7),(6,1.7,0)]
ROCK={36:'x...x.x.x...x...',38:'....X.......X...',42:'x.x.x.x.x.x.x.x.'}; FOUR={36:'X...X...X...X...',39:'....x.......x...',42:'..x...x...x...x.',46:'..............o.'}; HALF={36:'X.....x...x.....',38:'........X.......',42:'x.x.x.x.x.x.x.x.'}; DBL={36:'xxxxxxxxxxxxxxxx',38:'....X.......X...',51:'x...x...x...x...'}; TRIBE={41:'X..x..x.X..x.x..',45:'...x....x...x.x.',43:'......X.......X.',70:'o.o.o.o.o.o.o.o.'}
S={}
def song(f): S[f.__name__]=f; return f
@song
def title(n):
    # one tune, handed from century to century
    s=Song(126); A='d5=1.5 d5=.5 a4 d5 f5 e5 d5 c5 | d5=3 a4 c5=2 a#4=2 | a4=1.5 a4=.5 g4 a4 a#4 a4 g4 f4 | e4=2 f4 g4 a4=4'; B='d5=1.5 d5=.5 a4 d5 f5 e5 d5 f5 | g5=3 f5 e5=2 c5=2 | f5=1.5 e5=.5 d5 c5 d5 a4 a#4 c#5 | d5=5 - a4 c5'; pg=['Dm','Bb','Gm','A','Dm','C','Bb/A','Dm']
    s.lead(75,0,A,.85); s.drums(0,4,{41:'X.....x.X.......',70:'o.o.o.o.o.o.o.o.'},.8); s.lead(15,4,B,.85); s.lead(104,4,B,.5,tr=-12); s.drums(4,4,{41:'X..x..X.x..x..X.',54:'x.x.x.x.x.x.x.x.'},.8,fill=1); s.bass(32,0,pg,HB,.6)
    s.crash(8); s.lead(60,8,A,.9,tr=-12); s.lead(56,8,A,.55); s.comp(48,8,pg[:4],[(0,8)],.5); s.drums(8,4,{36:'X...x...X...x...',38:'x.xxx.xxx.xxx.xx'},.7); s.bass(43,8,pg[:4],HB,.8)
    s.lead(6,12,B,.9); s.comp(6,12,pg[4:],.5,.5,o=60,arp=[0,1,2,1]); s.bass(42,12,pg[4:],[(0,1.8,0),(2,1.8,'3'),(4,1.8,7),(6,1.8,0)],.8); s.drums(12,4,{42:'x...x...x...x...',36:'X.......x.......'},.7,fill=1)
    s.crash(16,24); s.lead(106,16,A,.95); s.lead(77,16,A,.5); s.lead(110,20,B,.9); s.drums(16,8,FOUR,.9,fill=1); s.bass(38,16,pg,OCT,.85); s.comp(30,16,pg,[(0,1.5),(3,.8),(4,1.5),(6,.8),(7,.8)],.45,o=40,vol=78)
    s.lead(30,24,A+' | '+B,.75,vol=92); s.lead(61,24,A+' | '+B,.7); s.lead(80,24,A+' | '+B,.28,tr=12); s.comp(30,24,pg,[(i,.7) for i in range(8)],.4,o=40); s.comp(52,24,pg,[(0,8)],.5); s.bass(38,24,pg,OCT,.9); s.drums(24,8,DBL,.85,fill=1); return s.render(n,32)
@song
def caveman(n):
    s=Song(112,kit=0); SR1='c4=3 g4=3 c5=2 ~ c5=3 e5=.5 d#5=4.5 | c5=3 g4=3 c5=2 ~ d#5=.5 e5=7.5'; R='c3=1 - c3=.5 c3=.5 d#3 c3 f3 d#3 c3 | c3 - c3=.5 c3=.5 d#3 c3 a#2 g2 a#2'; M='c5=1.5 c5=.5 d#5 c5 f5=2 d#5 c5 | a#4 c5 g4=2 - g4 a#4=2 | c5=1.5 c5=.5 d#5 f5 g5=2 f5 d#5 | f5 d#5 c5=4 -=2'; pg=['Cm','Cm','Cm','Bb']
    s.drums(0,4,TRIBE); s.lead(57,0,SR1,.85,tr=-12); s.lead(60,0,SR1,.7,tr=-12); s.note(47,28,3,36,1); s.note(47,30,2,43,1)
    for b in(4,8,16,20): s._lead(33,b,R+' | '+R,.95,vol=120); s.lead(108,b,R+' | '+R,.8,tr=24)
    s.crash(4,8,16,20); s.drums(4,8,{**TRIBE,36:'X...x.x.X...x...'},fill=1); s.lead(79,4,M,.9); s.lead(75,4,M,.75); s.lead(75,8,M,.8); s.lead(57,8,M,.75,tr=-12); s.lead(52,8,M,.7)
    s.crash(12); s.lead(61,12,SR1,.95); s.lead(57,12,SR1,.9,tr=-12); s._lead(30,12,'c2=8+g2=8 | c2=8+g2=8 | c2=8+g2=8 | c2=8+g2=8'.replace('=8+','+'),.6); s.comp(48,12,['C/Cm','Cm','C','C'],.5,.55,o=60,arp=[0,1,2,1]); s.drums(12,4,{36:'X...X...X...X...',41:'x.xxx.xxx.xxx.xx',38:'....X.......X...'},.95,fill=1)
    s.lead(52,16,M,.85); s.lead(29,16,M,.65); s.lead(61,20,M,.85); s.lead(75,20,M,.8,tr=12); s.comp(30,16,pg*2,[(0,1.5),(2,.5),(4,1.5),(6,.5),(7,.5)],.5,o=36); s.drums(16,8,{**TRIBE,**ROCK,46:'..o...o...o...o.'},.95,fill=1); return s.render(n,24)
@song
def shepherd(n): # Hava Nagila
    s=Song(138); A='e4=2 e4=3 g#4 f4 e4 | g#4=2 g#4=3 b4 a4 g#4 | a4=2 a4=3 c5 b4 a4 | g#4=1.5 f4=.5 f4=1 e4=5'; B='g#4=2 g#4 f4=2 e4 e4=2 | f4=2 f4 e4=2 d4 d4=2 | d4=2 f4 e4 d4=2 g#4 f4 | e4=6 -=2'; C='a4=4 a4=4 | a4=1.5 a4=.5 c5 b4 a4 c5 b4 a4 | a4=1.5 a4=.5 c5 b4 a4 c5 b4 a4 | b4=1.5 b4=.5 d5 c5 b4 d5 c5 b4 | b4=1.5 b4=.5 d5 c5 b4 d5 c5 b4 | b4=2 e5=2 e5=2 e5=2 | e5 d5 c5 b4 e5 d5 c5 b4 | a4=6 -=2'; pa=['E','E','Am','E'];pb=['E','Dm','Dm','E'];pc=['Am','Am','Am','E','E','E','E','Am']; UM=[(1,.5),(3,.5),(5,.5),(7,.5)]; D={36:'X...x...X...x...',37:'..x...x...x...x.',54:'x.x.x.x.x.x.x.x.'}; W=[(0,1.6,0),(2,.8,7),(4,1.6,0),(6,.8,7)]
    s.lead(71,0,A,.9); s.lead(15,4,A,.8); s.lead(71,4,A,.8); s.bass(32,0,pa*2+pb*2,W,.85); s.comp(24,0,pa*2+pb*2,UM,.6); s.drums(0,4,{54:'x...x...x...x...'},.7); s.drums(4,8,D,.85,fill=1)
    s.lead(40,8,B,.85); s.lead(71,12,B,.85); s.lead(40,12,B,.75,tr=12); s.crash(8,16,24)
    s.lead(71,16,C,.9); s.lead(56,16,C,.7); s.lead(21,16,C,.6); s.bass(33,16,pc,OCT,.9); s.comp(29,16,pc,UM,.45,o=52); s.comp(21,16,pc,UM,.5); s.drums(16,8,{**FOUR,54:'x.x.x.x.x.x.x.x.'},.95,fill=1)
    for i,(m,p) in enumerate([(A,pa),(B,pb)]): a=24+i*4; s.lead(30,a,m,.75); s.lead(71,a,m,.85,tr=12); s.lead(40,a,m,.7,tr=12); s.lead(56,a,m,.65); s.bass(33,a,p,OCT,.95); s.comp(30,a,p,[(1,.6),(3,.6),(5,.6),(7,.6)],.5,o=40)
    s.drums(24,8,{**FOUR,38:'....X.......X..x',54:'x.x.x.x.x.x.x.x.'},1,fill=1); return s.render(n,32)
@song
def immortal(n):
    s=Song(108); A='e4=2 f4 g#4 a4=2 g#4 f4 | g#4=2 f4 e4 f4 d4 e4=2 | e4=2 g#4 b4 c5=2 b4 a4 | b4 a4 g#4 f4 e4=4'; B='b4=3 c5 b4=2 g#4=2 | a4 b4 a4 g#4 f4=2 e4=2 | f4=1.5 g#4=.5 a4 b4 c5 b4 a4 g#4 | a4 g#4 f4 d4 e4=4'; C='e5=2 e5=.5 f5=.5 e5 d5=2 c5=2 | d5=2 d5=.5 e5=.5 d5 c5=2 b4=2 | c5=2 c5=.5 d5=.5 c5 b4=2 a4=2 | b4=1 c5 b4 a4 g#4=2 f4=2'; p=['E','E/Dm','Am/F','E'];q=['E','Am/E','Dm/F','Dm/E'];r=['Am','G/C','F/E','E']; M={41:'X..xX...X..xX.x.',38:'x...x.xxx...x.xx',49:'................'}
    R=[(0,.9,0),(1.5,.4,0),(2,.9,0),(3,.9,1),(4,.9,0),(5.5,.4,0),(6,.9,0),(7,.9,'3')]
    s.lead(111,0,A,.75); s.lead(60,0,A,.8,tr=-12); s.drums(0,8,M); s.bass(43,0,p+p,R,.9); s.lead(61,4,A,.85); s.lead(57,4,A,.85,tr=-12); s.lead(15,4,A,.7,tr=12)
    s.crash(8,16); s.lead(15,8,B,.85); s.lead(104,8,B,.7); s.lead(111,12,B,.8); s.lead(48,12,B,.7); s.bass(32,8,q+q,R,.9); s.drums(8,8,{**M,36:'X...X...X...X...',54:'..x...x...x...x.'},fill=1)
    s.lead(61,16,C,.9); s.lead(52,16,C,.9); s.comp(30,16,r,[(i,.6) for i in range(8)],.45,o=40); s.bass(33,16,r,GAL,.9); s.drums(16,4,ROCK,.95,fill=1); s.crash(20)
    s.lead(30,20,A,.8); s.lead(61,20,A,.9); s.lead(111,20,A,.75,tr=12); s.lead(52,20,A,.8); s.comp(30,20,p,[(0,1.5),(2,.8),(3,.8),(4,1.5),(6,.8),(7,.8)],.5,o=40); s.bass(33,20,p,R,.95); s.drums(20,4,{**ROCK,**{41:'X..xX...X..xX.x.'}},1,fill=1); return s.render(n,24)
@song
def viking(n): # In the Hall of the Mountain King
    s=Song(144); A='b3 c#4 d4 e4 f#4 d4 f#4=2 | f4 c#4 f4=2 e4 c4 e4=2 | b3 c#4 d4 e4 f#4 d4 f#4 b4 | a4 f#4 d4 f#4 a4=4'; B='f#4 g#4 a#4 b4 c#5 a#4 c#5=2 | d5 a#4 d5=2 c#5 a#4 c#5=2 | f#4 g#4 a#4 b4 c#5 a#4 c#5=2 | d5 a#4 d5=2 c#5=4'; p=['Bm','C#dim/C','Bm','D'];q=['F#','F#','F#','F#']; T={41:'X...x...X...x...',45:'..x...x...x...x.'}
    s.lead(45,0,A,.95,tr=-12); s.lead(70,0,A,.8,tr=-12); s.bass(43,0,p,[(0,.8,0),(2,.8,7),(4,.8,0),(6,.8,7)],.8); s.drums(0,4,{41:'X.......x.......'},.9); s.lead(45,4,A,.9); s.lead(110,4,A,.7); s.lead(60,4,A,.75,tr=-12); s.bass(43,4,p,[(0,.8,0),(2,.8,7),(4,.8,0),(6,.8,7)],.9); s.drums(4,4,T,.95,fill=1)
    s.lead(60,8,B,.9,tr=-12); s.lead(110,8,B,.75); s.lead(61,12,B,.85); s.lead(110,12,B,.75,tr=12); s.bass(33,8,q+q,P8,.85); s.comp(48,8,q+q,[(1,.5),(3,.5),(5,.5),(7,.5)],.6); s.drums(8,8,{**T,36:'X...X...X...X...',38:'....x.......x...'},.95,fill=1); s.crash(8,16,24)
    for a in(16,20): s.lead(30,a,A,.85); s.lead(52,a,A,.95); s.lead(57,a,A,.85,tr=-12); s.lead(110,a,A,.75,tr=12); s.comp(30,a,p,[(i,.6) for i in range(8)],.5,o=38); s.bass(33,a,p,P8,.95)
    s.drums(16,8,{**ROCK,41:'X...x...X...x...'},1,fill=1); s.lead(30,24,B,.85); s.lead(52,24,B,.95); s.lead(61,24,B,.9); s.lead(30,28,B,.85); s.lead(61,28,B,.95,tr=12); s.lead(52,28,B,.95); s.comp(30,24,q+q,[(t,.4) for t,_,_ in GAL],.5,o=38); s.bass(33,24,q+q,GAL,.95); s.drums(24,8,DBL,.95,fill=1); return s.render(n,32)
@song
def thief(n):
    s=Song(128); A='d5 - d5 d#5 f#5=2 d#5 d5 | c5 d5 d#5 c5 d5=4 | d5 - d5 d#5 f#5 g5 f#5 d#5 | d#5 d5 c5 a#4 a4=4'; B='a4 a#4 c5 d5 d#5=2 d5 c5 | d5 c5 a#4 a4 a#4=2 g4=2 | f#4 g4 a4 a#4 c5 d5 d#5 f#5 | d5=2 a4 d5 d5=2 -=2'; C='g5=3 f#5 d#5=2 f#5=2 | d5=6 d#5=.5 d5=.5 c5 | a#4=3 c5 d5=2 d#5=2 | d5 c5 a#4 c5 d5=4'; p=['D','Cm','D','Gm/D'];q=['Cm','Gm','D','D'];r=['Gm','D','Eb/Cm','D']; MQ={36:'X.......X.......',43:'X.......X.......',62:'..x...x.....x...',63:'...o.x....ox..xo',54:'x.x.x.x.x.x.x.x.'}; L=[(0,.9,0),(1.5,.4,12),(3,.8,0),(4,.9,0),(6,.6,7),(7,.6,12)]
    s.lead(15,0,A,.9); s.drums(0,16,MQ,.9); s.bass(32,0,p+q,L,.9); s.lead(15,4,B,.9); s.lead(68,4,B,.6); s.lead(15,8,A,.85); s.lead(40,8,A,.75); s.lead(68,12,B,.8); s.lead(15,12,B,.85,tr=12); s.bass(38,8,p+q,L,.8); s.comp(24,8,p+q,[(1,.4),(3,.4),(5,.4),(7,.4)],.5)
    s.crash(16,24); s.lead(68,16,C,.85); s.lead(48,16,C,.75); s.lead(73,20,C,.85); s.lead(48,20,C,.7,tr=12); s.comp(15,16,r+r,.5,.45,o=62,arp=[0,1,2,3,2,1]); s.bass(38,16,r+r,OCT,.85); s.drums(16,8,{**FOUR,**{62:'..x...x.....x...'}},.95,fill=1)
    s.lead(15,24,A+' | '+B,.95); s.lead(104,24,A+' | '+B,.7); s.lead(40,24,A+' | '+B,.75,tr=12); s.lead(81,24,A+' | '+B,.3,tr=-12); s.bass(38,24,p+q,L,.95); s.comp(28,24,p+q,[(1,.4),(3,.4),(5,.4),(7,.4)],.55); s.drums(24,8,{**FOUR,**{62:'..x...x.....x...',63:'...o.x....ox..xo',54:'x.x.x.x.x.x.x.x.'}},1,fill=1); return s.render(n,32)
@song
def mongol(n):
    s=Song(152); A='a4=2 a4 c5 d5=2 e5=2 | g5=2 e5 d5 e5=4 | e5=2 g5 a5 g5=2 e5=2 | d5 e5 d5 c5 a4=4'; B='a5=3 g5 e5=2 g5=2 | d5=3 e5 g5=4 | e5 d5 c5 a4 c5 d5 e5=2 | a4=6 g4=2'; C='c5=2 c5 d5 e5=2 d5 c5 | d5=2 d5 e5 g5=4 | a5=2 g5 e5 d5=2 c5 d5 | e5=6 g4=2'; p=['Am','C','Am','G/Am'];q=['F','G','Am','Am'];r=['F','G','Am/F','Em']; D={36:'X.xxX.xxX.xxX.xx',43:'X...X...X...X...',76:'x.xxx.xxx.xxx.xx'}
    s.lead(110,0,A,.9); s.lead(41,0,A,.6,tr=-12); s.drums(0,16,D,.85,fill=1); s.bass(43,0,p+p+q+q,GAL,.7); s.comp(53,0,['A5']*16,[(0,8)],.6,o=45,leg=1); s.lead(110,4,A,.9); s.lead(75,4,A,.75); s.lead(110,8,B,.9); s.lead(110,12,B,.85); s.lead(60,12,B,.8,tr=-12); s.lead(48,12,B,.6)
    s.crash(16,20,24); s.lead(60,16,C,.9,tr=-12); s.lead(52,16,C,.85); s.lead(110,20,C,.9); s.lead(61,20,C,.8); s.comp(48,16,r+r,[(t,.35) for t,_,_ in GAL],.5); s.bass(33,16,r+r,GAL,.9); s.drums(16,8,{**D,38:'....X.......X...'},.95,fill=1)
    s.lead(110,24,A+' | '+B,.95,tr=0); s.lead(30,24,A+' | '+B,.72); s.lead(75,24,A+' | '+B,.7,tr=12); s.lead(52,24,A+' | '+B,.7); s.comp(30,24,p+q,[(t,.4) for t,_,_ in GAL],.48,o=40); s.bass(33,24,p+q,GAL,.95); s.drums(24,8,{**D,38:'....X.......X...',49:'X...............'},1,fill=1); return s.render(n,32)
@song
def crossbow(n): # La Folia
    s=Song(164,bar=6); A='d5=2 d5=3 e5 | c#5=4 a4=2 | d5=2 d5=3 e5 | c5=4 c5=2 | f5=2 f5=3 g5 | e5=4 c5=2 | d5=2 e5 d5 c#5 b4 | c#5=6'; A2='d5=2 d5=3 e5 | c#5=4 a4=2 | d5=2 d5=3 e5 | c5=4 c5=2 | f5=2 f5=3 g5 | e5=4 c5=2 | d5=2 c#5=3 d5 | d5=6'; V='d5 f5 a5 f5 d5 f5 | c#5 e5 a5 e5 c#5 e5 | d5 f5 a5 f5 d5 a4 | c5 e5 g5 e5 c5 g4 | f5 a5 c6 a5 f5 c5 | e5 g5 c6 g5 e5 c5 | d5 e5 f5 e5 d5 a4 | c#5=2 e5=2 a5=2'; V2='d5 f5 a5 f5 d5 f5 | c#5 e5 a5 e5 c#5 e5 | d5 f5 a5 f5 d5 a4 | c5 e5 g5 e5 c5 g4 | f5 a5 c6 a5 f5 c5 | e5 g5 c6 g5 e5 c5 | a#4 d5 f5 a4 c#5 e5 | d5=6'
    p=['Dm','A','Dm','C','F','C','Dm','A'];q=p[:6]+['Gm/A','Dm']; pg=p+q; W=[(0,1.8,0),(2,.9,7),(3,.9,12),(4,.9,7),(5,.9,0)]; D={36:'X.....x.x...',37:'....x.......',38:'............',54:'x.x.x.x.x.x.'}; DR={36:'X...x.x.x...',38:'....X.....X.',42:'x.x.x.x.x.x.'}
    s.lead(74,0,A,.85); s.lead(24,0,A,.7,tr=-12); s.lead(74,8,A2,.85); s.lead(40,8,A2,.75); s.comp(24,0,pg,1,.6,o=55,arp=[0,1,2,1]); s.bass(32,0,pg,W,.8); s.drums(0,8,{54:'x...x...x...'},.7); s.drums(8,8,D,.9,fill=1)
    s.crash(16,32); s.lead(6,16,V,.9); s.lead(40,16,A,.75); s.lead(6,24,V2,.9); s.lead(40,24,A2,.8); s.lead(60,24,A2,.7,tr=-12); s.bass(33,16,pg,[(i,.8,0 if i%2==0 else 7) for i in range(6)],.9); s.drums(16,16,DR,.95,fill=1); s.comp(48,16,pg,[(0,2),(2,3),(5,1)],.55)
    s.lead(56,32,A,.8); s.lead(30,32,A,.72); s.lead(6,32,V,.8); s.lead(48,32,A,.75,tr=12); s.lead(56,40,A2,.8); s.lead(30,40,A2,.72); s.lead(6,40,V2,.8); s.lead(48,40,A2,.75,tr=12); s.bass(33,32,pg,[(i,.8,0) for i in range(6)],.95); s.comp(30,32,pg,[(0,1.6),(2,.8),(3,.8),(4,1.6)],.45,o=40); s.drums(32,16,{**DR,49:'X...........'},1,fill=1); return s.render(n,48)
@song
def knight(n): # Dies irae
    s=Song(148); A='f4=2 e4=2 f4=2 d4=2 | e4=2 c4=2 d4=4 | f4=2 f4 g4 f4 e4 d4 c4 | e4=2 f4 e4 d4=4'; A8='f4=2 e4=2 f4=2 d4=2 | e4=2 c4=2 d4=4 | f4=2 e4=2 f4=2 d4=2 | e4=2 c#4=2 d4=4'; B='a4=2 a4 c5 a4=2 g4=2 | f4=2 g4 a4 g4=4 | a4=2 a#4 a4 g4=2 f4=2 | e4=2 d4 e4 c#4=4'; p=['Dm','C/Dm','F/Gm','A/Dm'];p8=['Dm/Bb','C/Dm','Bb/Gm','A/Dm'];q=['F','Dm/C','Dm/Gm','A']; R=[(0,.7,0),(1,.4,0),(1.5,.4,0),(2,.7,0),(3,.7,0),(4,.7,0),(5,.4,0),(5.5,.4,0),(6,.7,0),(7,.7,0)]
    s.lead(19,0,A,.85); s.lead(52,0,A,.85); s.comp(19,0,p,[(0,4),(4,4)],.6,o=48,leg=1); s.drums(0,4,{36:'X.......X.......'},.9); s._lead(14,0,'d4=8 | d4=8 | d4=8 | d4=8',.8); s.lead(19,4,A8,.85,tr=12); s.lead(52,4,A8,.9); s.bass(33,4,p8,R,.9); s.comp(30,4,p8,[(t,.35) for t,_,_ in R],.5,o=38); s.drums(4,4,{**HALF},.95,fill=1); s.crash(4,8,16,24)
    s.lead(30,8,A8+' | '+A,.8); s.lead(19,8,A8+' | '+A,.75,tr=12); s.bass(33,8,p8+p,P8,.95); s.comp(30,8,p8+p,[(i,.6) for i in range(8)],.5,o=38); s.drums(8,8,DBL,.95,fill=1)
    s.lead(52,16,B,.95); s.lead(61,16,B,.85); s.comp(19,16,q,.5,.5,o=60,arp=[0,1,2,1]); s.lead(52,20,B,.95,tr=0); s.lead(56,20,B,.75,tr=0); s.lead(30,20,B,.75,tr=12); s.bass(33,16,q+q,P8,.95); s.comp(30,16,q+q,[(0,3.5),(4,3.5)],.5,o=38); s.drums(16,8,ROCK,.95,fill=1)
    s.lead(30,24,A8+' | '+A,.82,tr=12); s.lead(52,24,A8+' | '+A,.95); s.lead(19,24,A8+' | '+A,.8); s.lead(61,24,A8+' | '+A,.8); s._lead(14,24,'d5=8 | d5=8 | d5=8 | d5=8 | d5=8 | d5=8 | d5=8 | d5=8',.6); s.bass(33,24,p8+p,P8,.95); s.comp(30,24,p8+p,[(t,.35) for t,_,_ in R],.5,o=38); s.drums(24,8,DBL,1,fill=1); return s.render(n,32)
@song
def urumi(n):
    s=Song(132); A='c5 d5 e5 g5 b5=2 g5=2 | e5 g5 e5 d5 c5=2 b4=2 | c5 d5 e5 g5 b5 c6 b5 g5 | e5=1.5 d5=.5 e5 g5 d5=4'; B='g5=2 g5 b5 c6=2 b5 g5 | e5 g5 b5 g5 e5=2 d5=2 | e5=2 e5 g5 e5 d5 c5 b4 | d5 c5 b4 g4 c5=4'; p=['C','C/G','C','G'];q=['C','Em','Am/C','G/C']; D={36:'X.....x.X...x...',66:'x..x..x.x..x..x.',65:'...o.o.....o.oo.',75:'x...x...x...x...'}; DB=[(0,4,0),(4,4,7)]
    s.lead(104,0,A,.95); s.comp(104,0,['C5']*4,1,.35,o=48,arp=[1,2,2,0]); s.drums(0,4,D,.9); s.lead(104,4,A,.9); s.lead(111,4,A,.65); s.bass(32,0,['C']*8,DB,.7); s.drums(4,4,{**D,36:'X...X...X...X...'},.95,fill=1); s.crash(8,16,24)
    s.lead(111,8,B,.8); s.lead(73,8,B,.75,tr=12); s.lead(104,12,B,.9); s.lead(48,12,B,.75); s.bass(38,8,q+q,OCT,.85); s.comp(15,8,q+q,.5,.45,o=60,arp=[0,1,2,1]); s.drums(8,8,{**FOUR,**D},.95,fill=1)
    M='c5=.5 d5=.5 e5=.5 g5=.5 b5 g5 e5=.5 g5=.5 e5=.5 d5=.5 c5 b4 | c5=.5 d5=.5 e5=.5 g5=.5 c6 b5 g5=.5 b5=.5 g5=.5 e5=.5 d5=2 | e5=.5 g5=.5 b5=.5 c6=.5 d6 c6 b5=.5 c6=.5 b5=.5 g5=.5 e5 d5 | c5=.5 b4=.5 d5=.5 c5=.5 e5=.5 d5=.5 g5=.5 e5=.5 c5=4'
    s.lead(104,16,M,.95); s.lead(104,20,M,.95); s.lead(73,20,M,.75,tr=0); s.bass(38,16,p+q,P8,.8); s.drums(16,8,{36:'X...X...X...X...',66:'xxoxxoxxxoxxoxxo',65:'..o..o..o..o..o.',54:'x.x.x.x.x.x.x.x.'},.95,fill=1); s.comp(48,16,p+q,[(0,8)],.45)
    s.lead(104,24,A+' | '+B,.95); s.lead(111,24,A+' | '+B,.75); s.lead(61,24,A+' | '+B,.75,tr=-12); s.lead(48,24,A+' | '+B,.65,tr=12); s.bass(38,24,p+q,OCT,.95); s.comp(28,24,p+q,[(1,.4),(3,.4),(5,.4),(7,.4)],.5); s.drums(24,8,{**FOUR,**D,38:'....X.......X...'},1,fill=1); return s.render(n,32)
@song
def samurai(n): # Sakura Sakura
    s=Song(158); A='a4=2 a4=2 b4=4 | a4=2 a4=2 b4=4 | a4=2 b4=2 c5=2 b4=2 | a4=2 b4 a4 f4=4 | e4=2 c4=2 e4=2 f4=2 | e4=2 e4 c4 b3=4 | a4=2 b4=2 c5=2 b4=2 | a4=2 b4 a4 f4=4 | e4=2 c4=2 e4=2 f4=2 | e4=2 e4 c4 b3=4 | a4=2 a4=2 b4=4 | a4=2 a4=2 b4=4 | e4=2 f4=2 b4 a4 f4=2 | e4=8'; p=['Am','Em','Am/Em','F','C/F','Em','Am/Em','F','C/F','Em','Am','Em','F','Em']
    RF='e4 e5 b4 e4 f4 e4 c4 b3 | e4 e5 b4 e4 f4 a4 b4 c5'; T={41:'X..x..x.X..x....',43:'....x.....x.x.x.'}
    s.lead(107,0,RF,.9); s.lead(107,0,RF,.6,tr=-12); s.drums(0,2,T,.95); s.lead(107,2,A,.9); s.lead(77,2,A,.75); s.bass(32,2,p,HB,.8); s.comp(107,2,p,1,.4,o=57,arp=[0,1,2,1]); s.drums(2,14,{**T,42:'x...x...x...x...'},.9,fill=1)
    s.crash(16,18,26); s.lead(106,16,RF,1); s.lead(30,16,RF,.75,tr=-12); s.bass(33,16,['E','E'],P8,.95); s.drums(16,2,{**ROCK,**T},1,fill=1); s.lead(30,18,A,.82); s.lead(77,18,A,.7,tr=12); s.lead(106,18,A,.9); s.lead(48,18,A,.7,tr=12); s.bass(33,18,p,P8,.95); s.comp(30,18,p,[(0,1.6),(2,.6),(3,.6),(4,1.6),(6,.6),(7,.6)],.48,o=40); s.drums(18,14,{**ROCK,41:'X..x..x.X..x....'},1,fill=1); return s.render(n,32)
@song
def ninja(n):
    s=Song(172,kit=25); A='a4 a4 - a4 c5 b4 a4 e4 | f4 f4 - f4 a4 f4 e4=2 | a4 a4 - a4 c5 b4 c5 e5 | f5 e5 c5 b4 a4=2 -=2'; B='e5=3 f5 e5=2 c5=2 | b4=3 c5 a4=4 | c5=3 e5 f5=2 a5=2 | e5=6 -=2'; p=['Am','F','Am','F/Am'];q=['Am','F','Dm/F','E']; BR={36:'X.....X..X......',38:'....X..o.o..X...',42:'x.x.x.x.x.x.x.xx'}; L=[(0,.8,0),(1.5,.4,0),(3,.8,0),(4.5,.4,12),(6,.8,0),(7,.5,-2)]
    s.lead(106,0,A,.95); s.drums(0,4,{42:'x.x.x.x.x.x.x.x.',37:'....x.......x...'},.8); s.bass(38,0,p,L,.8); s.lead(106,4,A,.95); s.lead(107,4,A,.7,tr=12); s.bass(38,4,p,L,.95); s.drums(4,12,BR,.95,fill=1); s.crash(4,8,16,24)
    s.lead(77,8,B,.9); s.lead(106,8,A,.55,tr=0); s.lead(77,12,B,.9); s.lead(48,12,B,.75); s.bass(38,8,q+q,L,.95); s.comp(107,8,q+q,.5,.4,o=69,arp=[0,1,2,1])
    s.lead(106,16,A,1); s.lead(30,16,A,.7,tr=-12); s.lead(106,20,A,1); s.lead(30,20,A,.72); s.bass(38,16,p+p,P8,.95); s.drums(16,8,{36:'X...X...X...X...',38:'....X.......X..x',42:'xxxxxxxxxxxxxxxx',41:'x..x..x.........'},1,fill=1)
    s.lead(77,24,B+' | '+B,.95); s.lead(81,24,B+' | '+B,.4); s.lead(106,24,A+' | '+A,.8); s.lead(48,24,B+' | '+B,.7,tr=12); s.bass(38,24,q+q,OCT,.95); s.comp(30,24,q+q,[(0,1.5),(3,.6),(4,1.5),(6,.6),(7,.6)],.48,o=40); s.drums(24,8,BR,1,fill=1); return s.render(n,32)
@song
def doctor(n): # Toccata and Fugue in D minor
    s=Song(138,unit=.25,bar=16); I='a5 g5 a5=10 -=4 | g5=1 f5 e5 d5 c#5=2 d5=6 -=4 | a4 g4 a4=8 -=2 e4=2 f4=2 | c#4=4 d4=8 -=4'; F='- a4 g4 a4 f4 a4 e4 a4 d4 a4 c#4 a4 d4 a4 e4 a4 | f4 a4 g4 a4 a3 a4 b3 a4 c#4 a4 d4 a4 e4 a4 f4 a4 | e4 a4 d4 a4 c#4 a4 b3 a4 c#4 a4 a3 a4 d4 a4 e4 a4 | f4 a4 e4 a4 f4 a4 g4 a4 f4=2 e4=2 d4=4'; G='- d5 c5 d5 a#4 d5 a4 d5 g4 d5 f#4 d5 g4 d5 a4 d5 | a#4 d5 c5 d5 d4 d5 e4 d5 f#4 d5 g4 d5 a4 d5 a#4 d5 | a4 d5 g4 d5 f#4 d5 e4 d5 f#4 d5 d4 d5 g4 d5 a4 d5 | a#4 d5 a4 d5 a#4 d5 c5 d5 a#4=2 a4=2 g4=4'; T='d5=4 e5=2 f5=2 e5=4 c#5=4 | d5=4 a4=4 f5=6 e5=2 | e5=4 d5=2 c#5=2 d5=4 e5=4 | f5=4 g5=2 e5=2 d5=8'; pf=['Dm/A','Dm/A','A/A','Dm/A'];pg=['Gm/D','Gm/D','D/D','Gm/D']; E=[(i*2,1.6,0 if i%2==0 else 12) for i in range(8)]; D4={36:'X...X...X...X...',38:'....X.......X...',42:'..x...x...x...x.'}
    for i in(19,): s.lead(i,0,I,.95); s.lead(i,0,I,.8,tr=-12)
    s._lead(14,0,'d4=16 | -=16 | d4=16 | -=16',.7); s.drums(2,2,{36:'X...X...X...X...'},.9,step=1,fill=1); s.crash(4,12,20)
    s.lead(6,4,F,.95); s.bass(38,4,pf,E,.8); s.lead(6,8,G,.9); s.lead(19,8,G,.6); s.bass(38,8,pg,E,.85); s.drums(4,8,D4,.95,step=1,fill=1)
    s.lead(19,12,T,.95); s.lead(52,12,T,.8); s.lead(6,12,F,.8); s.lead(19,16,T,.9,tr=12); s.lead(40,16,T,.8); s.lead(6,16,F,.8); s.bass(38,12,pf+pf,E,.95); s.drums(12,8,{**D4,39:'....x.......x...'},.95,step=1,fill=1)
    s.lead(30,20,F,.72); s.lead(6,20,F,.9); s.lead(19,20,T,.85,tr=12); s.lead(30,24,F,.75); s.lead(19,24,T,.95,tr=12); s.lead(6,24,F,.9,tr=12); s.lead(52,24,T,.9); s.bass(38,20,pf+pf,E,.95); s.comp(30,20,pf+pf,[(0,3),(4,1.4),(6,1.4)],.48,o=38); s.drums(20,8,{36:'X.xxX.xxX.xxX.xx',38:'....X.......X...',51:'x...x...x...x...'},1,step=1,fill=1); return s.render(n,28)
@song
def pirate(n): # Drunken Sailor
    s=Song(134); V='a4 a4=.5 a4=.5 a4 a4=.5 a4=.5 a4 d4 f4 a4 | g4 g4=.5 g4=.5 g4 g4=.5 g4=.5 g4 c4 e4 g4 | a4 a4=.5 a4=.5 a4 a4=.5 a4=.5 a4 b4 c5 d5 | c5 a4 g4 e4 d4=2 d4=2'; C='a4=2 a4=1.5 a4=.5 a4 d4 f4 a4 | g4=2 g4=1.5 g4=.5 g4 c4 e4 g4 | a4=2 a4=1.5 a4=.5 a4 b4 c5 d5 | c5 a4 g4 e4 d4=2 d4=2'; J='d5 e5 f5 d5 a4 d5 f5 a5 | g5 e5 c5 e5 g5 e5 c5 g4 | a4 d5 f5 e5 d5 c5 b4 c5 | a4 g4 f4 e4 d4=2 a4 c5'; p=['Dm','C','Dm','Am/Dm']; UM=[(1,.5),(3,.5),(5,.5),(7,.5)]; W=[(0,1.4,0),(2,1,7),(4,1.4,0),(6,1,7)]; ST={36:'X...X...X...X...',39:'....x.......x...',54:'..x...x...x...x.'}
    s.lead(21,0,V,.9); s.bass(32,0,p*2,W,.85); s.comp(21,0,p*2,UM,.45); s.drums(0,4,{36:'X...X...X...X...'},.9); s.lead(110,4,V,.9); s.lead(21,4,V,.75); s.drums(4,4,ST,.95,fill=1); s.crash(8,16,24)
    s.lead(110,8,C,.95); s.lead(21,8,C,.85); s.lead(52,8,C,.9,tr=-12); s.lead(78,12,C,.7,tr=12); s.lead(110,12,C,.9); s.lead(57,12,C,.8,tr=-12); s.lead(52,12,C,.9,tr=-12); s.bass(33,8,p*2,W,.95); s.comp(25,8,p*2,[(1,.6),(3,.6),(5,.6),(6.5,.4),(7,.6)],.55); s.drums(8,8,{**ST,38:'....X.......X...'},1,fill=1)
    s.lead(110,16,J,.95); s.lead(110,20,J,.95); s.lead(78,20,J,.7); s.lead(21,20,C,.65,tr=-12); s.bass(33,16,p*2,P8,.9); s.comp(25,16,p*2,[(i,.5) for i in range(8)],.5); s.drums(16,8,{36:'X...X...X...X...',38:'..x...x...x...xx',42:'x.x.x.x.x.x.x.x.'},.95,fill=1)
    s.lead(30,24,V,.75); s.lead(110,24,V,.9,tr=12); s.lead(21,24,V,.8); s.lead(30,28,C,.78); s.lead(110,28,C,.9,tr=12); s.lead(52,28,C,.95); s.lead(57,28,C,.85,tr=-12); s.bass(33,24,p*2,OCT,.95); s.comp(30,24,p*2,[(1,.6),(3,.6),(5,.6),(7,.6)],.5,o=38); s.drums(24,8,{**ST,38:'....X.......X..x',42:'x.x.x.x.x.x.x.x.'},1,fill=1); return s.render(n,32)
@song
def lakota(n):
    s=Song(112); A='a4=3 c5 d5=4 | e5=3 d5 c5=2 a4=2 | g4=2 a4=2 c5=3 d5 | a4=8'; B='e5=3 g5 a5=4 | g5=2 e5 d5 e5=4 | d5=2 e5 d5 c5=2 a4=2 | g4=2 c5 b4 a4=4'; p=['Am','C','F/G','Am'];q=['C','Em','F/G','Am']; H={41:'X...x...X...x...'}; H2={41:'X..xx...X..xx...',70:'o.o.o.o.o.o.o.o.',36:'X...x...X...x...'}
    s.lead(75,0,A,.95); s.drums(0,4,H,.9); s.comp(48,0,p,[(0,8)],.35,leg=1); s.lead(73,4,A,.85); s.lead(75,4,A,.8); s.bass(43,0,p+p,HB,.6); s.drums(4,4,{**H,70:'o.o.o.o.o.o.o.o.'},.95,fill=0); s.crash(8,16)
    s.lead(75,8,B,.95); s.lead(48,8,B,.7); s.lead(75,12,B,.9); s.lead(60,12,B,.8,tr=-12); s.lead(48,12,B,.75); s.comp(25,8,q+q,.5,.45,o=57,arp=[0,1,2,1]); s.bass(33,8,q+q,HB,.85); s.drums(8,8,{**H2,38:'........x.......'},.95,fill=1)
    s.lead(73,16,A+' | '+B,.95); s.lead(60,16,A+' | '+B,.8,tr=-12); s.lead(48,16,A+' | '+B,.8); s.lead(52,16,A+' | '+B,.75); s.comp(25,16,p+q,.5,.5,o=57,arp=[0,1,2,1]); s.bass(33,16,p+q,P8,.85); s.drums(16,8,{**H2,38:'....x.......x...',43:'x.x.x.xxx.x.x.xx'},1,fill=1); return s.render(n,24)
@song
def cowboy(n): # William Tell, finale
    s=Song(150,unit=.25,bar=8); A='b4=2 b4 b4 b4=2 b4 b4 | e5=2 f#5=2 g#5=2 b4 b4 | b4=2 b4 b4 b4=2 e5 g#5 | f#5=2 d#5=2 b4=2 b4 b4 | b4=2 b4 b4 b4=2 b4 b4 | e5=2 f#5=2 g#5=2 e5 g#5 | b5=4 a5 g#5 f#5 e5 | g#5=2 e5=2 e5=2 b4 b4'; B='c#5=2 c#5 c#5 c#5=2 c#5 c#5 | c#5=2 e5=2 g#4=2 c#5 c#5 | c#5=2 c#5 c#5 c#5=2 d#5 e5 | d#5=2 b#4=2 g#4=2 c#5 c#5 | c#5=2 c#5 c#5 c#5=2 c#5 c#5 | c#5=2 e5=2 g#5=2 f#5 e5 | d#5=2 e5=2 f#5=2 d#5=2 | b4=2 b4 b4 b4=2 b4 b4'; B=B.replace('b#4','c5'); p=['E','E','E','B','E','E','A/B','E'];q=['C#m','C#m','C#m','G#','C#m','C#m','B','B']; UM=[(2,1.2),(6,1.2)]; W=[(0,1.6,0),(4,1.6,7)]; TR={36:'X...X...',38:'..xx..xx',42:'x.x.x.x.'}
    s.lead(105,0,A,.95); s.bass(32,0,p,W,.85); s.comp(25,0,p,UM,.6); s.drums(0,8,{37:'x.xxx.xx',36:'X...X...'},.8,step=1); s.lead(110,8,A,.95); s.lead(105,8,A,.8); s.lead(22,8,A,.6); s.bass(32,8,p,W,.9); s.comp(25,8,p,UM,.6); s.drums(8,8,TR,.9,step=1,fill=1); s.crash(16,32)
    s.lead(110,16,B,.9); s.lead(105,24,B,.9); s.lead(56,24,B,.75); s.bass(33,16,q+q,W,.95); s.comp(25,16,q+q,UM,.6); s.comp(105,16,q+q,1,.4,o=60,arp=[0,2,1,2]); s.drums(16,16,TR,.95,step=1,fill=1)
    for a in(32,40): s.lead(56,a,A,.9); s.lead(110,a,A,.85,tr=0 if a==32 else 12); s.lead(105,a,A,.85); s.lead(30,a,A,.62,tr=-12); s.lead(78,a,A,.6,tr=12) if a==40 else 0; s.bass(33,a,p,[(i*2,1.5,0 if i%2==0 else 7) for i in range(4)],.95); s.comp(30,a,p,[(2,1.2),(6,1.2)],.5,o=40)
    s.drums(32,16,{36:'X...X...',38:'..Xx..Xx',42:'x.x.x.x.',54:'x.x.x.x.'},1,step=1,fill=1); return s.render(n,48)
@song
def soldier(n): # When Johnny Comes Marching Home
    s=Song(276,bar=6,kit=16); A='e4=2 e4 e4=2 f#4 | g4=2 f#4 g4=2 e4 | d4=5 b3 | d4=5 b3 | e4=2 e4 e4=2 f#4 | g4=2 f#4 g4=2 a4 | b4=5 g4 | b4=5 g4'; B='b4=2 b4 b4=2 a4 | g4=2 a4 a4=2 a4 | a4=2 g4 f#4=2 g4 | g4=2 g4 g4=2 f#4 | e4=3 f#4=3 | g4=3 f#4=2 e4 | d#4=3 b3=3 | e4=5 b3'; p=['Em','Em','D','D','Em','Em','G','G'];q=['G','D','D','C','Am','Em','B','Em']; M={36:'X.....X.....',38:'x...xxX...xx'}; SH={36:'X.......x...',38:'......X.....',42:'x...x.x...x.'}; R=[(0,1.6,0),(2,.8,0),(3,1.6,0),(5,.8,0)]
    s.lead(78,0,A,.85); s.lead(72,8,B,.7); s.lead(78,8,B,.8); s.drums(0,16,M,.75); s.bass(38,8,q,R,.8); s.crash(16,32,48)
    AB=A+' | '+B; s.lead(30,16,AB,.8); s.lead(61,16,AB,.65); s.bass(38,16,p+q,R,.95); s.comp(30,16,p+q,[(0,1.4),(2,.6),(3,1.4),(5,.6)],.5,o=40); s.drums(16,16,SH,1,fill=1)
    s.lead(81,32,AB,.5); s.lead(78,32,AB,.7,tr=12); s.comp(81,32,p+q,1,.25,o=60,arp=[0,1,2]); s.bass(38,32,p+q,[(i,.7,0 if i%3 else 12) for i in range(6)],.95); s.drums(32,16,{36:'X.....X.....',38:'......x...xx',42:'x.x.x.x.x.x.'},.95,fill=1)
    s.lead(30,48,AB,.82,tr=12); s.lead(61,48,AB,.85); s.lead(56,48,AB,.75); s.lead(52,48,AB,.8); s.bass(38,48,p+q,R,1); s.comp(30,48,p+q,[(0,1.4),(2,.6),(3,1.4),(5,.6)],.52,o=40); s.drums(48,16,{**SH,38:'....x.X...xx',49:'X...........'},1,fill=1); return s.render(n,64)
if __name__=='__main__':
    import json; q='assets/music/index.json'; I=json.load(open(q)) if os.path.exists(q) else {}
    for k in sys.argv[1:] or S: I[k]=round(S[k](k),4)
    json.dump(I,open(q,'w'))
