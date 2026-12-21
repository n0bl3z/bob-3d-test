from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
# Синтез текстуры годичных колец и волокон, линейный RGBE
import numpy as np
from PIL import Image, ImageDraw
rng = np.random.default_rng(1557)
N=1024
y,x=np.mgrid[0:N,0:N].astype('f')/N
def noise(nx,ny):
    p=rng.normal(size=(ny,nx)).astype('f')
    return np.array(Image.fromarray(p).resize((N,N),Image.Resampling.BICUBIC))
def save(name,v):
    v=np.clip(v,0.004,1.8)
    ex=np.floor(np.log2(v))+1
    m=(256*v/2**ex).astype('uint8')
    a=np.stack([m,m,m,(128+ex).astype('uint8')],axis=2)
    with open(ROOT / (name+'.hdr'),'wb') as f:
        f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {N} +X {N}\n'.encode())
        for row in a:
            f.write(bytes([2,2,N//256,N%256]))
            for plane in row.T:
                for block in plane.reshape(-1,128): f.write(bytes([128])+block.tobytes())
for walnut in [False,True]:
    u,v=(y,x) if walnut else (x,y)
    def field(w,h):
        return noise(h,w) if walnut else noise(w,h)
    t=v+0.02*field(3,4)+0.004*field(6,18)+0.0015*field(18,64)
    if walnut: t+=0.2*u+0.02*np.sin(14*u+8*v)
    grain=np.sin(2*np.pi*(t*35+field(5,16)*0.14))
    lum=0.6+0.08*field(4,17)+0.08*field(23,146)+0.07*field(180,890)+0.05*field(800,810)
    lum+=0.08*grain-0.16*np.maximum(grain,0)**8
    pores=np.maximum(0,field(102,629)-0.8)
    lum-=pores*0.12
    if not walnut:
        scratches=Image.new('L',(N,N))
        draw=ImageDraw.Draw(scratches)
        for j in range(1350):
            a,b=rng.integers(0,N,2)
            draw.line((a,b,a+rng.normal()*27,b+rng.normal()*11),fill=int(rng.integers(15,110)),width=1)
        lum-=np.asarray(scratches)/255
        lum+=0.085*noise(20,20)+0.06*noise(60,60)
    save('walnut' if walnut else 'oak',lum)
