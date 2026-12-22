"""Sixteen ways to make a picture. Every function takes a flat drawing (rgb 0..1, alpha 0..1, pixels per centimetre) and returns it remade in that medium."""
import numpy as np, cv2
rng=np.random.default_rng
def noise(sh,scale,seed,sx=1,sy=1):
    h,w=sh; r=rng(seed); a=r.random((max(2,int(h/(scale*sy))+3),max(2,int(w/(scale*sx))+3)),np.float32)
    b=cv2.resize(a,(int(a.shape[1]*scale*sx)+2,int(a.shape[0]*scale*sy)+2),interpolation=cv2.INTER_CUBIC); return b[:h,:w]
def fbm(sh,scale,seed,sx=1,sy=1): return np.clip((noise(sh,scale,seed,sx,sy)*.55+noise(sh,max(1,scale/2.3),seed+1,sx,sy)*.3+noise(sh,max(1,scale/5),seed+2,sx,sy)*.15),0,1)
def warp(img,amp,scale,seed):
    h,w=img.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32); return cv2.remap(img,x+(noise((h,w),scale,seed)-.5)*2*amp,y+(noise((h,w),scale,seed+9)-.5)*2*amp,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
blur=lambda a,s:cv2.GaussianBlur(a,(0,0),max(.3,s))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a+1e-9),0,1))
lum=lambda c:c@np.array([.3,.59,.11],np.float32)
c3=lambda *v:np.array(v,np.float32)
hexc=lambda s:np.array([int(s[i:i+2],16)/255 for i in(1,3,5)],np.float32)
def spread(C,A,u):
    """Bleed the colours outwards past the outline so textures never pick up empty pixels."""
    m=(A<.6).astype(np.uint8); 
    if m.all(): return C
    _,l=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(m==0); lut=np.zeros((l.max()+1,3),np.float32); lut[l[ys,xs]]=C[ys,xs]; return lut[l]
class Pic:
    def __init__(s,C,A,u,seed,face=0):
        s.face=face
        s.u=u; s.seed=seed; s.A=A; s.C=spread(C,A,u); s.sh=A.shape; m=(A>.5).astype(np.uint8); s.m=m
        s.ds=cv2.distanceTransform(m,cv2.DIST_L2,5)/u
        k=np.ones((3,3),np.uint8); g=(cv2.dilate(s.C,k)-cv2.erode(s.C,k)).max(-1); e=((g>.07)&(m>0)); s.e=e; s.de=cv2.distanceTransform((~e).astype(np.uint8),cv2.DIST_L2,5)/u
        h=blur(np.sqrt(np.clip(s.ds,0,9)/9),2.2*u); gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)*u*3; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)*u*3
        s.li=np.clip((gx*.62+gy*.78)*1.4,-1,1) # light from the upper left, -1 shade .. 1 light
        s.y,s.x=np.mgrid[0:s.sh[0],0:s.sh[1]].astype(np.float32)
    def line(s,w,j=.4,seed=3,sil=0): 
        d=np.minimum(s.de,s.ds) if sil else s.de; ww=w*(1-j+2*j*noise(s.sh,9*s.u,s.seed+seed)); return 1-ss(ww*.5-.22,ww*.5+.32,d)
mix=lambda a,b,k:a+(b-a)*(k[...,None] if np.ndim(k)==2 else k)
def shade(p,C,lo=.3,hi=.22,cool=(.35,.3,.6)): return mix(mix(C,C*c3(*cool)*1.1,np.clip(-p.li,0,1)*lo*2),1-(1-C)*(1-.8*c3(1,.95,.8)),np.clip(p.li,0,1)*hi)
def voronoi(p,s,j=.8,seed=0,sy=1):
    gx,gy=p.x/s,p.y/(s*sy); ix,iy=np.floor(gx),np.floor(gy); W=int(ix.max())+4; H=int(iy.max())+4; r=rng(p.seed+seed); jx=r.random((H,W))*j+(1-j)/2; jy=r.random((H,W))*j+(1-j)/2; tone=r.random((H,W)).astype(np.float32)
    b1=np.full(p.sh,9e9,np.float32); b2=b1.copy(); cx=np.zeros(p.sh,np.float32); cy=cx.copy(); t=cx.copy()
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            a=(iy+dy+1).astype(int); b=(ix+dx+1).astype(int); X=ix+dx+jx[a,b]; Y=iy+dy+jy[a,b]; d=np.hypot(gx-X,gy-Y); n=d<b1; b2=np.where(n,b1,np.minimum(b2,d)); cx=np.where(n,X*s,cx); cy=np.where(n,Y*s*sy,cy); t=np.where(n,tone[a,b],t); b1=np.where(n,d,b1)
    return b2-b1,cx,cy,t
