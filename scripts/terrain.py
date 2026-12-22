"""Hypsometric tint + multidirectional hillshade for the base map."""
import numpy as np
from scipy.ndimage import gaussian_filter, zoom

# natural, muted ramp (metres -> hex)
RAMP=[(0,'#E8E0BF'),(90,'#E4DCB6'),(180,'#D8D0A0'),(350,'#C9C791'),(600,'#B4BC85'),(900,'#9BAA78'),
      (1250,'#839A6B'),(1600,'#6C875C'),(2000,'#607D56'),(2400,'#6B8659'),(2800,'#8E9C78'),
      (3150,'#B1AD92'),(3500,'#C9C3AE'),(3900,'#E0DCCF'),(4450,'#F6F4EE')]
def _hex(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],float)/255
def tint(z):
    zs=np.array([r[0] for r in RAMP],float); cs=np.array([_hex(r[1]) for r in RAMP])
    out=np.empty(z.shape+(3,))
    for k in range(3): out[...,k]=np.interp(z,zs,cs[:,k])
    return out

def hillshade(z,res=30.,az=315,alt=40,ve=1.0):
    gy,gx=np.gradient(z*ve,res)  # gy: d/drow (south positive)
    slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)  # row increases southward
    a=np.radians(360-az+90); alt=np.radians(alt)
    return np.clip(np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(a-aspect+np.pi/2*0),0,1)

def hs_multi(z,res=30.,ve=1.8):
    # classic multidirectional (Mark 1992 weights) using standard azimuth conv.
    zz=z*ve
    gy,gx=np.gradient(zz,res)  # gx east+, gy south+
    slope=np.arctan(np.hypot(gx,gy))
    asp=np.arctan2(gy,-gx)      # direction of downslope, math convention w/ north up
    alt=np.radians(38)
    tot=0;wsum=0
    for az,w in [(315,.40),(270,.20),(360,.20),(225,.12),(45,.08)]:
        a=np.radians(az)
        # light vector from azimuth az (clockwise from north)
        lx,ly=np.sin(a),np.cos(a)   # east, north
        nx,ny=-gx,gy                # surface normal horizontal comps (east, north): north = -gy... 
        # surface normal = (-dz/dx, -dz/dy_north, 1); dz/dy_north = -gy
        nxx=-gx; nyy=gy
        nz=1.0
        norm=np.sqrt(nxx**2+nyy**2+nz**2)
        dot=(nxx*lx*np.cos(alt)+nyy*ly*np.cos(alt)+nz*np.sin(alt))/norm
        tot=tot+w*np.clip(dot,0,1); wsum+=w
    return tot/wsum, slope

def render(z,res=30.,dry=None):
    z=np.nan_to_num(z,nan=60)
    zs=gaussian_filter(z,0.8)
    hs,slope=hs_multi(zs,res,ve=2.0)
    hs=(hs-np.percentile(hs,1))/(np.percentile(hs,99.5)-np.percentile(hs,1)); hs=np.clip(hs,0,1)
    # local relief ("sky view" proxy)
    rel=zs-gaussian_filter(zs,18)
    ao=np.clip(rel/260.,-1,1)
    base=tint(zs)
    if dry is not None:
        base=base*(1-dry[...,None])+tint_dry(zs)*dry[...,None]
    shade=0.60+0.62*hs                 # multiply
    shade=shade*(1+0.10*ao)            # ridges lighter, hollows darker
    rgb=base*shade[...,None]
    # steep rock/granite desaturation toward warm grey above treeline & on cliffs
    steep=np.clip((np.degrees(slope)-38)/22,0,1)*np.clip((zs-1500)/1500,0,1)
    grey=np.array([.62,.60,.56])
    rgb=rgb*(1-.28*steep[...,None])+grey*(.28*steep[...,None])*shade[...,None]
    # soft highlights on sunlit faces
    rgb=rgb+0.05*np.clip(hs-0.75,0,1)[...,None]
    return np.clip(rgb,0,1),hs

DRY=[(0,'#DCCDA0'),(1000,'#D8C99C'),(1200,'#D2C497'),(1600,'#C4B88C'),(2200,'#B2A883'),(2800,'#A89E80'),(3300,'#BDB6A0'),(3800,'#D3CEC0'),(4450,'#F2EFE8')]
def tint_dry(z):
    zs=np.array([r[0] for r in DRY],float); cs=np.array([_hex(r[1]) for r in DRY])
    out=np.empty(z.shape+(3,))
    for k in range(3): out[...,k]=np.interp(z,zs,cs[:,k])
    return out

# ----------------------------------------------------------------------------------------------
# Habitat-based rendering (CALVEG broad assemblages -> colour, modulated by hillshade)
VEG_COL={1:'#476A30',2:'#628A47',3:'#3A5E4B',4:'#2C4A27',5:'#96AA4C',6:'#B6B06B',7:'#9A8D5B',8:'#B6AE88',
         9:'#D8C88F',10:'#A8BF79',11:'#C2BAAA',12:'#F4F5F2',13:'#CDBFAE',14:'#9DBBC4',15:'#CBC797'}
