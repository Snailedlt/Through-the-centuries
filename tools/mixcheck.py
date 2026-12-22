import sys; sys.path.insert(0,'tools'); import songs as Q, numpy as np
from tinysoundfont import Synth
def rms(s,sel):
    syn=Synth(gain=-8,samplerate=22050); sf=syn.sfload('tools/ms.sf3'); chs={}; ev=[]; nc=0
    for e in s.ev:
        ins,t,l,p,v,pan,vol=e[:7]
        if not sel(e): continue
        if ins not in chs:
            c=9 if ins=='dr' else nc+(nc>=9); chs[ins]=c; nc+=ins!='dr'; syn.program_select(c,sf,128 if ins=='dr' else 0,s.kit if ins=='dr' else ins,ins=='dr'); syn.control_change(c,7,vol)
        ev+=[(int(t*22050),1,chs[ins],p,v),(int((t+l)*22050),0,chs[ins],p,0)]
    ev.sort(key=lambda e:(e[0],e[1])); pos=0; out=[]
    for T,on,c,p,v in ev:
        if T>pos: out.append(np.frombuffer(bytes(syn.generate(T-pos)),np.float32).copy()); pos=T
        syn.noteon(c,p,int(max(1,min(127,v*118)))) if on else syn.noteoff(c,p)
    x=np.concatenate(out) if out else np.zeros(2); x=x.reshape(-1,2).mean(1); X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/22050); w=np.where(f<200,.25,np.where(f<500,.6,1.0)); x=np.fft.irfft(X*w,len(x)); return x
for k in sys.argv[1:] or Q.S:
    keep=[]; o=Q.Song.lead
    def lead(s,*a,**b): i=len(s.ev); o(s,*a,**b); s.ev[i:]=[(*e,'L') for e in s.ev[i:]]
    Q.Song.lead=lead; Q.Song.render=lambda s,n,b,gain=0: keep.append((s,b)) or 0; Q.S[k](k); s,b=keep[0]; kinds={'lead':lambda e:len(e)>7,'drums':lambda e:e[0]=='dr','bass':lambda e:len(e)<8 and e[0]!='dr' and e[0] in(32,33,38,42,43),'comp':lambda e:len(e)<8 and e[0]!='dr' and e[0] not in(32,33,38,42,43)}
    L=b*s.bar*s.u; r=[]; X={n:rms(s,q) for n,q in kinds.items()}; Q.Song.lead=o
    for n,x in X.items(): r.append(n+' '+' '.join(f"{20*np.log10(np.sqrt((x[int(i*L/8*22050):int((i+1)*L/8*22050)]**2).mean() if len(x)>int((i+.5)*L/8*22050) else 0)+1e-6):4.0f}" for i in range(8)))
    print(f'{k:10}',' | '.join(r),flush=True)