def samp(I,cx,cy): return I[np.clip(cy.astype(int),0,I.shape[0]-1),np.clip(cx.astype(int),0,I.shape[1]-1)]
# each medium -> colour, alpha
def cave(p):
    u=p.u; g=fbm(p.sh,1.1*u,p.seed); b=fbm(p.sh,9*u,p.seed+4); rock=c3(.86,.74,.56)*(.86+.24*fbm(p.sh,3*u,p.seed+8))[...,None]
    C=shade(p,p.C,.55,.3,(.42,.26,.24)); cov=ss(.18,.5,g+.42*b+.25*ss(4,0,p.ds)); C=mix(rock,C*(.82+.36*b)[...,None],cov*.93)
    k=np.maximum(p.line(1.5,.75),0)*ss(.25,.55,fbm(p.sh,2*u,p.seed+12)+.25); C=mix(C,c3(.13,.09,.08),k*.85); return C,blur(warp(p.A,.9*u,3*u,p.seed),.35*u)
def mosaic(p):
    u=p.u; s=(2.5 if p.face else 3.3)*u; e,cx,cy,t=voronoi(p,s,.42); C=samp(shade(p,p.C,.3,.3,(.55,.48,.62)),cx,cy); d=samp(p.ds,cx,cy); C=C*(.82+.36*t)[...,None]; C=mix(C,C*c3(.42,.36,.38),(d<(1.3 if p.face else 2.4))*.55); dx=(p.x-cx)/s; dy=(p.y-cy)/s; C=C*(1-.22*(dx+dy))[...,None]; C=mix(c3(.33,.26,.22)*1.0,C,ss(.06,.2,e)); return np.clip(C,0,1),p.A
def glaze(p):
    u=p.u; C=shade(p,p.C,.42,.2,(.42,.4,.6)); C=C*(.88+.26*fbm(p.sh,6*u,p.seed))[...,None]; C=mix(C,c3(.1,.12,.2),p.line(1.15,.25)*.82); hl=ss(.62,.86,p.li+.2*fbm(p.sh,3*u,p.seed+5)-.05)*(p.ds<4.5); C=mix(C,c3(1,1,.96),hl*.6)
    r=np.floor(p.y/(9*u)); bx=(p.x/(18*u)+(r%2)*.5)%1; by=(p.y/(9*u))%1; j=np.minimum(np.minimum(bx,1-bx)*18,np.minimum(by,1-by)*9); C=mix(C,C*c3(.45,.4,.45),(1-ss(.2,.6,j))*(.25 if p.face else .6)); e,_,_,_=voronoi(p,7*u,.95,3); C=mix(C,c3(.95,.95,.85),(1-ss(.0,.035,e))*.22); return C,p.A