def render_veg(z,veg,res=30.,shaded=True):
    from scipy.ndimage import distance_transform_edt
    z=np.nan_to_num(z,nan=100)
    zs=gaussian_filter(z,0.8)
    veg=veg.copy()
    unm=veg==0
    if unm.any():
        dist,idx=distance_transform_edt(unm,return_distances=True,return_indices=True)
        near=veg[idx[0],idx[1]]
        veg=np.where(unm&(dist<25),near,np.where(unm,8,veg)).astype(veg.dtype)   # large gaps (east of the Sierra) -> sagebrush/scrub
    veg[(veg==9)&(z<150)]=15   # valley-floor grassland reads as farmland
    patch=None
    if (veg==15).any():
        from scipy.spatial import cKDTree
        rng=np.random.default_rng(5)
        H_,W_=z.shape
        th=np.radians(9)
        yy,xx=np.mgrid[0:H_:2,0:W_:2].astype(np.float32)
        u=xx*np.cos(th)-yy*np.sin(th); v=xx*np.sin(th)+yy*np.cos(th)   # rotated field grid
        lab=np.zeros(yy.shape,np.int64); n=0
        ucut=np.cumsum(rng.uniform(16,48,int(u.max()/16)+4))+u.min()-30
        ui=np.searchsorted(ucut,u)
        for k_ in np.unique(ui):
            vcut=np.cumsum(rng.uniform(14,55,int(v.max()/14)+4))+v.min()-rng.uniform(0,40)
            m_=ui==k_
            lab[m_]=n+np.searchsorted(vcut,v[m_]); n+=len(vcut)+1
        pal=np.array([_hex(c) for c in ['#8A9E58','#9BAA62','#B1B572','#C4B985','#AB966A','#D3CAA2','#788F4E','#978760','#BAA97A','#A3B06E','#CDC291','#8E8458']],np.float32)
        wts=np.array([.16,.14,.12,.10,.08,.07,.08,.05,.07,.06,.04,.03]); wts/=wts.sum()
        cid=rng.choice(len(pal),size=n,p=wts)
        small=pal[cid][lab]
        small=small*(1+0.05*rng.normal(0,1,(n,1))[lab])
        edge=np.zeros(lab.shape,np.float32)
        edge[:-1]+=lab[:-1]!=lab[1:]; edge[:,:-1]+=lab[:,:-1]!=lab[:,1:]
        small=small*(1-0.05*np.clip(edge,0,1))[...,None]
        patch=np.repeat(np.repeat(small,2,0),2,1)[:H_,:W_]
        patch=gaussian_filter(patch,(0.7,0.7,0)).astype(np.float32)
    # soft class weights
    acc=np.zeros(z.shape+(3,),np.float32)
    for k,hexc in VEG_COL.items():
        m=(veg==k).astype(np.float32)
        if not m.any(): continue
        w=gaussian_filter(m,1.1)
        col=_hex(hexc).astype(np.float32)
        if k==11:   # granite: warmer/darker low, cooler/lighter high
            lo=np.array([.72,.69,.63],np.float32); hi=np.array([.86,.85,.82],np.float32)
            t=np.clip((zs-1200)/2400,0,1)[...,None].astype(np.float32)
            cimg=lo*(1-t)+hi*t
            acc+=w[...,None]*cimg
        elif k==15:  # fields: satellite-style patchwork of irregular parcels
            acc+=w[...,None]*patch
        else:
            # gentle elevation modulation inside a class (cooler/lighter when high, warmer when low)
            t=np.clip((zs-1800)/1800,-1,1)[...,None].astype(np.float32)
            acc+=w[...,None]*(col*(1+0.07*t)+np.array([.0,.0,.02],np.float32)*t)
    wsum=acc.sum(-1,keepdims=True)
    base=acc
    # normalise by total weight (weights sum ~1 but edge blur may leave <1)
    tot=sum(gaussian_filter((veg==k).astype(np.float32),1.1) for k in VEG_COL if (veg==k).any())
    base=acc/np.maximum(tot[...,None],1e-3)
    if not shaded: return np.clip(base,0,1),None      # flat albedo for external renderers
    hs,slope=hs_multi(zs,res,ve=2.0)
    hs=(hs-np.percentile(hs,1))/(np.percentile(hs,99.5)-np.percentile(hs,1)); hs=np.clip(hs,0,1)
    rel=zs-gaussian_filter(zs,18); ao=np.clip(rel/260.,-1,1)
    shade=(0.58+0.62*hs)*(1+0.10*ao)
    rgb=base*shade[...,None]
    # steep rock faces: modest granite grey on very steep slopes (cliffs read as rock even under forest)
    sl=np.degrees(slope)
    steep=np.clip((sl-34)/16,0,1)*np.clip((zs-500)/700,0,1)*0.30
    steep=steep*(veg!=14)*(veg!=15)
    grey=np.array([.66,.63,.58])
    rgb=rgb*(1-steep[...,None])+grey*shade[...,None]*steep[...,None]
    rgb=rgb+0.05*np.clip(hs-0.75,0,1)[...,None]
    return np.clip(rgb,0,1),hs
