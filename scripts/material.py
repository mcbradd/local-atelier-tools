"""Generate tileable industrial enamel or mineral crust with periodic noise and wrapped derivatives."""
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image
from pathlib import Path
import argparse

def generate(dest,size=2048,seed=418,kind='enamel'):
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[:size,:size].astype(np.float32)/size
    def noise(k,a=x,b=y):
        grid=rng.standard_normal((k,k),dtype=np.float32)
        return map_coordinates(grid,[b*k,a*k],order=1 if k>400 else 3,mode='grid-wrap')
    def sat(a):return np.clip(a,0,1)
    def rgb(a):return a[:,:,None]
    def mix(a,b,t):return np.asarray(a)+(np.asarray(b)-a)*rgb(sat(t))
    def ridge(v,w):return np.exp(-np.square(v/w))
    detail=noise(670)*.7+noise(1024)*.45
    if kind=='enamel':
        # Recessed plates, rivets and high points lose paint at different rates.
        u,v=(x*2)%1,(y*2)%1
        seam=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        rivet=np.hypot(np.abs(u-.5)-.438,np.abs(v-.5)-.438)
        bevel=ridge(seam,.019)+ridge(rivet-.022,.005)
        gap=ridge(seam,.006)+ridge(rivet-.021,.003)
        micro=noise(144)*.42+noise(300)*.27+detail*.25
        corrosion=noise(5)*.7+noise(13)*.51+noise(36)*.49+micro
        wear=corrosion+bevel*2.9+ridge(seam,.09)*.5
        scratch=sat((map_coordinates(rng.standard_normal((70,700),dtype=np.float32),[y*70,(x+.08*np.sin(2*np.pi*y))*700],order=1,mode='grid-wrap')*.85-2)*4)*sat(noise(8))
        chip=sat((wear-2.42)*6+scratch*8)
        primer=sat((wear-2.12)*5+scratch*8)
        stripe=sat((.067-np.abs(((x-y*.25+.09)%1)-.5))*200)*sat((.27-y)*700)*sat((y-.022)*700)
        paint=mix([207,63,23],[245,223,174],stripe)
        base=mix(mix(paint,[99,41,22],primer),[81,89,89],chip)
        metal=chip*.85
        rough=sat(.36+primer*.38-chip*.30+noise(6)*.08+micro*.09+gap*.18)
        height=.55-gap*.31-bevel*.09-chip*.054+.115*ridge(rivet,.018)+detail*.002+noise(130)*.002
        base=base*rgb(np.maximum(.16,1-gap*.84-bevel*.13+.04*noise(12)+.035*detail))+rgb(noise(128)*4)
    else:
        # Domain-warped, periodic Voronoi cells with secondary deposits along the margins.
        from scipy.spatial import cKDTree
        pts=rng.random((67,2))
        a=(x+.009*noise(19)+.002*noise(105))%1
        b=(y+.009*noise(24)+.002*noise(119))%1
        d,idx=cKDTree(pts,boxsize=1).query(np.stack([a,b],axis=-1),k=2,workers=6)
        edge=(d[:,:,1]-d[:,:,0]).astype(np.float32)
        fissure=ridge(edge,.0035)
        salt=sat(.43+noise(4)*.28+noise(14)*.1+noise(83)*.1+detail*.065+ridge(edge,.021)*.7)
        rough=.65+salt*.23+detail*.07
        metal=np.zeros_like(x)
        height=.32+salt*.13+detail*.015+.13*ridge(edge,.01)-fissure*.29+.05*noise(10)+.02*noise(96)
        base=mix([143,63,27],[242,226,198],salt)*rgb(1-fissure*.74+.07*detail)
    dh=lambda axis:(np.roll(height,1,axis)-np.roll(height,-1,axis))*size/188
    normal=np.stack([dh(1),-dh(0),np.ones_like(height)],axis=-1)
    normal/=rgb(np.linalg.norm(normal,axis=-1))
    ao=sat(1-3*np.maximum(0,gaussian_filter(height,size/220,mode='wrap')-height))
    dest=Path(dest)/kind
    dest.mkdir(parents=True,exist_ok=True)
    for name,arr in [('color',base/255),('normal',normal*.5+.5),('orm',np.stack([ao,rough,metal],axis=-1)),('height',height)]:
        assert np.isfinite(arr).all()
        Image.fromarray(np.rint(sat(arr)*255).astype('uint8')).save(dest/(name+'.png'))
        print(kind,name,'range',float(arr.min()),float(arr.max()),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('destination')
    ap.add_argument('--size',type=int,default=2048)
    ap.add_argument('--seed',type=int,default=418)
    ap.add_argument('--kind',choices=['enamel','salt','both'],default='both')
    a=ap.parse_args()
    for kind in (['enamel','salt'] if a.kind=='both' else [a.kind]):generate(a.destination,a.size,a.seed,kind)