def wood(p):
    u=p.u; al=p.x if p.sh[1]>p.sh[0]*1.5 else p.y; ac=p.y if p.sh[1]>p.sh[0]*1.5 else p.x; w=fbm(p.sh,14*u,p.seed)*9*u; q=(ac+w)/(1.15*u); gr=.5+.5*np.sin(q*2.1+3*noise(p.sh,5*u,p.seed+3)); gr=gr*.6+.4*(noise(p.sh,1.2*u,p.seed+5,1,8) if al is p.y else noise(p.sh,1.2*u,p.seed+5,8,1))
    base=c3(.6,.41,.25)*(.72+.42*gr)[...,None]; C=shade(p,p.C,.42,.3,(.45,.32,.32))*(.86+.26*gr)[...,None]; worn=ss(.62,.8,fbm(p.sh,4*u,p.seed+7)+.26*ss(1.6,0,p.ds)+.2*gr-.12); C=mix(C,base,worn*(.3 if p.face else .75)); l=p.line(1.35,.3); C=mix(C,c3(.17,.09,.06),l*.9); hl=np.roll(l,(int(1.1*u),int(1.1*u)),(0,1)); C=mix(C,1-(1-C)*.45,np.clip(hl-l,0,1)*.5); return C,p.A
def mini(p):
    u=p.u; C=shade(p,p.C,.3,.16,(.5,.4,.65)); g=(p.C[...,0]>.75)&(p.C[...,1]>.6)&(p.C[...,2]<.42)&(p.C[...,1]-p.C[...,2]>.28); gl=.62+.6*noise(p.sh,3*u,p.seed)+.32*np.clip(p.li+.2,0,1); C=np.where(g[...,None],np.clip(c3(.93,.72,.28)*gl[...,None],0,1),C); C=C*(.95+.1*noise(p.sh,.8*u,p.seed+3))[...,None]; C=mix(C,C*c3(.6,.5,.6),ss(2.2,.2,p.de)*.24); C=mix(C,c3(.17,.08,.09),p.line(.72,.35)*.9); return C,p.A
def felt(p):
    u=p.u; f=np.zeros(p.sh,np.float32); r=rng(p.seed); n=int(p.m.sum()/(1.1*u*u))
    ys,xs=np.where(p.m>0); 
    if len(ys): 
        i=r.integers(0,len(ys),n); a=r.random(n)*6.28; L=(2.1+r.random(n)*2.2)*u; v=r.random(n)
        for k in range(n): cv2.line(f,(int(xs[i[k]]),int(ys[i[k]])),(int(xs[i[k]]+np.cos(a[k])*L[k]),int(ys[i[k]]+np.sin(a[k])*L[k])),float(v[k]),max(1,int(.28*u)),cv2.LINE_AA)
    C=shade(p,warp(p.C,.5*u,1.3*u,p.seed),.3 if p.face else .5,.2,(.45,.35,.48))*(.78+.36*f)[...,None]*(.9+.2*fbm(p.sh,4*u,p.seed+2))[...,None]; cd=(1-ss(.42,.66,p.de))*(.0 if p.face else 1); tw=.5+.5*np.sin((p.x+p.y)/(.62*u)); C=mix(C,mix(np.broadcast_to(c3(.96,.9,.76),C.shape),np.broadcast_to(c3(.55,.42,.3),C.shape),ss(.35,.65,tw)),cd*.92*(p.ds>1.3)); sh=(1-ss(1.05,2.2,p.de))*(1-cd); C=mix(C,C*.55,sh*(0 if p.face else .55)); C=mix(C,c3(.14,.07,.06),p.line(.8,.3)*.85) if p.face else C
    return np.clip(C,0,1),ss(.42,.6,blur(warp(p.A,.75*u,.9*u,p.seed+6),.25*u))
def stitch(p):
    u=p.u; key=(np.round(p.C*12)@c3(1,3.7,9.1)); ang=(np.sin(key*2.3)*.9+(noise(p.sh,16*u,p.seed)-.5)*1.3).astype(np.float32); a,b=np.cos(ang),np.sin(ang); al=p.x*a+p.y*b; ac=-p.x*b+p.y*a; per=1.12*u; row=np.floor(ac/per); t=(ac/per)%1; pr=np.sin(t*np.pi)**.6; st=((al/(6.5*u)+row*.37)%1); br=ss(.0,.07,st)*ss(1,.93,st); rj=np.sin(row*12.9898)*43758.5453; rj=rj-np.floor(rj)
    C=shade(p,p.C,.45,.2,(.4,.35,.55)); C=C*((.5+.62*pr)*(.8+.2*br)*(.86+.26*rj))[...,None]; C=C+(.16*(pr>.85)*br)[...,None]*C; l=p.line(1.7,.12); tw=.5+.5*np.sin((p.x*.8+p.y*1.1)/(.55*u)); C=mix(C,c3(.13,.1,.15)*(.7+1.0*tw)[...,None],l*.95); return np.clip(C,0,1),p.A
