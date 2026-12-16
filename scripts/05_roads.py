"""Roads for the map: Caltrans state routes, NPS park roads (SEKI) and paved USFS arterial/collector roads -> data/roads.gpkg (UTM 11N, clipped to the map frame)."""
import os, sys, json, warnings, geopandas as gpd, pandas as pd
from shapely.geometry import box
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', 'data') + '/'
RAW = sys.argv[1] if len(sys.argv) > 1 else D + 'roads/'          # raw downloads (not committed)
CRS = 'EPSG:32611'
fr = json.load(open(D + 'proc/frame.json')); clip = box(fr['x0'] - 3000, fr['y0'] - 3000, fr['x1'] + 3000, fr['y1'] + 3000)
rows = []
def add(gdf, cls, name):
    gdf = gdf.to_crs(CRS); gdf['geometry'] = gdf.geometry.intersection(clip)
    gdf = gdf[~gdf.geometry.is_empty]
    for nm, grp in gdf.groupby(name):
        g = unary_union(list(grp.geometry)).simplify(25)
        if not g.is_empty: rows.append(dict(cls=cls, name=nm, geometry=g))
# state routes (Caltrans SHN odometer)
shn = gpd.read_file(RAW + 'shn.geojson'); shn['rt'] = 'CA ' + shn.RouteNum.str.lstrip('0')
add(shn, 'state', 'rt')
# park roads (NPS Sequoia & Kings Canyon): primary / secondary named roads, excluding the state-route duplicates
seki = gpd.read_file(RAW + 'seki_roads.geojson'); seki = seki[seki.RDCLASS.isin(['Primary', 'Secondary']) & seki.RDNAME.notna()]
seki['nm'] = seki.RDNAME.replace({'Hwy 180': 'CA 180', 'Hwy 198': 'CA 198', 'Mineral King Rd': 'Mineral King Road', 'North Fork Dr': 'North Fork Drive', 'South Fork Dr': 'South Fork Drive'})
add(seki, 'park', 'nm')
# paved Forest Service arterial / collector roads
fs = gpd.read_file(RAW + 'usfs_roads.geojson')
fs = fs[fs.functional_class.fillna('').str[0].isin(['A', 'C']) & fs.surface_type.fillna('').str.split(' ').str[0].isin(['BST', 'AC', 'P', 'PCC']) & fs.name.notna()]
fs['nm'] = fs.name.str.title()
add(fs, 'forest', 'nm')
# fainter context roads where they meet sequoia country: county collectors/arterials (Caltrans CRS functional class 3-6) and every other
# National Forest System road, within reach of the groves or the monument
gv = gpd.read_file(D + 'proc/groves.gpkg').to_crs(CRS).geometry.union_all()
mon = gpd.read_file(D + 'ctx/onda.geojson').to_crs(CRS).geometry.union_all()
near_c = unary_union([gv.buffer(12000), mon]); near_f = gv.buffer(4000)
cty = gpd.read_file(RAW + 'crs_fc.geojson'); cty = cty[~cty.RouteID.str.startswith('SHS_') & ~cty.RouteID.str.contains('UNNAMED')]
cty['nm'] = cty.RouteID.str.replace(r'^[A-Z]+_[A-Z]+_', '', regex=True).str.replace(r'_[PS]$', '', regex=True).str.title()
cty = cty.to_crs(CRS); cty = cty[cty.geometry.intersects(near_c)]
add(cty, 'county', 'nm')
fa = gpd.read_file(RAW + 'usfs_roads.geojson').to_crs(CRS)
fa = fa[fa.geometry.intersects(near_f)].copy(); fa['nm'] = fa.name.fillna('').str.title()
add(fa, 'local', 'nm')
out = gpd.GeoDataFrame(rows, crs=CRS)
out.to_file(D + 'roads.gpkg', driver='GPKG')
print(out.groupby('cls').size(), out.geometry.length.sum() / 1000, 'km')
