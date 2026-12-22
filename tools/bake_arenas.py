import cv2,numpy as np,sys,os,json,glob; sys.path.insert(0,os.path.dirname(__file__)); import media
from concurrent.futures import ProcessPoolExecutor; from PIL import Image; from bake import AMED
# texture size (pixels per pretend centimetre) for scenery and for the things you stand on
BU=dict(mosaic=3.4,glaze=5.2,stitch=3.0,glass=5.5,felt=3.4,engrave=2.9,letterpress=3.0,screen=2.6,wood=4.2,cave=5,mural=4,ukiyo=3.6,sumi=4.4,woodcut=3.0,ledger=3.0,mini=2.6); FU={k:v*.62 for k,v in BU.items()}
def job(a):
    aid,f=a; med=AMED[aid]; n=os.path.basename(f)[:-4]; im=cv2.imread(f,cv2.IMREAD_UNCHANGED)
    if im is None: return None
    im=cv2.cvtColor(im,cv2.COLOR_BGRA2RGBA) if im.shape[2]==4 else np.dstack([im[...,::-1],np.full(im.shape[:2],255,np.uint8)]); bg=n in('back','mid','front')
    if bg: im=cv2.resize(im,None,fx=.86,fy=.86,interpolation=cv2.INTER_AREA)
    if im[...,3].max()==0: Image.fromarray(np.zeros((4,4,4),np.uint8)).save(f'assets/ar/{aid}-{n}.webp'); return n
    seed=sum(map(ord,aid+n)); u=(BU if bg else FU)[med]; c,ink=media.make(im,med,u,seed); C,A=c[...,:3],c[...,3]
    if bg:
        flat=im[...,:3]/255.; k=dict(back=.62,mid=.7,front=.85)[n]; C=media.mix(media.blur(C.astype(np.float32),.8 if n=='back' else .4),C,.45); C=C*(.72 if med=='glass' and n!='front' else 1); C=C*k+(.72 if med=='glass' and n!='front' else 1)*media.spread(flat.astype(np.float32),im[...,3]/255.,1)*(1-k); A=im[...,3]/255. if n!='back' else np.ones_like(A)
        if n=='back': y=np.linspace(0,1,C.shape[0])[:,None,None]; x=np.linspace(-1,1,C.shape[1])[None,:,None]; C=C*(1-.22*x**4)*(1-.12*(y<.1)*(1-y*10))
    else: a=ink[...,3:]*(1-A[...,None]); C=C*A[...,None]+ink[...,:3]*a; A=np.clip(A+a[...,0],0,1); C=C/np.maximum(A[...,None],1e-3)
    o=np.dstack([np.clip(C,0,1),A]); o=(o*255).astype(np.uint8); os.makedirs('assets/ar',exist_ok=True)
    if n=='back': Image.fromarray(o[...,:3]).save(f'assets/ar/{aid}-{n}.webp',quality=74,method=5)
    else:
        if n=='base': o=cv2.resize(o,None,fx=.8,fy=.8,interpolation=cv2.INTER_AREA)
        Image.fromarray(o).save(f'assets/ar/{aid}-{n}.webp',quality=78,method=5)
    return n
if __name__=='__main__':
    ids=sys.argv[1:] or list(AMED)
    for i in ids: 
        for f in glob.glob(f'assets/ar/{i}-*'): os.remove(f)
    with ProcessPoolExecutor(2) as ex: list(ex.map(job,[(i,f) for i in ids for f in sorted(glob.glob(f'/tmp/ar/{i}/*.png'))]))
    print(sum(os.path.getsize(f) for f in glob.glob('assets/ar/*'))//1024,'KB',len(glob.glob('assets/ar/*')))
