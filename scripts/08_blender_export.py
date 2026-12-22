#!/usr/bin/env python3
"""Export unshaded layers for a 3-D (Blender) render: flat habitat albedo, heightmaps, water/groves/roads masks."""
import os, sys, json, numpy as np, geopandas as gpd, rasterio, warnings
warnings.filterwarnings('ignore')
from rasterio.transform import from_origin
from rasterio.features import rasterize
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
sys.path.insert(0, os.path.dirname(__file__)); import terrain
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'; D=ROOT+'data/'; OUT=ROOT+'output/blender/'; os.makedirs(OUT,exist_ok=True)
fr=json.load(open(D+'proc/frame.json')); X0,X1,Y0,Y1=fr['x0'],fr['x1'],fr['y0'],fr['y1']
dem=np.load(D+'proc/dem.npy'); veg=np.load(D+'proc/veg.npy'); H,W=dem.shape; RES=30.0
z=np.nan_to_num(dem,nan=60).astype(np.float32)
# 1. flat albedo (no hillshade, no ambient occlusion), native 30 m and 2x
alb,_=terrain.render_veg(dem,veg,RES,shaded=False); a8=(alb*255+.5).astype(np.uint8)
Image.fromarray(a8).save(OUT+f'albedo_unshaded_{W}x{H}.png')
Image.fromarray(a8).resize((W*2,H*2),Image.LANCZOS).save(OUT+f'albedo_unshaded_{W*2}x{H*2}.png')
# 2. heightmaps: georeferenced float32 GeoTIFF (metres) + 16-bit PNG normalised to [zmin,zmax]
tf=from_origin(X0,Y1,RES,RES)
with rasterio.open(OUT+'heightmap_metres.tif','w',driver='GTiff',height=H,width=W,count=1,dtype='float32',crs='EPSG:32611',transform=tf,compress='deflate') as d: d.write(z,1)
zmin,zmax=float(z.min()),float(z.max())
Image.fromarray(np.round((z-zmin)/(zmax-zmin)*65535).astype(np.uint16)).save(OUT+f'heightmap_16bit_{W}x{H}.png')
# 3. masks at 2x (15 m): water, groves, roads
W2,H2=W*2,H*2; tf2=from_origin(X0,Y1,RES/2,RES/2)
def rast(geoms,w=None):
    sh=[(g,1) for g in geoms if g is not None and not g.is_empty]
    return rasterize(sh,out_shape=(H2,W2),transform=tf2,fill=0,dtype='uint8')
fl=gpd.read_file(D+'proc/flow.gpkg'); wb=gpd.read_file(D+'proc/water.gpkg')
fl=fl[fl.ftype.isin([460,558])&~fl.gnis_name.fillna('').str.contains('Ditch|Canal|Drain|Lateral|Flume|Aqueduct')]
rv=rast(list(fl[fl.gnis_name.notna()|(fl.lengthkm>0.8)].geometry.buffer(18)))
lk=rast(list(wb[(wb.areasqkm>0.04)&wb.ftype.isin([390,436])].geometry))
Image.fromarray(((rv|lk)*255).astype(np.uint8)).save(OUT+f'mask_water_{W2}x{H2}.png')
Image.fromarray(lk*255).save(OUT+f'mask_lakes_{W2}x{H2}.png')
g=gpd.read_file(D+'proc/groves.gpkg'); Image.fromarray(rast(list(g.geometry.buffer(0)))*255).save(OUT+f'mask_groves_{W2}x{H2}.png')
ro=gpd.read_file(D+'roads.gpkg'); ro=ro[ro.cls.isin(['state','park','forest'])]
Image.fromarray(rast(list(ro.geometry.buffer(14)))*255).save(OUT+f'mask_roads_{W2}x{H2}.png')
# 4. vector layers (UTM 11N) for placing labels/objects
g[['Grove_Name','Acres','geometry']].to_file(OUT+'groves_utm11n.geojson',driver='GeoJSON')
fl[fl.gnis_name.notna()][['gnis_name','geometry']].to_file(OUT+'rivers_utm11n.geojson',driver='GeoJSON')
meta=dict(crs='EPSG:32611 (WGS84 / UTM 11N)',extent_m=dict(x0=X0,x1=X1,y0=Y0,y1=Y1),width_m=X1-X0,height_m=Y1-Y0,
  heightmap=dict(pixels=[W,H],metres_per_pixel=RES,elev_min_m=zmin,elev_max_m=zmax,png16_decode='metres = zmin + v/65535*(zmax-zmin)',nodata_filled_with_m=60,source='SRTM 1 arc-second (+-20 m)'),
  albedo='Flat habitat colour (CALVEG broad classes), no lighting baked in. 2x file is a Lanczos upsample of the 30 m native.',
  masks='Binary PNGs at 15 m/pixel (2x), same extent as the albedo; white = feature.')
json.dump(meta,open(OUT+'metadata.json','w'),indent=2); print('done',zmin,zmax,W,H)
