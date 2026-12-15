import glob, gzip, warnings, numpy as np, pandas as pd, geopandas as gpd, rasterio, pyogrio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from shapely.geometry import box, Point
warnings.filterwarnings('ignore')
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
CRS='EPSG:32611'
# --- map frame (UTM 11N), centered on the southern-Sierra groves ---
c=gpd.GeoSeries([Point(-118.765,36.45)],crs=4326).to_crs(CRS).iloc[0]
W,H=72500,135700
x0,x1,y0,y1=c.x-W/2,c.x+W/2,c.y-H/2,c.y+H/2
pd.Series(dict(x0=x0,x1=x1,y0=y0,y1=y1)).to_json(D+'proc/frame.json')
# --- DEM mosaic ---
srcs=[rasterio.open(f) for f in sorted(glob.glob(D+'dem/*.hgt'))]
mos,tr=merge(srcs,nodata=-32768)
res=30.0
nx,ny=int((x1-x0)/res),int((y1-y0)/res)
dst=np.full((ny,nx),-9999,np.float32)
reproject(mos[0].astype(np.float32),dst,src_transform=tr,src_crs='EPSG:4326',src_nodata=-32768,
          dst_transform=from_origin(x0,y1,res,res),dst_crs=CRS,dst_nodata=-9999,resampling=Resampling.cubic)
print('void px',(dst==-9999).sum(),'min/max',dst[dst>-9999].min(),dst.max())
dst[dst==-9999]=np.nan
np.save(D+'proc/dem.npy',dst)
# --- groves ---
g=gpd.read_file(D+'groves.geojson').to_crs(CRS)
g=g[g.geometry.centroid.y > gpd.GeoSeries([Point(-118.6,35.8)],crs=4326).to_crs(CRS).iloc[0].y]
fr=box(x0,y0,x1,y1)
g=g[g.geometry.centroid.within(fr)&(g.geometry.centroid.to_crs(4326).y<37.1)].copy()
# elevation stats from DEM
tf=from_origin(x0,y1,res,res)
from rasterio.features import rasterize
rows=[]
for i,r in g.iterrows():
    m=rasterize([(r.geometry,1)],out_shape=dst.shape,transform=tf,all_touched=True).astype(bool)
    v=dst[m]; v=v[~np.isnan(v)]
    rows.append(dict(i=i,emin=v.min(),emax=v.max(),emean=v.mean(),emed=np.median(v),p10=np.percentile(v,10),p90=np.percentile(v,90),npx=len(v)))
s=pd.DataFrame(rows).set_index('i'); g=g.join(s)
g['Acres']=g['Acres'].astype(float)
g.to_file(D+'proc/groves.gpkg',driver='GPKG')
print(len(g),'groves; total acres',g.Acres.sum().round(1))
print(g[['Grove_Name','Acres','emin','emean','emax']].sort_values('Acres',ascending=False).head(12))
# --- GNIS ---
n=pd.read_csv(glob.glob(D+'gnis/x/Text/*.txt')[0],sep='|',dtype=str,encoding='utf-8-sig')
n['lat']=n.prim_lat_dec.astype(float); n['lon']=n.prim_long_dec.astype(float)
ng=gpd.GeoDataFrame(n,geometry=gpd.points_from_xy(n.lon,n.lat),crs=4326).to_crs(CRS)
ng=ng[ng.within(fr)]
ng.to_file(D+'proc/gnis.gpkg',driver='GPKG'); print('gnis in frame',len(ng))
# --- NHD ---
gdb=glob.glob(D+'nhd/x/*.gdb')[0]
bb=tuple(gpd.GeoSeries([fr],crs=CRS).to_crs(4326).total_bounds)
fl=pyogrio.read_dataframe(gdb,layer='NHDFlowline',bbox=bb)
va=pyogrio.read_dataframe(gdb,layer='NHDFlowlineVAA')[['permanent_identifier','streamorder','arbolatesumkm','levelpathid','hydroseq']]
fl=fl.merge(va,on='permanent_identifier',how='left').to_crs(CRS)
fl=fl[fl.geometry.notna()]; fl['geometry']=fl.geometry.force_2d() if hasattr(fl.geometry,'force_2d') else fl.geometry
fl=fl[['gnis_name','ftype','fcode','lengthkm','streamorder','arbolatesumkm','levelpathid','hydroseq','geometry']]
fl.to_file(D+'proc/flow.gpkg',driver='GPKG'); print('flowlines',len(fl))
wb=pyogrio.read_dataframe(gdb,layer='NHDWaterbody',bbox=bb).to_crs(CRS)
wb=wb[['gnis_name','ftype','areasqkm','geometry']]; wb.to_file(D+'proc/water.gpkg',driver='GPKG'); print('waterbodies',len(wb))
