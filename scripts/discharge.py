"""Seeded impact simulation with perspective, wind drag, gravity, bounce, and incandescent trails."""
from pathlib import Path
import numpy as np, argparse,subprocess
from scipy.ndimage import gaussian_filter
from PIL import Image
def burst(directory,seed=347,amount=2300):
    dst=Path(directory)
    dst.mkdir(parents=True,exist_ok=True)
    fps=30
    width,height=1280,720
    rng=np.random.default_rng(seed)
    phase=rng.uniform(-np.pi,np.pi,amount)
    speed=rng.weibull(2,amount)*4.6
    vel=np.stack([speed*np.cos(phase),rng.gamma(2.,1.38,amount),speed*np.sin(phase)],axis=-1)
    vel[:,1]=np.minimum(vel[:,1],8.)
    vel[:,0]+=.6
    pos=np.zeros_like(vel)
    spawn=rng.exponential(.09,amount)+.32
    life=rng.uniform(.41,1.49,amount)
    drag=rng.uniform(.38,1.8,amount)
    film=dst/'discharge.mp4'
    pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(film)],stdin=subprocess.PIPE)
    atlas=Image.new('RGBA',(2048,2048))
    def add(canvas,p,energy):
        depth=11.+p[:,2]
        f=1400/np.maximum(depth,1)
        x=(width*.46+p[:,0]*f).astype(int)
        y=(height*.72+(p[:,2]*-.17-p[:,1])*f).astype(int)
        live=(x>0)&(x<width)&(y>=0)&(y<height)&(depth>1)
        np.add.at(canvas,(y[live],x[live]),energy[live])
    def blur(a,s):return gaussian_filter(a,s,mode='constant')
    for frame in range(90):
        hot=np.zeros((height,width),np.float32)
        arc=np.zeros_like(hot)
        t=frame/fps
        for j in range(12):
            age=t+j/(fps*12)-spawn
            delta=(age>=0)[:,None]/(fps*12)
            vel+=(np.array([.61,-9.81,0])-drag[:,None]*vel)*delta
            pos+=vel*delta
            bounce=pos[:,1]<0.
            vel[bounce]*=[.72,-.38,.72]
            pos[bounce,1]*=-.38
            b=np.clip(1-age/life,0,1)**2*(age>=0)*2.8
            add(hot,pos,b)
            add(hot,pos*[1,-1,1],b*.10)
        # A rippling ring in world space and a collapsing energy column.
        u=t-.32
        a=np.linspace(0,2*np.pi,6200)
        radius=(1-np.exp(-max(0,u)*2.2))*6.2 if u>=0 else .18-u*2
        r=radius*(1+.007*np.sin(47*a+u*3)+.004*np.sin(81*a)) + rng.normal(0,.012,len(a))
        ring=np.stack([r*np.cos(a),.013+.04*np.sin(13*a+u*8),r*np.sin(a)],axis=-1)
        add(arc,ring,np.full(len(a),np.exp(-4*max(0,u))*(.3 if u<0 else 2.9)))
        if u<.2:
            h=np.linspace(0,6,len(a))
            x=np.sin(h*4+u*30)*np.sin(h*15)*.043+rng.normal(0,.012,len(h))
            add(arc,np.stack([x,h,0*h],-1),np.full(len(h),np.exp(-abs(u)*16)*2))
        def glow(field):
            base=blur(field,.84)
            area=Image.fromarray(field).resize((320,180),Image.Resampling.BOX)
            lo=np.asarray(area)
            halo=Image.fromarray(blur(lo,2)*2+blur(lo,11)*8).resize((width,height),Image.Resampling.BILINEAR)
            return base+np.asarray(halo)
        heat=glow(hot)
        charge=glow(arc)
        rgb=heat[:,:,None]*np.array([1.,.27,.038],np.float32)+charge[:,:,None]*np.array([.05,.54,.9],np.float32)
        col=1-np.exp(-rgb)
        encoded=np.uint8(255*np.sqrt(col))
        if 6<=frame<70:
            alpha=np.maximum(encoded.max(2),1)
            rgba=np.dstack([np.uint8(encoded.astype(np.float32)*255/alpha[:,:,None]),np.where(alpha>2,alpha,0)])
            f=frame-6
            atlas.paste(Image.fromarray(rgba).resize((256,144),Image.Resampling.LANCZOS),(f%8*256,f//8*256+56))
        pipe.stdin.write(encoded.tobytes())
    pipe.stdin.close()
    if pipe.wait():raise RuntimeError('ffmpeg failed')
    atlas.save(dst/'discharge-8x8.png')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('destination')
    p.add_argument('--seed',type=int,default=347)
    p.add_argument('--particles',type=int,default=2300)
    a=p.parse_args()
    burst(a.destination,a.seed,a.particles)
