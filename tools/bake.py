"""Turns the flat parts from export.mjs into painted atlases: assets/<sheet>.webp plus assets/atlas.json"""
import json,sys,cv2,numpy as np,os
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,os.path.dirname(__file__)); import media
OUT=3.0; M=json.load(open('/tmp/flat/meta.json')); ARENAS='caveman shepherd immortal viking thief mongol crossbow knight urumi samurai ninja doctor pirate lakota cowboy soldier'.split()
AMED=dict(zip(ARENAS,'cave mosaic glaze wood mini felt stitch glass mural ukiyo sumi engrave woodcut ledger letterpress screen'.split()))
def pre(im): im=im.astype(np.float32); im[...,:3]*=im[...,3:]/1; return im
def down(im,f): im=im.copy(); im[...,:3]*=im[...,3:]; h,w=im.shape[:2]; o=cv2.resize(im,(max(1,round(w*f)),max(1,round(h*f))),interpolation=cv2.INTER_AREA); o[...,:3]/=np.maximum(o[...,3:],1e-4); return o
def job(a):
    j,med=a; im=cv2.cvtColor(cv2.imread(f"/tmp/flat/{j['i']}.png",cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA); k=j['k']; c,e=media.make(im,med,k,(j['i']*37)%9973+7,j['n']=='head'); o=[]; out=min(k,OUT if j['s'] not in('things','prop') else 2.0 if j['n'] not in('mammoth.body','mammoth.neck') else 1.6)
    for I in(c,e):
        I=down(I,out/k); ys,xs=np.where(I[...,3]>.02); x0,x1,y0,y1=(xs.min(),xs.max()+1,ys.min(),ys.max()+1) if len(ys) else (0,1,0,1); I=I[y0:y1,x0:x1]; o.append((np.clip(I*255,0,255).astype(np.uint8),round(j['x']+x0/out,2),round(j['y']+y0/out,2),out))
    return j,o
def pack(items):
    items=sorted(items,key=lambda t:-t[1].shape[0]); area=sum((t[1].shape[0]+4)*(t[1].shape[1]+4) for t in items); W=int(max(max(t[1].shape[1] for t in items)+4,np.sqrt(area*1.12))); x=y=2; rh=0; pos=[]
    for n,I,ox,oy,k in items:
        h,w=I.shape[:2]
        if x+w+2>W: x=2; y+=rh+4; rh=0
        pos.append((n,I,x,y,ox,oy,k)); x+=w+4; rh=max(rh,h)
    H=y+rh+2; S=np.zeros((H,W,4),np.uint8); m={}
    for n,I,x,y,ox,oy,k in pos: S[y:y+I.shape[0],x:x+I.shape[1]]=I; m[n]=[x,y,I.shape[1],I.shape[0],ox,oy,k]
    # keep edge colours under transparent pixels, so scaling leaves no fringe
    a=S[...,3]; _,l=cv2.distanceTransformWithLabels((a<8).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(a>=8); lut=np.zeros((l.max()+1,3),np.uint8); lut[l[ys,xs]]=S[ys,xs,:3]; S[...,:3]=np.where((a<8)[...,None],lut[l],S[...,:3]); return S,m
if __name__=='__main__':
    only=set(sys.argv[1:]); J=[]
    for j in M:
        if j['s']=='prop': J+=[({**j,'s':'p-'+a},AMED[a]) for a in ARENAS if j['n'] in json.load(open('tools/props.json'))[a]]
        else: J.append((j,j['med']))
    if only: J=[x for x in J if x[0]['s'] in only]
    G={}
    with ProcessPoolExecutor(2) as ex:
        for j,o in ex.map(job,J,chunksize=4):
            for t,(I,x,y,k) in zip('ci',o): G.setdefault('props' if j['s'].startswith('p-') else j['s'],[]).append(((j['s'][2:]+'.' if j['s'].startswith('p-') else '')+j['n']+':'+t,I,x,y,k))
    os.makedirs('assets',exist_ok=True); A=json.load(open('assets/atlas.json')) if os.path.exists('assets/atlas.json') else {}
    from PIL import Image
    for s,it in G.items(): S,m=pack(it); Image.fromarray(S).save(f'assets/{s}.webp',quality=86,method=5,exact=True); A[s]=m; print(s,S.shape,os.path.getsize(f'assets/{s}.webp')//1024,'KB')
    json.dump(A,open('assets/atlas.json','w'),separators=(',',':'))
