import cv2,numpy as np,json,subprocess,sys
from PIL import Image
A=json.loads(subprocess.check_output(['node','-e',"import('./arenas.js').then(m=>console.log(JSON.stringify(m.ARENA)))"])); at=json.load(open('assets/atlas.json')); L=lambda f:np.array(Image.open(f).convert('RGBA')).astype(np.float32)/255
PS=L('assets/props.webp')
def over(D,I,x,y):
    h,w=I.shape[:2]; x,y=int(x),int(y); x0,y0=max(0,x),max(0,y); x1,y1=min(D.shape[1],x+w),min(D.shape[0],y+h)
    if x1<=x0 or y1<=y0: return
    s=I[y0-y:y1-y,x0-x:x1-x]; D[y0:y1,x0:x1]=D[y0:y1,x0:x1]*(1-s[...,3:])+s[...,:3]*s[...,3:]
def rs(I,f): J=I.copy(); J[...,:3]*=J[...,3:]; J=cv2.resize(J,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); J[...,:3]/=np.maximum(J[...,3:],1e-4); return J
def one(k,W=960,H=600,z=33):
    D=np.zeros((H,W,3),np.float32); a=A[k]; cx,cy=W/2,H*.74
    for n in('back','mid','front'): I=L(f'assets/ar/{k}-{n}.webp'); f=W*1.04/max(I.shape[1],5) if I.shape[1]>9 else 1; J=rs(I,f) if I.shape[1]>9 else I; over(D,J,(W-J.shape[1])/2,H-J.shape[0])
    for i,f in enumerate(a['floors']):
        try: P=L(f'assets/ar/{k}-post{i}.webp')
        except: continue
        for x in f['sup']: J=rs(P,z/96); over(D,J,cx+x*z-J.shape[1]/2,cy-f['y']*z-.2*z)
    B=L(f'assets/ar/{k}-base.webp'); J=rs(B,z/(96*.8)); over(D,J,cx-15*z,cy-14*z)
    for i,f in enumerate(a['floors']):
        if f['k'] in 'PM': J=rs(L(f'assets/ar/{k}-slab{i}.webp'),z/96); over(D,J,cx+(f['x0']-1.2)*z,cy-(f['y']+.8)*z)
    for n,x,y in a['props']:
        for t in 'ic': q=at['props'][f'{k}.{n}:{t}']; J=rs(PS[q[1]:q[1]+q[3],q[0]:q[0]+q[2]],z/100/q[6]); over(D,J,cx+x*z+q[4]*z/100,cy-y*z+q[5]*z/100)
    return (np.clip(D,0,1)*255).astype(np.uint8)
ks=sys.argv[2:]; I=[one(k) for k in ks]; Image.fromarray(np.vstack([np.hstack(I[i:i+2]) for i in range(0,len(I),2)])).save(sys.argv[1],quality=85)