def glass(p):
    u=p.u; h=cv2.cvtColor(np.clip(p.C,0,1).astype(np.float32),cv2.COLOR_RGB2HSV); h[...,1]=np.clip(h[...,1]*1.25+.05,0,1); C=cv2.cvtColor(h,cv2.COLOR_HSV2RGB); n=fbm(p.sh,8*u,p.seed); st=noise(p.sh,2.2*u,p.seed+3,1,7); lit=.62+.5*ss(0,7,np.minimum(p.de,p.ds))+.35*(n-.5)+.22*(st-.5); C=C*lit[...,None]; C=mix(C,1-(1-C)*.35,ss(.62,.9,n*.6+st*.5)*.42); sp=rng(p.seed).random(p.sh)>.9992; sp=blur(cv2.dilate(sp.astype(np.float32),np.ones((3,3))),.3*u); C=np.clip(C+sp[...,None]*.7,0,1)
    d=np.minimum(p.de,p.ds+.9); l=1-ss(.95,1.35,d); hl=ss(.75,.2,d); lead=c3(.13,.13,.17)+c3(.25,.26,.3)*(hl*(.4+.6*noise(p.sh,4*u,p.seed+8)))[...,None]; return mix(C,lead,l),p.A
def mural(p):
    u=p.u; C=shade(p,p.C,.15,.12,(.7,.3,.3)); r=ss(3.4,.4,np.minimum(p.de,p.ds)); e,_,_,t=voronoi(p,1.05*u,.9,2); dots=(1-ss(.22,.34,1-e*1.0*0-np.hypot(0,0)))*0; stip=(t<r*.85)&(e>.22); C=mix(C,C*c3(.78,.4,.36),stip*.8); C=C*(.86+.24*fbm(p.sh,5*u,p.seed))[...,None]; l=p.line(.95,.3); C=mix(C,c3(.13,.06,.05),l*.95); e2,_,_,_=voronoi(p,24*u,1,7); cr=(1-ss(0,.012,e2))*(noise(p.sh,14*u,p.seed+9)>.55); C=mix(C,c3(.9,.82,.68),cr*.7); fl=ss(.8,.84,fbm(p.sh,2.6*u,p.seed+11)); return mix(C,c3(.88,.8,.66),fl*.8),p.A
def ukiyo(p):
    u=p.u; q=np.roll(p.C,(int(.45*u),int(-.55*u)),(0,1)); C=q.copy(); gy=np.clip(p.y/p.sh[0],0,1); bk=ss(.5,1.05,gy+.18*(noise(p.sh,20*u,p.seed)-.5)); C=mix(C,C*c3(.5,.5,.68),bk*.5); C=mix(C,C*c3(.58,.55,.72),ss(.1,.35,-p.li)*.62); gr=.5+.5*np.sin((p.x+fbm(p.sh,22*u,p.seed+2)*16*u)/(.62*u)); C=C*(.94+.1*gr)[...,None]; C=mix(C,c3(.96,.91,.8),(fbm(p.sh,1.0*u,p.seed+6)>.79)*.35); l=p.line(1.25,.6); return mix(C,c3(.08,.09,.17),l*.96),p.A
