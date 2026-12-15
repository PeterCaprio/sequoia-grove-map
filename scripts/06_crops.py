"""California DWR Statewide Crop Mapping (2023, final): field polygons -> data/crops.gpkg (UTM 11N, clipped to the map frame, class + id only)."""
import os, sys, json, warnings, geopandas as gpd, pyogrio
from shapely.geometry import box
warnings.filterwarnings('ignore')
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data') + '/'
SHP = sys.argv[1] if len(sys.argv) > 1 else D + 'crops/i15_Crop_Mapping_Final_2023.shp'     # raw download (not committed)
fr = json.load(open(D + 'proc/frame.json'))
b = box(fr['x0'] - 2000, fr['y0'] - 2000, fr['x1'] + 2000, fr['y1'] + 2000)
crs = pyogrio.read_info(SHP)['crs']
bb = tuple(gpd.GeoSeries([b], crs='EPSG:32611').to_crs(crs).total_bounds)
d = gpd.read_file(SHP, bbox=bb, columns=['UniqueID', 'CLASS2', 'MAIN_CROP', 'ACRES']).to_crs('EPSG:32611')
d = d[~d.CLASS2.isin(['U', 'UL', 'UV', 'UR', 'UC', 'UI'])]
d['geometry'] = d.geometry.simplify(6)
d = d[~d.geometry.is_empty].rename(columns={'CLASS2': 'cls'})
d[['UniqueID', 'cls', 'MAIN_CROP', 'geometry']].to_file(D + 'crops.gpkg', driver='GPKG')
print(len(d), d.cls.value_counts().to_dict())
