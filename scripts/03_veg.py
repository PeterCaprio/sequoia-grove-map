"""Group CALVEG regional dominance types into broad habitat assemblages and rasterize to the DEM grid."""
import json, warnings, numpy as np, geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import from_origin
warnings.filterwarnings('ignore')
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
fr=json.load(open(D+'proc/frame.json')); dem=np.load(D+'proc/dem.npy')
tf=from_origin(fr['x0'],fr['y1'],30,30)
dom=json.load(open(D+'veg/dom.json'))
GROUPS=[  # (id, label, codes)
 (1,'Giant sequoia–mixed conifer', ['MB']),
 (2,'Sierran mixed conifer & pine forest', ['MF','MP','WF','PP','WW','DF']),
 (3,'Red fir, Jeffrey & lodgepole pine', ['RF','JP','LP','EP']),
 (4,'Subalpine conifer', ['SA','WB','FP','PL']),
 (5,'Montane hardwood (oak) forest', ['QC','QK','QW','NX','QX','QQ','KQ']),
 (6,'Blue oak–foothill pine woodland', ['QD','PD']),
 (7,'Chaparral & montane shrub', ['CX','CQ','CS','CG','CW','CY','CM','CA','SQ','CN','BB','SB','WL']),
 (8,'Sagebrush, pinyon–juniper & desert scrub', ['BS','TV','BL','TR','BQ','BX','BZ','NQ','DA','PJ','WJ','BM','WM']),
 (9,'Grassland & herbaceous', ['HG','HM']),
 (10,'Meadow & alpine herbaceous', ['HJ','AC','AX']),
 (11,'Barren rock & talus', ['BA']),
 (12,'Snow & ice', ['SN']),
 (13,'Urban / developed', ['IB']),
 (14,'Water', ['W2','WA','W3']),
]
import re
GROUPS.append((15,'Agriculture & orchards',[]))
code2g={c:gid for gid,_,cs in GROUPS for c in cs}
RULES=[(1,r'Giant Sequoia|Big Tree'),(12,r'Snow|Ice'),(11,r'Barren|Rock|Talus|Bare'),(15,r'Orchard|Tilled|Vineyard|Crop|Pasture|Rice|Agricult|Hay|Grain|Row'),
 (13,r'Urban|Developed|Cultural|Pavement|Bare Soil'),(14,r'Water|Lake|Pond|Reservoir|River/|Stream|Canal'),
 (10,r'Meadow|Alpine|Tule|Cattail'),(9,r'Grass|Forb|Herb'),(4,r'Subalpine|Whitebark|Foxtail|Limber|Mountain Hemlock'),
 (3,r'Red Fir|Jeffrey|Lodgepole|Eastside Pine'),(6,r'Blue Oak|Gray Pine|Valley Oak|Foothill'),
 (7,r'Chaparral|Manzanita|Ceanothus|Scrub Oak|Chamise|Buckwheat|Bitterbrush|Whitethorn|Deerbrush|Shrub|Chinquapin|Huckleberry|Brewer Oak|Redshank|Coyote'),
 (8,r'Sage|Desert|Juniper|Pinyon|Blackbush|Rabbitbrush|Saltbush|Joshua|Mahogany|Mixed Scrub|Greasewood|Hopsage'),
 (2,r'Mixed Conifer|Pine|Fir|Cedar|Douglas|Hemlock|Spruce|Cypress|Conifer|Redwood'),
 (5,r'Oak|Hardwood|Aspen|Alder|Maple|Cottonwood|Willow|Buckeye|Riparian|Madrone|Bay|Sycamore|Ash|Walnut|Dogwood')]
for c,nm in dom.items():
    if c in code2g: continue
    for gid,pat in RULES:
        if re.search(pat,nm,re.I): code2g[c]=gid; break
v=gpd.read_file(D+'proc/veg_raw.gpkg')
v['gid']=v.REGIONAL_DOMINANCE_TYPE.map(code2g).fillna(0).astype(int)
unk=v[v.gid==0].groupby('REGIONAL_DOMINANCE_TYPE',dropna=False).geometry.apply(lambda s:s.area.sum()/4046.86).sort_values(ascending=False)
print('unmapped codes (acres):'); print({c:(round(a),dom.get(c)) for c,a in unk.head(15).items()})
ras=rasterize([(g,i) for g,i in zip(v.geometry,v.gid) if i>0],out_shape=dem.shape,transform=tf,fill=0,dtype='uint8')
cv=gpd.read_file(D+'proc/veg_cv.gpkg'); cv['gid']=cv.REGIONAL_DOMINANCE_TYPE.map(code2g).fillna(0).astype(int)
r2=rasterize([(g,i) for g,i in zip(cv.geometry,cv.gid) if i>0],out_shape=dem.shape,transform=tf,fill=0,dtype='uint8')
ras=np.where(ras==0,r2,ras).astype('uint8')
np.save(D+'proc/veg.npy',ras)
json.dump([(g,l) for g,l,_ in GROUPS],open(D+'proc/veg_groups.json','w'))
tot=ras.size
print('unmapped px %.1f%%'%(100*(ras==0).sum()/tot))
for gid,lab,_ in GROUPS: print(gid,lab,'%.1f%%'%(100*(ras==gid).sum()/tot))
from pyproj import Transformer
t=Transformer.from_crs(4326,32611,always_xy=True)
for nm,lon,lat in [("Homers Nose",-118.7389,36.3847),("Moro Rock",-118.7649,36.5442),("Giant Forest",-118.77,36.565),("Dome Rock",-118.531,36.067),("Three Rivers",-118.90,36.44),("Redwood Mt",-118.93,36.70)]:
    x,y=t.transform(lon,lat); r=int((fr['y1']-y)/30); c=int((x-fr['x0'])/30)
    print(nm,[GROUPS[ras[r+dr,c+dc]-1][1] if ras[r+dr,c+dc] else None for dr,dc in [(0,0),(-3,0),(3,0),(0,3),(0,-3)]])