def sumi(p):
    u=p.u; L=lum(p.C); red=(p.C[...,0]>.6)&(p.C[...,1]<.35); n=fbm(p.sh,5*u,p.seed); fi=noise(p.sh,.75*u,p.seed+4,9,1); t=.06+L*.85+.2*(n-.45)+.16*np.clip(p.li,0,1); edge=ss(1.7,.2,p.ds)*.12; dry=ss(.78,.9,fi*.55+n*.5+.12*np.clip(p.li,0,1)); t=np.clip(t-edge+dry*.5,0.03,1); C=np.stack([t*1.0,t*.99,t*.965],-1); C=np.where(red[...,None],c3(.78,.12,.1)*(.8+.4*n)[...,None],C); l=p.line(1.1,.8); C=mix(C,c3(.03,.03,.05),l*.8); return np.clip(C,0,1),ss(.35,.65,blur(warp(p.A,.9*u,2.2*u,p.seed+7),.3*u))
def hatch(p,ang,per,t,wob=1.2): 
    a,b=np.cos(ang),np.sin(ang); q=(-p.x*b+p.y*a+(noise(p.sh,16*p.u,p.seed+int(ang*50))-.5)*wob*p.u*3)/(per*p.u); d=np.abs((q%1)-.5)*2; return ss(1-t-.16,1-t+.16,d)
def engrave(p):
    u=p.u; L=lum(p.C); red=(p.C[...,0]>.6)&(p.C[...,1]<.35); grn=(p.C[...,1]-p.C[...,0]>.12)&(p.C[...,1]-p.C[...,2]>.2); dk=np.clip(1.14-L*1.24-.42*p.li,0,1); k=hatch(p,.72,1.55,np.clip(dk*.95,0,.86)*(dk>.12)); k=np.maximum(k,hatch(p,-.55,1.6,np.clip((dk-.42)*1.25,0,.8)*(dk>.45))); k=np.maximum(k,hatch(p,.1,1.6,np.clip((dk-.72)*1.3,0,.7)*(dk>.74))); pap=c3(.95,.91,.81)*(.95+.08*noise(p.sh,2*u,p.seed))[...,None]; pap=np.where(red[...,None],c3(.85,.2,.14),pap); pap=np.where(grn[...,None],c3(.66,.8,.38),pap); C=mix(pap,c3(.1,.08,.09),k*.93); return mix(C,c3(.08,.06,.07),p.line(.95,.35)*.97),p.A
def woodcut(p):
    u=p.u; C=np.roll(p.C,(int(-.7*u),int(.8*u)),(0,1)); C=mix(C,c3(.93,.87,.72),(fbm(p.sh,.9*u,p.seed)>.76)*.5); C=C*(.92+.14*fbm(p.sh,7*u,p.seed+3))[...,None]; s=np.clip(-p.li*1.5+.12-.35*(p.ds>9),0,1); k=hatch(p,.18,2.5,np.clip(s*(.45 if p.face else .8),0,.72)*(s>.14),.8); C=mix(C,c3(.09,.07,.09),k*.95); return mix(C,c3(.08,.06,.08),p.line(1.9,.55)),p.A
def ledger(p):
    u=p.u; pap=c3(.95,.92,.82); f=noise(p.sh,.62*u,p.seed,1,1); a=1.05; q=(p.x*np.cos(a)+p.y*np.sin(a)+(noise(p.sh,8*u,p.seed+2)-.5)*5*u)/(1.25*u); st=.5+.5*np.sin(q*6.283); cov=np.clip(.62+.5*st+.35*(f-.5)-.12*np.clip(p.li,0,1)+.35*np.clip(-p.li,0,1),0,1); C=mix(np.broadcast_to(pap,p.C.shape),p.C*.96,cov); C=C*(.93+.12*f)[...,None]; C=mix(C,c3(.17,.14,.2),p.line(.95,.5)*.85); rl=np.abs(((p.y/(13*u))%1)-.5)*13; return mix(C,c3(.45,.6,.8),(rl>6.32)*.28),p.A
