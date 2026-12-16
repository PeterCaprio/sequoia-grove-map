"""USFS RAVG post-fire basal-area change (annual national mosaics, 30 m, BA-7 classes) -> share of each grove's area in class 7 (75-100 % basal-area loss).
Rasters come from data.fs.usda.gov/geodata/rastergateway/ravg/ravg_<year>_ba7.tif (not committed). Output: data/fire_severity.json."""
import os, sys, json, rasterio, numpy as np, geopandas as gpd
from rasterio import features
from rasterio.windows import from_bounds
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', 'data') + '/'
RAV = sys.argv[1] if len(sys.argv) > 1 else '/home/user/sequoia_map/data/ravg/'
g = gpd.read_file(D + 'proc/groves.gpkg').to_crs(5070)
out = []
for y in range(2012, 2025):
    r = rasterio.open(f'{RAV}ravg_{y}_ba7.tif')
    w = from_bounds(*g.total_bounds, r.transform).round_offsets().round_lengths()
    a = r.read(1, window=w); tr = r.window_transform(w)
    for _, row in g.iterrows():
        m = features.rasterize([row.geometry], out_shape=a.shape, transform=tr, all_touched=True).astype(bool)
        if not m.any(): continue
        f7 = float((a[m] == 7).mean())
        if f7 >= 0.10: out.append({'name': row.Grove_Name.strip(), 'year': y, 'pct_class7': round(100 * f7), 'acres': float(row.Acres)})
json.dump(out, open(D + 'fire_severity.json', 'w'), indent=1)
for o in sorted(out, key=lambda o: -o['pct_class7']): print(o)