def letterpress(p):
    u=p.u; L=lum(p.C); red=(p.C[...,0]>.6)&(p.C[...,1]<.38); gold=(p.C[...,0]>.8)&(p.C[...,1]>.65)&(p.C[...,2]<.45); pap=c3(.93,.84,.66)*(.92+.14*fbm(p.sh,4*u,p.seed))[...,None]; dk=np.clip(.88-L*(1.2 if p.face else 1.05)-.34*p.li,0,.93); s=1.9*u; a=.785; gx=(p.x*np.cos(a)+p.y*np.sin(a))/s; gy=(-p.x*np.sin(a)+p.y*np.cos(a))/s; d=np.hypot((gx%1)-.5,(gy%1)-.5); r=np.sqrt(dk)*.72; k=1-ss(r-.09,r+.09,d); base=np.where(red[...,None],c3(.8,.17,.12),mix(pap,p.C,.6)); base=np.where(gold[...,None],c3(.93,.72,.25),base); C=mix(base,c3(.12,.08,.07),k*.92); sp=ss(.76,.8,fbm(p.sh,.95*u,p.seed+6)); C=mix(C,pap,sp*.6); return mix(C,c3(.1,.07,.06),p.line(1.35,.35)*.96),p.A
def screen(p):
    u=p.u; s=max(2,int(round(1.75*u))); h,w=p.sh; sm=lambda I:cv2.resize(cv2.resize(I,(max(1,w//s),max(1,h//s)),interpolation=cv2.INTER_AREA),(w,h),interpolation=cv2.INTER_NEAREST); L=sm(np.clip(lum(p.C)*1.05+.3*p.li+.04-.32*p.line(1.1,0),0,1).astype(np.float32)); L=np.clip(L+.1*(sm(rng(p.seed).random((h,w)).astype(np.float32))-.5),0,1); L=np.floor(L*9)/8; ks=[0,.2,.45,.7,1]; cs=np.array([[.02,.1,.06],[.04,.26,.14],[.17,.58,.27],[.52,.9,.42],[.95,1,.85]]); C=np.stack([np.interp(L,ks,cs[:,i]) for i in range(3)],-1).astype(np.float32); sl=.8+.28*((p.y//max(1,s/2))%2); C=C*sl[...,None]; return np.clip(C,0,1),(sm(p.A)>.45).astype(np.float32)
MEDIA=dict(cave=cave,mosaic=mosaic,glaze=glaze,wood=wood,mini=mini,felt=felt,stitch=stitch,glass=glass,mural=mural,ukiyo=ukiyo,sumi=sumi,engrave=engrave,woodcut=woodcut,ledger=ledger,letterpress=letterpress,screen=screen)
# outline: colour, width in cm, wobble
EDGE=dict(cave=('#20140f',2.3,1.0),mosaic=('#2a1f1c',2.2,.1),glaze=('#101a30',2.3,.1),wood=('#24130c',2.4,.35),mini=('#24101a',1.8,.15),felt=('#2a1812',2.6,.6),stitch=('#1c1622',2.4,.35),glass=('#17171f',2.7,.12),mural=('#220c0a',2.2,.2),ukiyo=('#10132a',2.4,.8),sumi=('#0c0c12',2.0,1.3),engrave=('#14100f',2.0,.25),woodcut=('#120d12',2.9,.8),ledger=('#1d1826',2.0,.6),letterpress=('#160e0c',2.4,.3),screen=('#03140a',2.5,0))
def make(img,med,u,seed,face=0):
    I=img.astype(np.float32)/255; A=I[...,3]; C=I[...,:3]; p=Pic(C,A,u,seed,face); C,A2=MEDIA[med](p); col,w,wb=EDGE[med]; A2=np.clip(A2,0,1)
    d=cv2.distanceTransform((A2<.5).astype(np.uint8),cv2.DIST_L2,5)/u; ww=w*(1-.25*wb+.5*wb*noise(p.sh,5*u,seed+20)) if wb else w; 
    if med=='screen': s=max(2,int(round(1.75*u))); d=cv2.resize(cv2.resize(d,(max(1,p.sh[1]//s),max(1,p.sh[0]//s)),interpolation=cv2.INTER_AREA),(p.sh[1],p.sh[0]),interpolation=cv2.INTER_NEAREST)
    E=1-ss(ww-.22,ww+.22,d); ink=np.dstack([np.broadcast_to(hexc(col),C.shape),E]); return np.dstack([np.clip(C,0,1),A2]),ink
