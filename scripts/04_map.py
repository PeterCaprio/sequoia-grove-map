#!/usr/bin/env python3
"""Giant Sequoia Groves of the Southern Sierra Nevada -- western-slope wall-art map (v2).
Usage:  python3 04_map.py [dpi] [outfile]
"""
import sys, json, glob, warnings, os, textwrap
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, Circle, Polygon as MPoly
from matplotlib.textpath import TextPath
from shapely.geometry import box, Point, LineString
from shapely.ops import linemerge, unary_union
from scipy.ndimage import gaussian_filter, gaussian_filter1d
sys.path.insert(0, os.path.dirname(__file__))
import terrain

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
D = ROOT + 'data/'
DPI = int(sys.argv[1]) if len(sys.argv) > 1 else 60
OUT = sys.argv[2] if len(sys.argv) > 2 else ROOT + f'output/preview_{DPI}.png'
CRS = 'EPSG:32611'
M2FT = 3.28084

PAPER = '#F3ECD9'; INK = '#2E2A22'; INK2 = '#5A5242'; RUST = '#8E3B1E'; RUST_D = '#5E2410'
WATER_D = '#4F7C8F'; WATER_T = '#3F6E82'; HALO = '#F7F2E4'

FD = ROOT + 'fonts/static/'
def FP(name, size): return FontProperties(fname=FD + name + '.ttf', size=size)
CORM = lambda w, s: FP('Cormorant-' + w, s)
CORMI = lambda w, s: FP('Cormorant-Italic-' + w, s)
CINZ = lambda w, s: FP('Cinzel-' + w, s)
PLAY = lambda s: FP('Playfair-Bold', s)
def spaced(t, sp=' '): return sp.join(list(t))
def halo(w=2.2, c=HALO, a=0.9): return [pe.withStroke(linewidth=w, foreground=c, alpha=a)]

# ------------------------------------------------------------------ frame
fr = json.load(open(D + 'proc/frame.json'))
X0, X1, Y0, Y1 = fr['x0'], fr['x1'], fr['y0'], fr['y1']
W_M, H_M = X1 - X0, Y1 - Y0
dem = np.load(D + 'proc/dem.npy'); veg = np.load(D + 'proc/veg.npy'); RES = 30.0
FRAME = box(X0, Y0, X1, Y1)
from pyproj import Transformer
T_FWD = Transformer.from_crs(4326, CRS, always_xy=True)
def ll2xy(lon, lat): return T_FWD.transform(lon, lat)
def inframe(x, y, m=1200): return X0 + m < x < X1 - m and Y0 + m < y < Y1 - m

P22 = os.environ.get('PROFILE') == '22x28'                  # 22 x 28 in sheet: same map extent, slimmer right column
if P22:
    PW, PH = 22.0, 28.0; TK = 0.78; FS = 0.8
    MH = 22.7; MW = MH * W_M / H_M; MX = 0.95; MTOP = PH - 3.75; MY = MTOP - MH
    INCH_M = W_M / MW
    RX = MX + MW + 0.5; RR = PW - 0.95
else:
    PW, PH = 24.0, 36.0; TK = 1.0; FS = 1.0
    MH = 28.2; MW = MH * W_M / H_M
    MX = 1.25; MTOP = 31.4; MY = MTOP - MH
    INCH_M = W_M / MW
    RX = MX + MW + 0.62; RR = PW - 0.95          # right column x-range
RW = RR - RX

# ------------------------------------------------------------------ groves
g = gpd.read_file(D + 'proc/groves.gpkg')
hu8 = gpd.read_file(D + 'proc/hu8.gpkg')
j = gpd.sjoin(g.assign(geometry=g.geometry.representative_point()), hu8[['name', 'geometry']], how='left')
g['hu8'] = j['name'].values
BASIN = {'Upper King': 'Kings River', 'Upper Kaweah': 'Kaweah River', 'Upper Tule': 'Tule River',
         'Upper Kern': 'Kern River & Deer Creek', 'Upper Deer-Upper White': 'Kern River & Deer Creek'}
g['basin'] = g.hu8.map(BASIN)
ORDER = ['Kings River', 'Kaweah River', 'Tule River', 'Kern River & Deer Creek']
g['Name'] = g.Grove_Name.str.strip()
g['is_tree'] = g.Name.str.contains(r'\bTree$', regex=True)
g['pt'] = g.geometry.representative_point()
g['cy'] = g.pt.apply(lambda p: p.y)
g['bo'] = g.basin.map({b: i for i, b in enumerate(ORDER)})
trees = g[g.is_tree].sort_values('cy', ascending=False).reset_index(drop=True)
g = g[~g.is_tree].sort_values(['bo', 'cy'], ascending=[True, False]).reset_index(drop=True)
g['num'] = np.arange(1, len(g) + 1)
g['emean_ft'] = g.emean * M2FT; trees['emean_ft'] = trees.emean * M2FT
NGR, NTR = len(g), len(trees)
TOTAL_AC = g.Acres.sum()
print(NGR, 'groves', NTR, 'trees', round(TOTAL_AC, 1), 'acres')

# ------------------------------------------------------------------ terrain (habitat-shaded)
rgb, hs = terrain.render_veg(dem, veg, RES)
print('terrain rendered')

flow = gpd.read_file(D + 'proc/flow.gpkg'); water = gpd.read_file(D + 'proc/water.gpkg'); gn = gpd.read_file(D + 'proc/gnis.gpkg')
nps = gpd.read_file(D + 'ctx/nps.geojson').to_crs(CRS); mon = gpd.read_file(D + 'ctx/onda.geojson').to_crs(CRS)
wild = gpd.read_file(D + 'ctx/wild.geojson').to_crs(CRS); ca = gpd.read_file(D + 'ctx/ca.geojson').to_crs(4326)

# ------------------------------------------------------------------ figure
fig = plt.figure(figsize=(PW, PH), dpi=DPI, facecolor=PAPER)
rng = np.random.default_rng(3)
gr = gaussian_filter(rng.normal(0, 1, (int(PH * 40), int(PW * 40))), 1.2)
axg = fig.add_axes([0, 0, 1, 1]); axg.axis('off')
axg.imshow(gr, cmap='gray', extent=(0, 1, 0, 1), aspect='auto', alpha=0.045, vmin=-1.5, vmax=1.5, zorder=0)
ov = fig.add_axes([0, 0, 1, 1], facecolor='none'); ov.set_xlim(0, PW); ov.set_ylim(0, PH); ov.axis('off'); ov.set_zorder(20)
ax = fig.add_axes([MX / PW, MY / PH, MW / PW, MH / PH]); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_zorder(5)
ax.set_xticks([]); ax.set_yticks([])
for s_ in ax.spines.values(): s_.set_visible(False)
ax.imshow(rgb, extent=(X0, X1, Y0, Y1), origin='upper', interpolation='lanczos', zorder=0)

zc = gaussian_filter(np.nan_to_num(dem, nan=60), 2.0)[::4, ::4]
xs = X0 + (np.arange(zc.shape[1]) * 4 + 2) * RES; ys = Y1 - (np.arange(zc.shape[0]) * 4 + 2) * RES
ax.contour(xs, ys, zc, levels=np.arange(250, 4500, 250), colors='#3E3020', linewidths=0.2, alpha=0.13, zorder=1)
ax.contour(xs, ys, zc, levels=np.arange(500, 4500, 1000), colors='#3E3020', linewidths=0.42, alpha=0.24, zorder=1)

def draw_poly_edges(gdf, color, lw, ls, z=2, alpha=0.9):
    for geom in gdf.geometry:
        for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
            xy = np.array(p.exterior.coords)
            ax.plot(xy[:, 0], xy[:, 1], color=color, lw=lw, ls=ls, alpha=alpha, zorder=z, solid_joinstyle='round')
draw_poly_edges(nps, '#243A22', 1.7, (0, (6, 2.2, 1.2, 2.2)), z=2.5)
draw_poly_edges(mon, '#6E4420', 1.35, (0, (3.2, 2.0)), z=2.4)
wild_s = wild[wild.wildernessname.isin(['John Muir Wilderness', 'Golden Trout Wilderness', 'Dinkey Lakes Wilderness', 'Jennie Lakes Wilderness',
                                        'Monarch Wilderness', 'South Sierra Wilderness', 'Domeland Wilderness', 'Kaiser Wilderness'])]
draw_poly_edges(wild_s, '#38482F', 0.9, (0, (1.0, 2.2)), z=2.3, alpha=0.95)

# --- water
fl = flow[(flow.ftype.isin([460, 558]))].copy(); fl['nm'] = fl.gnis_name.fillna('')
T1 = ['Kings River', 'Kaweah River', 'Tule River', 'Kern River']
T2 = ['North Fork Kings River', 'Middle Fork Kings River', 'South Fork Kings River', 'Marble Fork Kaweah River', 'Middle Fork Kaweah River',
      'East Fork Kaweah River', 'North Fork Kaweah River', 'South Fork Kaweah River', 'South Fork Tule River', 'North Fork Tule River',
      'North Fork Middle Fork Tule River', 'Dinkey Creek', 'Little Kern River', 'South Fork Kern River', 'Kern-Kaweah River', 'Deer Creek',
      'White River', 'Bubbs Creek', 'Roaring River', 'Mill Creek', 'South Branch Tule River', 'North Branch Tule River',
      'South Fork Middle Fork Tule River', 'Rancheria Creek', 'Big Creek']
fl['tier'] = np.where(fl.nm.isin(T1), 1, np.where(fl.nm.isin(T2), 2, 3))
fl = fl[(fl.tier < 3) | (((fl.fcode == 46006) | (fl.nm != '')) & (fl.lengthkm > 0.8))]
fl = fl[~fl.nm.str.contains('Ditch|Canal|Slough|Wasteway|Drain|Lateral|Flume|Aqueduct', regex=True)]
for t, lw, a in [(3, 0.28, 0.62), (2, 0.8, 0.95), (1, 1.3, 1.0)]:
    for geom in fl[fl.tier == t].geometry:
        for ln in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
            xy = np.array(ln.coords)
            ax.plot(xy[:, 0], xy[:, 1], color='#46778B' if t == 1 else WATER_D, lw=lw, alpha=a, zorder=3, solid_capstyle='round')
wb = water[(water.areasqkm > 0.04) & (water.ftype.isin([390, 436]))]
for geom in wb.geometry:
    for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        ax.add_patch(MPoly(np.array(p.exterior.coords)[:, :2], closed=True, fc='#8FB4C1', ec='#4F7C8F', lw=0.5, zorder=3.2))

# --- farmland: DWR 2023 field polygons coloured like the valley from orbit (greens for crops and orchards, browns for bare and fallow ground)
from matplotlib.collections import PolyCollection
crops = gpd.read_file(D + 'crops.gpkg')
CROP_PAL = {   # class -> list of (colour, weight)
    'C':  [('#55713C', .45), ('#4A6636', .3), ('#628044', .25)],                       # citrus & subtropical: dark evergreen
    'D':  [('#7D9A50', .35), ('#8DA85C', .25), ('#6F8D48', .2), ('#A2A872', .2)],      # deciduous orchards & nuts
    'V':  [('#8E9B5A', .4), ('#A1A064', .3), ('#B2A874', .3)],                         # vineyards
    'G':  [('#C8B46F', .4), ('#D6C688', .25), ('#A9B263', .2), ('#BFA866', .15)],      # grain & hay
    'F':  [('#8FAD58', .3), ('#B09B6E', .25), ('#C2AE7C', .2), ('#7C9E4F', .25)],      # field crops
    'P':  [('#9DB46A', .5), ('#8FA95F', .3), ('#B3BE80', .2)],                         # pasture
    'T':  [('#86A950', .4), ('#9CB466', .3), ('#B09B6E', .3)],                         # truck, nursery & berry
    'I':  [('#A88F69', .4), ('#B7A07A', .35), ('#9A8560', .25)],                       # idle: bare ground
    'X':  [('#B39C76', .5), ('#A58E69', .3), ('#C2AE8A', .2)],                         # unclassified fallow
    'YP': [('#A8A072', .4), ('#B7AD84', .3), ('#9BA568', .3)],                         # young orchards: bare soil between rows
}
rng_c = np.random.default_rng(23)
fc_, ec_, polys_ = [], [], []
for cls_, geom in zip(crops.cls, crops.geometry):
    pal = CROP_PAL.get(cls_)
    if pal is None: continue
    cols, wts = zip(*pal); c0 = np.array(_hex(cols[rng_c.choice(len(cols), p=np.array(wts) / sum(wts))])) if False else None
    cc = cols[rng_c.choice(len(cols), p=np.array(wts) / sum(wts))]
    rgb_ = np.array([int(cc[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0 * (1 + rng_c.normal(0, 0.035))
    for pg in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        polys_.append(np.array(pg.exterior.coords)[:, :2]); fc_.append(np.clip(rgb_, 0, 1))
        ec_.append(np.clip(rgb_ * 0.86, 0, 1))
ax.add_collection(PolyCollection(polys_, facecolors=fc_, edgecolors=ec_, linewidths=0.25, alpha=0.9, zorder=0.6))

# --- roads (state routes, park roads, paved Forest Service roads)
roads = gpd.read_file(D + 'roads.gpkg')
if not P22: roads = roads[~roads.cls.isin(['county', 'local'])]      # fainter county / forest context roads are on the 22 x 28 edition
ROAD_COL = '#6A5640'
for cls, lw, a, casing in (('local', 0.4, 0.5, 0.0), ('county', 0.8, 0.82, 0.6), ('forest', 0.45, 0.75, 0.0), ('park', 0.95, 0.95, 1.0), ('state', 1.15, 1.0, 1.0)):
    for geom in roads[roads.cls == cls].geometry:
        for ln in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
            xy = np.array(ln.coords)
            if casing: ax.plot(xy[:, 0], xy[:, 1], color=HALO, lw=lw + 1.3, alpha=0.7, zorder=3.4, solid_capstyle='round')
            ax.plot(xy[:, 0], xy[:, 1], color=ROAD_COL, lw=lw, alpha=a, zorder=3.5, solid_capstyle='round')

# ------------------------------------------------------------------ groves & trees on map
def draw_grove(r):
    geoms = r.geometry.geoms if r.geometry.geom_type.startswith('Multi') else [r.geometry]
    for p in geoms:
        poly = np.array(p.exterior.coords)
        ax.add_patch(MPoly(poly, closed=True, fc=RUST, ec=HALO, lw=1.7, zorder=6, joinstyle='round'))
        ax.add_patch(MPoly(poly, closed=True, fc=RUST, ec=RUST_D, lw=0.35, zorder=6.1, joinstyle='round'))
for _, r in g.iterrows(): draw_grove(r)
for _, r in g.iterrows():
    if r.Acres < 12:
        ax.add_patch(Circle((r.pt.x, r.pt.y), 300, fc='none', ec=RUST, lw=0.9, zorder=5.9, alpha=0.9))
for _, r in trees.iterrows():
    ax.plot(r.pt.x, r.pt.y, marker='D', ms=7.2, mfc=RUST, mec=HALO, mew=1.2, zorder=9)
    ax.plot(r.pt.x, r.pt.y, marker='D', ms=7.2, mfc='none', mec=RUST_D, mew=0.5, zorder=9.1)

# ------------------------------------------------------------------ label helpers
fig.canvas.draw()
REN = fig.canvas.get_renderer()
placed = []
PXS = DPI / 100.0                       # pixel constants below are tuned at 100 dpi
def bb_of(t, pad=1.5):
    pad = pad * PXS
    b = t.get_window_extent(REN); return (b.x0 - pad, b.y0 - pad, b.x1 + pad, b.y1 + pad)
def hit(b):
    for q in placed:
        if not (b[2] < q[0] or b[0] > q[2] or b[3] < q[1] or b[1] > q[3]): return True
    return False
def in_map(b):
    p0 = ax.transData.transform((X0, Y0)); p1 = ax.transData.transform((X1, Y1)); m = 6 * PXS
    return b[0] > p0[0] + m and b[2] < p1[0] - m and b[1] > p0[1] + m and b[3] < p1[1] - m
def inch2d(di): return di * INCH_M
from shapely.prepared import prep as _prep
GROVE_PREP = _prep(unary_union([gg.buffer(180) for gg in (list(g.geometry) + list(trees.geometry))]))
def on_grove(b):
    inv = ax.transData.inverted(); (xa, ya), (xb, yb) = inv.transform((b[0], b[1])), inv.transform((b[2], b[3]))
    return GROVE_PREP.intersects(box(min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)))
DEFC = [(0.09, 0.0, 'left', 'center'), (-0.09, 0.0, 'right', 'center'), (0.0, 0.1, 'center', 'bottom'), (0.0, -0.1, 'center', 'top'),
        (0.09, 0.09, 'left', 'bottom'), (-0.09, 0.09, 'right', 'bottom'), (0.09, -0.09, 'left', 'top'), (-0.09, -0.09, 'right', 'top'),
        (0.2, 0.0, 'left', 'center'), (-0.2, 0.0, 'right', 'center'), (0.0, 0.2, 'center', 'bottom'), (0.0, -0.2, 'center', 'top')]
def put(x, y, s, font, color=INK, cands=None, halo_w=2.4, z=12, ha='left', va='center', force=False, **kw):
    if not inframe(x, y, 300): return None
    cands = cands or DEFC; first = None
    for dx, dy, h, v in cands:
        t = ax.text(x + inch2d(dx), y + inch2d(dy), s, fontproperties=font, color=color, ha=h, va=v, zorder=z, path_effects=halo(halo_w), clip_on=False, **kw)
        b = bb_of(t)
        if in_map(b) and not hit(b) and not on_grove(b): placed.append(b); return t
        t.remove()
        if first is None: first = (dx, dy, h, v)
    if force:
        dx, dy, h, v = first
        t = ax.text(x + inch2d(dx), y + inch2d(dy), s, fontproperties=font, color=color, ha=h, va=v, zorder=z, path_effects=halo(halo_w), clip_on=False, **kw)
        if in_map(bb_of(t)): placed.append(bb_of(t)); return t
        t.remove()
    return None
def reserve(x, y, r_in):
    p = ax.transData.transform((x, y)); r = r_in * DPI
    placed.append((p[0] - r, p[1] - r, p[0] + r, p[1] + r))

def text_on_path(xy, s, font, color, off_in=0.0, halo_w=2.0, z=11, track=0.0):
    seg = np.hypot(*np.diff(xy, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    pt_to_m = INCH_M / 72.0
    xw = TextPath((0, 0), 'x', prop=font).get_extents().width
    adv = [TextPath((0, 0), s[:i] + 'x', prop=font).get_extents().width - xw for i in range(len(s))]
    total = (TextPath((0, 0), s, prop=font).get_extents().width + track * (len(s) - 1)) * pt_to_m
    if total > cum[-1]: return None
    start = (cum[-1] - total) / 2; out = []
    for i, ch in enumerate(s):
        if ch == ' ': continue
        d = start + (adv[i] + track * i) * pt_to_m
        cw = TextPath((0, 0), ch, prop=font).get_extents().width * pt_to_m
        dc = d + cw / 2
        x = np.interp(dc, cum, xy[:, 0]); y = np.interp(dc, cum, xy[:, 1])
        i0 = min(max(np.searchsorted(cum, dc), 1), len(cum) - 1)
        ang = np.degrees(np.arctan2(xy[i0, 1] - xy[i0 - 1, 1], xy[i0, 0] - xy[i0 - 1, 0]))
        x += -np.sin(np.radians(ang)) * off_in * INCH_M; y += np.cos(np.radians(ang)) * off_in * INCH_M
        out.append(ax.text(x, y, ch, fontproperties=font, color=color, rotation=ang, rotation_mode='anchor', ha='center', va='center',
                           zorder=z, path_effects=halo(halo_w, HALO, 0.85), clip_on=True))
    return out
def clear_of_labels(seg, pad=5):
    for px, py in ax.transData.transform(seg[::3]):
        for q in placed:
            if q[0] - pad < px < q[2] + pad and q[1] - pad < py < q[3] + pad: return False
    return True
def best_path(lines, need_m, margin_m=2500, maxang=62, avoid=True, nolake=False, near=None):
    geoms = []
    for ln in lines: geoms += list(ln.geoms) if ln.geom_type.startswith('Multi') else [ln]
    uu = unary_union(geoms); mg = uu if uu.geom_type == 'LineString' else linemerge(uu); parts = list(mg.geoms) if mg.geom_type == 'MultiLineString' else [mg]
    inner = box(X0 + margin_m, Y0 + margin_m, X1 - margin_m, Y1 - margin_m); best = None
    for p in parts:
        if p.length < need_m * 1.02: continue
        n = int(p.length // 150)
        if n < 4: continue
        pts = np.array([p.interpolate(i * p.length / n).coords[0] for i in range(n + 1)])
        pts[:, 0] = gaussian_filter1d(pts[:, 0], 7, mode='nearest'); pts[:, 1] = gaussian_filter1d(pts[:, 1], 7, mode='nearest')
        cs_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        if cs_[-1] < need_m: continue
        u = np.arange(0, cs_[-1], 150.0)
        pts = np.c_[np.interp(u, cs_, pts[:, 0]), np.interp(u, cs_, pts[:, 1])]
        w = int(need_m / 150.0) + 2
        for s0 in range(0, len(pts) - w, 4):
            seg = pts[s0:s0 + w]
            if not all(inner.contains(Point(q)) for q in seg[::6]): continue
            dirx = seg[-1, 0] - seg[0, 0]; diry = seg[-1, 1] - seg[0, 1]
            if abs(dirx) < 0.35 * abs(diry): dirx = diry
            if dirx < 0: seg = seg[::-1]
            d = np.diff(seg, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
            turn = np.abs(np.diff(a)).sum() + np.ptp(a) * 2
            if abs(np.degrees(a).mean()) > maxang: continue
            if nolake and LAKE_U.intersects(LineString(seg)): continue
            if near is not None and np.hypot(*(seg.mean(axis=0) - near[0])) > near[1]: continue
            if avoid and not clear_of_labels(seg): continue
            if best is None or turn < best[0]: best = (turn, seg.copy())
    return None if best is None else best[1]
fl2 = flow[flow.gnis_name.notna()]
LAKE_U = unary_union([gm for gm in water[water.areasqkm > 0.5].geometry]).buffer(250)
def river_label(name, size, track=0.0, off=0.07, color=WATER_T, must=False, maxang=62, near=None):
    nolake = name == 'North Fork Kings River'
    sub = fl2[fl2.gnis_name == name]
    if not len(sub): return
    def attempt(lab, sz, **kw):
        f = CORMI('Medium', sz)
        w = (TextPath((0, 0), lab, prop=f).get_extents().width + track * (len(lab) - 1)) * INCH_M / 72.0
        return best_path(list(sub.geometry), w * 1.06, maxang=maxang, nolake=nolake, near=near, **kw), f, lab
    seg, f, lab = attempt(name, size)
    if seg is None and (P22 or near is not None):
        for sz_ in (size - 0.8, size - 1.6, size - 2.4):
            seg, f, lab = attempt(name, sz_)
            if seg is not None: break
    if seg is None and not must:
        short = name.replace(' River', '').replace(' Creek', '')
        alts = [(short, size), (short, size - 1.2)] + ([(' '.join(name.split()[:2]), size - 0.5)] if 'Fork' in name else [])
        for l2, s2 in alts:
            seg, f, lab = attempt(l2, s2)
            if seg is not None: break
    if seg is None and must:
        seg, f, lab = attempt(name, size, avoid=False)
    if seg is None: print('no path for', name); return
    out = text_on_path(seg, lab, f, color, off_in=off, track=track)
    if out:
        for t in out: placed.append(bb_of(t, 0))

# --------------------------------------------------------------- badge placement
BR = 0.086; rM = BR * INCH_M
allg = pd.concat([g, trees]); geom_all = list(allg.geometry)
badge_area = np.pi * rM ** 2
g['small'] = (badge_area / (g.geometry.area)) > 0.22       # badge would hide a big share of the grove
print('small groves (badge placed adjacent):', int(g.small.sum()), 'of', NGR)
def ray_exit(poly, c, ang):
    ln = LineString([c, (c[0] + np.cos(ang) * 12000, c[1] + np.sin(ang) * 12000)])
    inter = poly.intersection(ln)
    if inter.is_empty: return 0.0
    pts = []
    for gg in (inter.geoms if hasattr(inter, 'geoms') else [inter]):
        pts += list(gg.coords)
    return max(np.hypot(p[0] - c[0], p[1] - c[1]) for p in pts)
ANG = np.radians(np.arange(0, 360, 22.5))
pos = np.array([[p.x, p.y] for p in g.pt]); fixed = ~g.small.values
nb = len(g)
others_geom = [gg for gg in geom_all]
def cost_for(i, cand):
    c = Point(cand); k = 0.0
    for m in range(len(g)):
        if m == i: continue
        d = np.hypot(*(pos[m] - cand))
        if d < 2.15 * rM: k += (2.15 * rM - d) / rM * 6
    for gg in others_geom:
        dd = gg.distance(c)
        if dd < 1.05 * rM: k += (1.05 * rM - dd) / rM * 4
    return k
order = list(np.argsort(-g.Acres.values))
# first: fixed (on-grove) badges sit on the representative point; then place small-grove badges adjacent
for it in range(3):
    for i in order:
        if fixed[i]: continue
        r = g.iloc[i]; poly = r.geometry; c = (r.pt.x, r.pt.y); best = None
        for ang in ANG:
            tex = ray_exit(poly, c, ang)
            for fac in (1.12, 1.5, 2.0):
                cand = np.array([c[0] + np.cos(ang) * (tex + rM * fac), c[1] + np.sin(ang) * (tex + rM * fac)])
                if not inframe(cand[0], cand[1], 800): continue
                k = cost_for(i, cand) + 0.25 * fac + 0.12 * abs(np.degrees(ang) - 45) / 180
                if best is None or k < best[0]: best = (k, cand)
        if best is not None: pos[i] = best[1]
BADGE_NUDGE_IN = {'Clough Cave': (0.03, 0.03) if P22 else (0.05, 0.05)}            # badge moved up-right (inches) so the whole grove shows
for i, r in g.iterrows():
    if r.Name in BADGE_NUDGE_IN: pos[i] += np.array(BADGE_NUDGE_IN[r.Name]) * INCH_M
g['bx'] = pos[:, 0]; g['by'] = pos[:, 1]
for i, r in g.iterrows():
    if r.small:
        near = r.geometry.exterior.interpolate(r.geometry.exterior.project(Point(r.bx, r.by))) if r.geometry.geom_type == 'Polygon' else r.geometry.representative_point()
        near = r.geometry.boundary.interpolate(r.geometry.boundary.project(Point(r.bx, r.by)))
        ax.plot([near.x, r.bx], [near.y, r.by], color=RUST_D, lw=0.7, zorder=7)
for _, r in g.iterrows():
    ax.add_patch(Circle((r.bx, r.by), rM, fc=HALO, ec=RUST_D, lw=0.9, zorder=8))
    ax.text(r.bx, r.by - rM * 0.04, str(r.num), fontproperties=CINZ('SemiBold', 5.6), color=RUST_D, ha='center', va='center', zorder=9)
    reserve(r.bx, r.by, BR * 1.15)
for _, r in g.iterrows():
    if not r.small: reserve(r.pt.x, r.pt.y, 0.1)
for _, r in trees.iterrows(): reserve(r.pt.x, r.pt.y, 0.1)

# ---- peaks
PEAKS = [('Mount Whitney', 14505), ('Mount Langley', 14032), ('Mount Tyndall', 14019), ('Mount Williamson', 14379), ('Mount Brewer', 13570),
         ('Mount Kaweah', 13807), ('Alta Peak', 11204), ('Moro Rock', 6725), ('Mount Silliman', 11188), ('Triple Divide Peak', 12634),
         ('Homers Nose', None), ('Buck Rock', None), ('Spanish Mountain', None), ('Mount Eisen', None), ('Mount Stewart', None), ('Table Mountain', None),
         ('Mount Hutchings', None), ('Jordan Peak', 9115), ('Sirretta Peak', None), ('Kern Peak', None), ('The Needles', None), ('Tehipite Dome', 7708),
         ('Dome Rock', None), ('Mount Harrington', None),
         ('Sawtooth Peak', 12343), ('Lippincott Mountain', None), ('Eagle Scout Peak', None), ('Black Kaweah', None), ('Charlotte Dome', None), ('Kettle Dome', None),
         ('Ball Dome', None), ('Castle Rocks', None), ('Sheep Mountain', 10045), ('Sherman Peak', 9905), ('Tharps Rock', None), ('Mount Maddox', None),
         ('Cahoon Rock', None), ('Mount Stanford', None), ('Midway Mountain', None), ('Mount Florence', 12432), ('Lookout Mountain', None), ('Maggie Mountain', None),
         ('Mount Genevra', None), ('Mount Gould', None), ('Mount Pinchot', 13495), ('Sentinel Dome', None), ('Hogback Peak', None)]
MAJOR = {'Sawtooth Peak', 'Mount Whitney', 'Mount Langley', 'Mount Tyndall', 'Mount Williamson', 'Mount Brewer', 'Mount Kaweah', 'Alta Peak', 'Moro Rock', 'Mount Silliman',
         'Triple Divide Peak', 'Homers Nose', 'Buck Rock', 'Tehipite Dome', 'Spanish Mountain', 'Dome Rock', 'Jordan Peak', 'Table Mountain'}
ELEV22 = {'Tehipite Dome', 'Mount Florence', 'Mount Pinchot', 'Jordan Peak', 'Sherman Peak', 'Sheep Mountain'}
if not P22: PEAKS.append(('Miners Nose', None))
sm = gn[gn.feature_class == 'Summit']
def lookup(nm):
    c = sm[sm.feature_name == nm]
    if len(c) > 1:
        c = c[(c.lat > 35.75) & (c.lat < 37.2) & (c.lon > -119.45) & (c.lon < -117.8)]
        if nm == 'Table Mountain': c = c[c.county_name == 'Tulare'][c.lat > 36.5]
        if nm == 'Dome Rock': c = c[c.lat > 36.0][c.lat < 36.1]
    return None if not len(c) else c.iloc[0].geometry
def place_peaks(want_major):
  for key, ft in PEAKS:
    if (key in MAJOR) != want_major: continue
    pt = lookup(key)
    if pt is None or not inframe(pt.x, pt.y, 700): continue
    n0 = len(placed)
    reserve(pt.x, pt.y, 0.09)
    lft = [(-0.1, 0, 'right', 'center'), (0.1, 0.0, 'left', 'center')] if key in ('Moro Rock', 'Mount Langley', 'Mount Whitney') else [(0.1, 0.0, 'left', 'center'), (-0.1, 0, 'right', 'center')]
    major = key in MAJOR
    t = put(pt.x, pt.y, key, CORM('SemiBold', 11 if major else 9.5), color='#3A2D1B', cands=lft + [(0.0, 0.12, 'center', 'bottom'), (0.0, -0.12, 'center', 'top'),
            (0.1, 0.1, 'left', 'bottom'), (-0.1, 0.1, 'right', 'bottom'), (0.1, -0.1, 'left', 'top'), (-0.1, -0.1, 'right', 'top')], force=False)
    if t is None: continue                                   # no clear space: skip the peak rather than overprint
    ax.plot(pt.x, pt.y, marker='^', ms=6.2 if major else 5.2, mfc='#4A3A26', mec=HALO, mew=0.8, zorder=10)
    if ft is not None and (ft >= 11000 or (P22 and key in ELEV22)):                      # elevations only on the high peaks
        bx = t.get_window_extent(REN); mk = ax.transData.transform((pt.x, pt.y)); done = False
        for above in (False, True):                         # under the name, else above it; never over the peak icon
            yy = bx.y1 + 0.015 * DPI if above else bx.y0 - 0.015 * DPI
            cx = ax.transData.inverted().transform(((bx.x0 + bx.x1) / 2, yy))
            t2 = ax.text(cx[0], cx[1], f'{ft:,} ft', fontproperties=CORMI('Medium', 9), color='#5A4A33', ha='center', va='bottom' if above else 'top', zorder=12,
                         path_effects=halo(2.2), clip_on=False)
            b2 = bb_of(t2); others = placed[:n0] + placed[n0 + 2:]
            hit_mk = not (b2[2] < mk[0] - 0.07 * DPI or b2[0] > mk[0] + 0.07 * DPI or b2[3] < mk[1] - 0.07 * DPI or b2[1] > mk[1] + 0.07 * DPI)
            if hit_mk or not in_map(b2) or any(not (b2[2] < q[0] or b2[0] > q[2] or b2[3] < q[1] or b2[1] > q[3]) for q in others): t2.remove()
            else: placed.append(b2); done = True; break

if P22: river_label('Middle Fork Kaweah River', 10, 0.4, 0.06)       # placed ahead of the peaks so the full name fits
place_peaks(True)

# ---- grove name labels: every grove is named; labels sit beside the badge, or on a thin leader when the neighbourhood is crowded
from shapely.geometry import LineString as _LS, box as _box
from shapely.strtree import STRtree
G_TREE = STRtree(list(g.geometry) + list(trees.geometry)); G_ALL = list(g.geometry) + list(trees.geometry)
leaders = []                                  # display-space LineStrings of leaders already drawn
rM_px = rM * 0 + BR * DPI                     # badge radius in pixels
BADGE_PX = [Point(*ax.transData.transform((x_, y_))) for x_, y_ in zip(g.bx, g.by)] + [Point(*ax.transData.transform((p_.x, p_.y))) for p_ in trees.pt]
def _hit_boxes_line(ls):
    for q in placed:
        if (q[2] - q[0] < 26 * PXS and q[3] - q[1] < 26 * PXS): continue          # small reserve boxes / leader ticks: handled by the badge test below
        if ls.intersects(_box(*q)): return True
    for bp in BADGE_PX:
        if ls.distance(bp) < 0.1 * DPI: return True
    return False
def text_size_px(s, size):
    f = CORMI('SemiBold', size); ext = TextPath((0, 0), s, prop=f).get_extents()
    return ext.width / 72.0 * DPI + 4 * PXS, size * 1.18 / 72.0 * DPI
GAPS = [0.05, 0.10, 0.17, 0.26, 0.38, 0.52, 0.70, 0.95, 1.25, 1.6, 2.0]
ANGS = np.radians(np.arange(0, 360, 22.5)); ANGS_F = np.radians(np.arange(0, 360, 11.25))
DBGC = {}
def try_label(r, size, max_gap):
    rp = r.rad
    dbg = False
    C = np.array(ax.transData.transform((r.bx, r.by)))
    w, h = text_size_px(r.Name, size); best = None
    for gap in GAPS:
        if gap > max_gap: break
        for ang in (ANGS_F if max_gap > 1.3 else ANGS):
            d = np.array([np.cos(ang), np.sin(ang)])
            ctr = C + d * (rp + gap * DPI) + np.array([d[0] * w / 2, d[1] * h / 2])
            bx_ = (ctr[0] - w / 2, ctr[1] - h / 2, ctr[0] + w / 2, ctr[1] + h / 2)
            if dbg:
                for nm_, v_ in (('map', not in_map(bx_)), ('hit', hit(bx_)), ('grove', on_grove(bx_))): DBGC[nm_] = DBGC.get(nm_, 0) + int(v_)
            if not in_map(bx_) or hit(bx_) or on_grove(bx_): continue
            ls = None
            if gap > 0.07:
                # leader: badge edge -> nearest point on the label box
                nx_ = min(max(C[0], bx_[0]), bx_[2]); ny_ = min(max(C[1], bx_[1]), bx_[3])
                v = np.array([nx_, ny_]) - C; L = np.hypot(*v)
                if L < rp * 1.25: DBGC['short'] = DBGC.get('short', 0) + 1; continue
                u = v / L
                p0 = C + u * (max(rp * 1.2, 0.105 * DPI) + 1.5 * PXS); p1 = np.array([nx_, ny_]) - u * 1.5 * PXS
                ls = _LS([tuple(p0), tuple(p1)])
                if any(ls.intersects(q) for q in leaders): DBGC['lead'] = DBGC.get('lead', 0) + (1 if dbg else 0); continue
                if _hit_boxes_line(ls): DBGC['lbox'] = DBGC.get('lbox', 0) + (1 if dbg else 0); continue
                inv = ax.transData.inverted(); a0 = inv.transform(p0); a1 = inv.transform(p1)
                ldata = _LS([tuple(a0), tuple(a1)])
                bad = False
                for k in G_TREE.query(ldata):
                    if G_ALL[k].intersects(ldata) and k != r.gi: bad = True; break
                if bad: DBGC['lgrove'] = DBGC.get('lgrove', 0) + (1 if dbg else 0); continue
            k = gap * 2.0 + 0.04 * abs(np.degrees(ang) - 25 if ang < np.pi else np.degrees(ang) - 335) / 90 + (0.0 if ls is None else 0.12)
            if best is None or k < best[0]: best = (k, ctr, bx_, ls, p0 if ls is not None else None, p1 if ls is not None else None)
    return best
items = pd.concat([g[['Name', 'Acres', 'geometry', 'bx', 'by']].assign(rad=BR * DPI),
                   trees[['Name', 'Acres', 'geometry']].assign(bx=[p_.x for p_ in trees.pt], by=[p_.y for p_ in trees.pt], rad=0.075 * DPI)], ignore_index=True)
items['dens'] = [sum(1 for j, q in items.iterrows() if j != i and np.hypot(q.bx - r.bx, q.by - r.by) < 1.1 * INCH_M) for i, r in items.iterrows()]
items['big'] = items.Acres >= 800
items['gi'] = np.arange(len(items)); items['tree'] = items.gi >= len(g)
NUDGE_PX = {'Redwood Creek': (0, 14)}      # label nudged up (pixels at 100 dpi) to clear the road and river label below it
unlabelled = []
for _, r in items.sort_values(['tree', 'big', 'dens', 'Acres'], ascending=[False, False, False, False]).iterrows():
    base = 12.5 if r.big else 10.5
    sizes = [base, base - 1, base - 2, base - 3, 7.6] if base < 12 else [base, 11.5, 10.5, 9.5]
    if P22:                                           # label size follows grove size; stoic trees smallest
        base = 7.4 if r.tree else (12.5 if r.Acres >= 800 else 11 if r.Acres >= 250 else 9.6 if r.Acres >= 60 else 8.4 if r.Acres >= 15 else 7.6)
        sizes = [base, base - 0.7, base - 1.4, max(base - 2.1, 6.4)] if base < 12 else [base, 11.5, 10.5, 9.5]
    done = None
    for sz in sizes:
        res = try_label(r, sz, 0.17 if sz > sizes[-1] and sz > base - 1.5 else 0.38)
        if res: done = (sz, res); break
    if not done:
        res = try_label(r, sizes[-1], 1.25)
        if res: done = (sizes[-1], res)
        else:
            for sz2 in (7.2, 6.8, 6.4, 6.0):
                res = try_label(r, sz2, 2.0)
                if res: done = (sz2, res); break
    if not done:
        unlabelled.append(r.Name)
        if r.Name in ('Giant Forest', 'Atwell'): print('DBG', r.Name, r.bx, r.by, r.rad, in_map((0,0,1,1)))
        continue
    sz, (k, ctr, bx_, ls, p0, p1) = done
    if P22 and r.Name in ('Nutmeg',):                  # sit directly above the badge, no leader
        w_, h_ = text_size_px(r.Name, sz); C_ = np.array(ax.transData.transform((r.bx, r.by)))
        ctr = C_ + np.array([0.0, r.rad + 3 * PXS + h_ / 2]); bx_ = (ctr[0] - w_ / 2, ctr[1] - h_ / 2, ctr[0] + w_ / 2, ctr[1] + h_ / 2); ls = None; p0 = p1 = None
    if r.Name in NUDGE_PX:
        dxy = np.array(NUDGE_PX[r.Name]) * PXS; ctr = ctr + dxy; bx_ = (bx_[0] + dxy[0], bx_[1] + dxy[1], bx_[2] + dxy[0], bx_[3] + dxy[1])
        if p1 is not None: p1 = p1 + dxy; ls = _LS([tuple(p0), tuple(p1)])
    ctr_d = ax.transData.inverted().transform(ctr)
    t = ax.text(ctr_d[0], ctr_d[1], r.Name, fontproperties=CORMI('SemiBold', sz), color=RUST_D, ha='center', va='center', zorder=12, path_effects=halo(2.4), clip_on=False)
    placed.append(bb_of(t, 1.0))
    if ls is not None:
        a0 = ax.transData.inverted().transform(p0); a1 = ax.transData.inverted().transform(p1)
        ax.plot([a0[0], a1[0]], [a0[1], a1[1]], color=RUST_D, lw=0.55, alpha=0.9, zorder=11, solid_capstyle='round')
        leaders.append(ls)
        for tt in np.linspace(0, 1, 6)[1:-1]:
            px_ = p0 + (p1 - p0) * tt; placed.append((px_[0] - 2 * PXS, px_[1] - 2 * PXS, px_[0] + 2 * PXS, px_[1] + 2 * PXS))
print('unlabelled groves:', unlabelled, DBGC)

place_peaks(False)

# ---- communities
CITY = ['Porterville', 'Exeter', 'Woodlake', 'Lindsay', 'Orange Cove', 'Dinuba']
TOWN = ['Three Rivers', 'Springville', 'Shaver Lake', 'Dinkey Creek', 'Miramonte', 'Badger', 'Pinehurst', 'Dunlap', 'Wilsonia', 'Grant Grove Village',
        'Cedar Grove', 'Camp Nelson', 'Johnsondale', 'Ponderosa', 'Posey', 'California Hot Springs', 'Mineral King', 'Lemon Cove',
        'Terra Bella', 'Whitney Portal', 'Hume', 'Alder Springs', 'Roads End', 'Sugarloaf Village', 'Lodgepole', 'Giant Forest Village']
pp = gn[gn.feature_class == 'Populated Place']
EXTRA = {'Lodgepole': (-118.7186, 36.6049), 'Giant Forest Village': (-118.7686, 36.5614)}
def town(nm, big=False):
    if nm in EXTRA: p = Point(*ll2xy(*EXTRA[nm]))
    else:
        c = pp[pp.feature_name == nm]
        if nm == 'Dinkey Creek': c = c[c.county_name == 'Fresno']
        if not len(c): return
        p = c.iloc[0].geometry
    if not inframe(p.x, p.y, 500): return
    if big:
        ax.plot(p.x, p.y, marker='s', ms=5.2, mfc='#3A2D1B', mec=HALO, mew=0.9, zorder=10); reserve(p.x, p.y, 0.08)
        put(p.x, p.y, spaced(nm.upper(), ' '), CINZ('SemiBold', 9), color='#2C2418',
            cands=[(0.1, 0, 'left', 'center'), (-0.1, 0, 'right', 'center'), (0, 0.11, 'center', 'bottom'), (0, -0.11, 'center', 'top')], force=True)
    else:
        reserve(p.x, p.y, 0.06)
        t_ = put(p.x, p.y, nm, CORM('Medium', 10.5), color='#2C2418',
            cands=[(0.07, 0, 'left', 'center'), (-0.07, 0, 'right', 'center'), (0, 0.09, 'center', 'bottom'), (0, -0.09, 'center', 'top'),
                   (0.07, 0.07, 'left', 'bottom'), (-0.07, 0.07, 'right', 'bottom'), (0.07, -0.07, 'left', 'top'), (-0.07, -0.07, 'right', 'top')])
        if t_ is not None: ax.plot(p.x, p.y, marker='o', ms=3.6, mfc='#F0E6CF', mec='#3A2D1B', mew=0.9, zorder=10)
for nm in CITY: town(nm, True)
for nm in TOWN: town(nm)

# ---- road names (small, set along the road)
def road_label(name, size=8.6):
    sub = roads[roads.name == name]
    if not len(sub): return
    f = CORM('SemiBold', size)
    w = (TextPath((0, 0), name, prop=f).get_extents().width + 0.4 * (len(name) - 1)) * INCH_M / 72.0
    seg = best_path(list(sub.geometry), w * 1.1, maxang=70)
    if os.environ.get('DBGROAD'): print('road', name, 'w_m', round(w), 'seg', None if seg is None else len(seg))
    if seg is None: return
    out = text_on_path(seg, name, f, '#3F3226', off_in=0.0, halo_w=2.2, track=0.4, z=11.5)
    if out:
        for t in out: placed.append(bb_of(t, 0))
# ---- regional labels
def area_try(cands, lines, font, color, rot=0, nsp=1, alpha=1.0, halo_w=2.4, must=False, sp=' '):
    txt = '\n'.join((sp * nsp).join(list(l)) for l in lines)
    for lon, lat in cands:
        x, y = ll2xy(lon, lat)
        t = ax.text(x, y, txt, fontproperties=font, color=color, ha='center', va='center', rotation=rot, zorder=11, alpha=alpha,
                    path_effects=halo(halo_w, HALO, 0.55) if halo_w else None, clip_on=True, linespacing=1.25)
        b = bb_of(t, 3)
        if in_map(b) and not hit(b): placed.append(b); return True
        t.remove()
    if must:
        x, y = ll2xy(*cands[0])
        t = ax.text(x, y, txt, fontproperties=font, color=color, ha='center', va='center', rotation=rot, zorder=11, alpha=alpha,
                    path_effects=halo(halo_w, HALO, 0.55) if halo_w else None, clip_on=True, linespacing=1.25)
        placed.append(bb_of(t, 3)); print('forced', lines[0])
    return False
GREEN = '#223820'; BROWN = '#6B4218'; WILD = '#3A4B30'; TERR = '#4B4637'
area_try([(-118.52, 36.97), (-118.45, 36.92), (-118.58, 36.88)], ['KINGS CANYON', 'NATIONAL PARK'], CINZ('SemiBold', 13.5), GREEN, nsp=2, must=True)
area_try([(-118.49, 36.50), (-118.47, 36.44), (-118.50, 36.40), (-118.46, 36.56)], ['GREAT WESTERN DIVIDE'], CINZ('Medium', 10), TERR, rot=80, alpha=0.9)
area_try([(-118.45, 36.385), (-118.40, 36.45), (-118.50, 36.33), (-118.42, 36.28)], ['SEQUOIA', 'NATIONAL PARK'], CINZ('SemiBold', 13.5), GREEN, nsp=2, must=True)
area_try([(-118.95, 36.90), (-118.98, 36.94), (-118.90, 36.84), (-118.99, 36.82)], ['GIANT SEQUOIA', 'NATIONAL MONUMENT'], CINZ('Medium', 10), BROWN)
area_try([(-118.760, 35.946), (-118.775, 35.975), (-118.80, 36.00), (-118.84, 36.07), (-118.78, 35.93), (-118.95, 36.12), (-118.70, 35.86)], ['GIANT SEQUOIA', 'NATIONAL MONUMENT'], CINZ('Medium', 10), BROWN)
area_try([(-118.33, 36.22), (-118.30, 36.17), (-118.36, 36.26)], ['GOLDEN TROUT', 'WILDERNESS'], CORMI('SemiBold', 12), WILD)
area_try([(-118.36, 36.82), (-118.40, 36.78)], ['JOHN MUIR WILDERNESS'], CORMI('SemiBold', 12), WILD, rot=-28)
area_try([(-118.98, 36.585), (-118.96, 36.60), (-118.99, 36.55)], ['JENNIE LAKES', 'WILDERNESS'], CORMI('SemiBold', 10), WILD)
area_try([(-119.12, 36.38), (-119.13, 36.30)], ['SAN JOAQUIN', 'VALLEY'], CINZ('Medium', 14), '#7E7046', nsp=2, alpha=0.9, halo_w=0)

# rivers last, into the remaining space
for nm, sz, tr, off in [('Kings River', 15, 4.5, 0.09), ('Kaweah River', 14, 4.0, 0.09), ('Tule River', 14, 1.5, 0.09), ('Kern River', 14, 4.0, 0.09),
                        ('North Fork Kings River', 11, 0.6, 0.07), ('Middle Fork Kings River', 11, 0.6, 0.07), ('South Fork Kings River', 11, 0.6, 0.07),
                        ('Marble Fork Kaweah River', 10, 0.4, 0.06), ('Middle Fork Kaweah River', 10, 0.4, 0.06), ('East Fork Kaweah River', 10, 0.4, 0.06),
                        ('North Fork Kaweah River', 10, 0.4, 0.06), ('South Fork Kaweah River', 10, 0.4, 0.06), ('South Fork Tule River', 10, 0.4, 0.06),
                        ('Little Kern River', 10, 0.4, 0.06), ('South Fork Kern River', 11, 0.6, 0.07), ('Dinkey Creek', 10, 0.4, 0.06),
                        ('Deer Creek', 10, 0.4, 0.06), ('White River', 10, 0.4, 0.06), ('Bubbs Creek', 9.5, 0.3, 0.06), ('Roaring River', 9.5, 0.3, 0.06),
                        ('Kern-Kaweah River', 9.5, 0.3, 0.06), ('Mill Creek', 9.5, 0.3, 0.06), ('North Fork Tule River', 9.5, 0.3, 0.06), ('Big Creek', 9.5, 0.3, 0.06)]:
    if P22 and nm == 'Middle Fork Kaweah River': continue
    nr = ((np.array(ll2xy(-118.528, 36.793)), 4200.0) if P22 and nm == 'South Fork Kings River' else None)
    river_label(nm, sz, tr, off, must=nm in T1, maxang=89 if (nm in ('Kern River', 'South Fork Kern River', 'Little Kern River') or nr is not None) else 62, near=nr)
# road names go in after the rivers so the river names keep their best stretches
for rn in ['CA 198', 'CA 180', 'CA 190', 'CA 245', 'CA 65', 'CA 63', 'CA 168', 'CA 155'] + ([] if P22 else ['Generals Highway']) + ['Mineral King Road', 'Kings Canyon Road']:
    road_label(rn, 9.2 if rn.startswith('CA') else 8.8)
fsl = roads[roads.cls == 'forest']; fsl = fsl[fsl.name.str.contains(r'\b(?:Road|Rd|Hwy|Highway|Lodge)\b', regex=True)]
for rn in fsl.assign(L=fsl.geometry.length).sort_values('L', ascending=False).name.head(6): road_label(rn, 8.0)


for nm, lab in [('Pine Flat Lake', 'Pine Flat Lake'), ('Lake Kaweah', 'Lake Kaweah'), ('Lake Success', 'Lake Success'), ('Courtright Reservoir', 'Courtright Res.'),
                ('Wishon Reservoir', 'Wishon Reservoir'), ('Hume Lake', 'Hume Lake')]:
    s_ = water[water.gnis_name == nm].sort_values('areasqkm')
    if len(s_):
        c = s_.iloc[-1].geometry.representative_point()
        put(c.x, c.y, lab, CORMI('Medium', 10), color=WATER_T, cands=[(0.1, 0.0, 'left', 'center'), (-0.1, 0, 'right', 'center'), (0, 0.1, 'center', 'bottom'), (0, -0.1, 'center', 'top')])

# ---- neatline + graticule
ax.add_patch(Rectangle((X0, Y0), W_M, H_M, fc='none', ec=INK, lw=1.6, zorder=30, clip_on=False))
lons = np.linspace(-119.6, -117.7, 400); lats = np.linspace(35.7, 37.3, 400)
for la in np.arange(35.8333, 37.21, 1 / 6):
    xs_, ys_ = T_FWD.transform(lons, np.full_like(lons, la))
    for edge_x, sgn in ((X0, -1), (X1, 1)):
        yv = np.interp(edge_x, xs_, ys_)
        if Y0 < yv < Y1:
            major = abs(la * 2 - round(la * 2)) < 1e-6; L = 0.17 if major else 0.09
            ax.plot([edge_x, edge_x + sgn * inch2d(L)], [yv, yv], color=INK, lw=1.0, clip_on=False, zorder=31)
            if major:
                tm = int(round(la * 60)); d, m = tm // 60, tm % 60
                ax.text(edge_x + sgn * inch2d(0.24), yv, f"{d}°{m:02d}′N", fontproperties=CORM('Medium', 10.5), color=INK, ha='right' if sgn < 0 else 'left', va='center', clip_on=False, zorder=31)
for lo in np.arange(-119.5, -117.7, 1 / 6):
    xs_, ys_ = T_FWD.transform(np.full_like(lats, lo), lats)
    for edge_y, sgn in ((Y0, -1), (Y1, 1)):
        xv = np.interp(edge_y, ys_, xs_)
        if X0 < xv < X1:
            major = abs(lo * 2 - round(lo * 2)) < 1e-6; L = 0.17 if major else 0.09
            ax.plot([xv, xv], [edge_y, edge_y + sgn * inch2d(L)], color=INK, lw=1.0, clip_on=False, zorder=31)
            if major:
                tm = int(round(abs(lo) * 60)); d, m = tm // 60, tm % 60
                ax.text(xv, edge_y + sgn * inch2d(0.26), f"{d}°{m:02d}′W", fontproperties=CORM('Medium', 10.5), color=INK, ha='center', va='top' if sgn < 0 else 'bottom', clip_on=False, zorder=31)

# ---- scale bar / north arrow on a paper plate (bottom-left of the map)
lx, ly = X0 + inch2d(0.55), Y0 + inch2d(0.88)
ax.add_patch(Rectangle((X0 + inch2d(0.18), Y0 + inch2d(0.18)), inch2d(4.75), inch2d(1.42), fc=PAPER, ec=INK, lw=1.0, alpha=0.96, zorder=29))
ax.add_patch(Rectangle((X0 + inch2d(0.24), Y0 + inch2d(0.24)), inch2d(4.63), inch2d(1.30), fc='none', ec=INK, lw=0.4, zorder=29))
seg = 5_000
for i in range(3):
    ax.add_patch(Rectangle((lx + i * seg, ly), seg, inch2d(0.075), fc=INK if i % 2 == 0 else HALO, ec=INK, lw=0.7, zorder=30))
for i in range(4):
    ax.text(lx + i * seg, ly + inch2d(0.13), f'{i * 5}', fontproperties=CORM('SemiBold', 10), color=INK, ha='center', va='bottom', zorder=31)
ax.text(lx + 3 * seg + inch2d(0.1), ly + inch2d(0.13), 'km', fontproperties=CORMI('Medium', 10), color=INK, ha='left', va='bottom', zorder=31)
mi = 1609.344
for i in range(2):
    ax.add_patch(Rectangle((lx + i * 5 * mi, ly - inch2d(0.115)), 5 * mi, inch2d(0.075), fc=INK if i % 2 == 0 else HALO, ec=INK, lw=0.7, zorder=30))
for i in range(3):
    ax.text(lx + i * 5 * mi, ly - inch2d(0.15), f'{i * 5}', fontproperties=CORM('SemiBold', 10), color=INK, ha='center', va='top', zorder=31)
ax.text(lx + 2 * 5 * mi + inch2d(0.1), ly - inch2d(0.15), 'mi', fontproperties=CORMI('Medium', 10), color=INK, ha='left', va='top', zorder=31)
nx_, ny_ = X0 + inch2d(4.35), Y0 + inch2d(0.88); R = inch2d(0.36)
ax.add_patch(MPoly([[nx_, ny_ + R], [nx_ + R * .22, ny_], [nx_, ny_ - R * .28], [nx_ - R * .22, ny_]], closed=True, fc=INK, ec=INK, lw=0.6, zorder=30))
ax.add_patch(MPoly([[nx_, ny_ + R], [nx_ + R * .22, ny_], [nx_, ny_ - R * .04]], closed=True, fc=HALO, ec=INK, lw=0.6, zorder=31))
ax.add_patch(MPoly([[nx_ - R * .62, ny_], [nx_, ny_ + R * .09], [nx_ + R * .62, ny_], [nx_, ny_ - R * .09]], closed=True, fc='none', ec=INK, lw=0.7, zorder=30))
ax.add_patch(Circle((nx_, ny_), R * 0.8, fc='none', ec=INK, lw=0.6, zorder=30))
ax.text(nx_, ny_ + R * 1.12, 'N', fontproperties=CINZ('Bold', 12), color=INK, ha='center', va='bottom', zorder=31)
fig.canvas.draw()

# ======================================================================= PAGE OVERLAY
def otext(x, y, s, font, color=INK, ha='left', va='baseline', **kw): return ov.text(x, y, s, fontproperties=font, color=color, ha=ha, va=va, **kw)
def wrap(text, font_fn, size, max_in):
    f = font_fn(size); words = text.split(); lines = []; cur = ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if TextPath((0, 0), t, prop=f).get_extents().width / 72.0 > max_in and cur: lines.append(cur); cur = w_
        else: cur = t
    if cur: lines.append(cur)
    return lines
ov.add_patch(Rectangle((0.45, 0.45), PW - 0.9, PH - 0.9, fc='none', ec=INK, lw=2.6))
ov.add_patch(Rectangle((0.62, 0.62), PW - 1.24, PH - 1.24, fc='none', ec=INK, lw=0.7))

cx = PW / 2
TY = lambda yy: PH - (36 - yy) * TK
otext(cx, TY(34.28), spaced('GIANT SEQUOIA GROVES', ' '), CINZ('Bold', 64 * FS), color=INK, ha='center')
otext(cx, TY(33.34), 'of the Southern Sierra Nevada', CORMI('Medium', 46 * FS), color=RUST_D, ha='center')
ov.plot([cx - 4.6 * FS, cx - 0.35], [TY(32.8)] * 2, color=INK, lw=0.9); ov.plot([cx + 0.35, cx + 4.6 * FS], [TY(32.8)] * 2, color=INK, lw=0.9)
ov.add_patch(MPoly([[cx, TY(32.88)], [cx + .13, TY(32.8)], [cx, TY(32.72)], [cx - .13, TY(32.8)]], closed=True, fc=RUST, ec=RUST, lw=0.5))
otext(cx, TY(32.33), 'Western slope, Kings River to Deer Creek  ·  Sequoiadendron giganteum  ·  Fresno, Tulare & Kern Counties, California', CORM('Medium', 19.5 * FS), color=INK2, ha='center')
otext(cx, TY(31.98), f'{NGR} groves  ·  {TOTAL_AC:,.0f} acres', CORMI('Medium', 16.5 * FS), color=RUST_D, ha='center')
def bignum(x, y, num, label):
    otext(x, y, num, PLAY(40), color=RUST_D, ha='center'); otext(x, y - 0.38, label, CORMI('Medium', 16), color=INK2, ha='center')

# ---- locator inset
lx0, ly0, lw_, lh_ = (PW - 0.95 - 1.5 - 0.35, PH - 2.7, 1.5, 1.96) if P22 else (20.0, 32.55, 1.85, 2.45)
caU = ca.to_crs(3310); cb = caU.total_bounds; sc = min(lw_ / (cb[2] - cb[0]), lh_ / (cb[3] - cb[1]))
ox = lx0 + (lw_ - (cb[2] - cb[0]) * sc) / 2; oy = ly0 + (lh_ - (cb[3] - cb[1]) * sc) / 2
for geom in caU.geometry:
    for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        xy = np.array(p.exterior.coords); ov.add_patch(MPoly(np.c_[(xy[:, 0] - cb[0]) * sc + ox, (xy[:, 1] - cb[1]) * sc + oy], closed=True, fc='#E6DCBF', ec=INK, lw=0.7))
fb = gpd.GeoSeries([FRAME], crs=CRS).to_crs(3310).total_bounds
ov.add_patch(Rectangle(((fb[0] - cb[0]) * sc + ox, (fb[1] - cb[1]) * sc + oy), (fb[2] - fb[0]) * sc, (fb[3] - fb[1]) * sc, fc=RUST, ec=RUST_D, lw=0.9, alpha=0.85))
otext(lx0 + lw_ / 2 - 0.05, ly0 - 0.2, 'CALIFORNIA', CINZ('Medium', 9), color=INK2, ha='center')

if not P22:
    # ---- right column: groves legend
    ROWH = 0.178
    y = MTOP - 0.02
    otext(RX, y - 0.12, 'GROVES', CINZ('Bold', 24), color=INK)
    for ln_, dy in zip(wrap('Numbered north to south within each river watershed. Bars show acreage; elevation is mean surface height (SRTM 1″).', lambda s_: CORMI('Medium', s_), 11.5, RW), (0.0, 0.2, 0.4)):
        otext(RX, y - 0.42 - dy, ln_, CORMI('Medium', 11.5), color=INK2)
    y -= 1.05
    ov.plot([RX, RR], [y, y], color=INK, lw=1.0)
    BAR0, BARW = 2.0, 1.75; ACX = RX + BAR0 + BARW + 0.45
    otext(ACX, y - 0.17, 'ACRES', CINZ('Medium', 7.5), color=INK2, ha='right'); otext(RR, y - 0.17, 'MEAN ELEV.', CINZ('Medium', 7.5), color=INK2, ha='right')
    y -= 0.38
    for b in ORDER:
        sub = g[g.basin == b]
        otext(RX, y, (b + ' watershed').upper(), CINZ('SemiBold', 10), color=RUST_D)
        otext(RR, y, f'{len(sub)} groves · {sub.Acres.sum():,.0f} ac', CORMI('Medium', 10.5), color=INK2, ha='right')
        ov.plot([RX, RR], [y - 0.06, y - 0.06], color=RUST, lw=0.5, alpha=.7)
        y -= ROWH + 0.02
        for _, r in sub.iterrows():
            ov.add_patch(Circle((RX + 0.1, y + 0.03), 0.066, fc=HALO, ec=RUST_D, lw=0.7))
            ov.text(RX + 0.1, y + 0.03 - 0.004, str(r.num), fontproperties=CINZ('SemiBold', 5.4), color=RUST_D, ha='center', va='center')
            otext(RX + 0.26, y, r.Name, CORM('SemiBold', 10), color=INK)
            ov.add_patch(Rectangle((RX + BAR0, y - 0.005), max(BARW * r.Acres / g.Acres.max(), 0.015), 0.085, fc=RUST, ec='none', alpha=0.92))
            otext(ACX, y, f'{r.Acres:,.0f}' if r.Acres >= 1 else f'{r.Acres:.1f}', CORM('SemiBold', 10), color=INK, ha='right')
            otext(RR, y, f'{r.emean_ft:,.0f} ft', CORM('Medium', 10), color=INK2, ha='right')
            y -= ROWH
        y -= 0.07
    # isolated trees
    otext(RX, y, 'STOIC TREES', CINZ('SemiBold', 10), color=RUST_D)
    otext(RR, y, f'{NTR} trees · {trees.Acres.sum():.1f} ac', CORMI('Medium', 10.5), color=INK2, ha='right')
    ov.plot([RX, RR], [y - 0.06, y - 0.06], color=RUST, lw=0.5, alpha=.7)
    y -= ROWH + 0.02
    for _, r in trees.iterrows():
        ov.plot([RX + 0.1], [y + 0.03], marker='D', ms=6.2, mfc=RUST, mec=HALO, mew=1.0)
        otext(RX + 0.26, y, r.Name, CORMI('SemiBold', 10), color=INK)
        otext(ACX, y, f'{r.Acres:.2f}', CORM('SemiBold', 10), color=INK, ha='right')
        otext(RR, y, f'{r.emean_ft:,.0f} ft', CORM('Medium', 10), color=INK2, ha='right')
        y -= ROWH
    SL = 1.87
    y -= 0.14
    # blurb
    blurb = ('Single giant sequoias standing apart from any grove, listed separately in the 2023 inventory. '
             'Each is marked with a diamond, is not numbered, and is not counted in the grove totals or acreage.')
    lines_ = wrap(blurb, lambda s_: CORM('Medium', s_), 10.5, RW - 0.3)
    bh = 0.27 + 0.178 * len(lines_) - 0.02
    ov.add_patch(Rectangle((RX, y - bh), RW, bh, fc=HALO, ec=INK, lw=0.7, alpha=0.55))
    yy = y - 0.27
    for ln_ in lines_:
        otext(RX + 0.14, yy, ln_, CORM('Medium', 10.5), color=INK2); yy -= 0.178
    y = y - bh - 0.3

else:
    ROWH = 0.19; y = MTOP - 0.02
    otext(RX, y - 0.1, 'GROVES', CINZ('Bold', 20), color=INK)
    otext(RX, y - 0.42, 'Numbered north to south within each river watershed; acres shown.', CORMI('Medium', 10.5), color=INK2)
    y -= 0.62; ov.plot([RX, RR], [y, y], color=INK, lw=1.0); y -= 0.3
    rows = []
    for b_ in ORDER:
        sub_ = g[g.basin == b_]; rows.append(('h', b_.upper(), sub_.Acres.sum()))
        rows += [('g', r_, None) for _, r_ in sub_.iterrows()]
    half = (len(rows) + 1) // 2
    while rows[half - 1][0] == 'h': half += 1
    colw = (RW - 0.35) / 2; yt = y; ends = []
    for ci, part in enumerate((rows[:half], rows[half:])):
        x0 = RX + ci * (colw + 0.35); yy = yt
        for kind, r_, extra in part:
            if kind == 'h':
                if yy < yt: yy -= 0.06
                otext(x0, yy, r_, CINZ('SemiBold', 8.6), color=RUST_D); otext(x0 + colw, yy, f'{extra:,.0f} acres', CORMI('Medium', 9.5), color=INK2, ha='right')
                ov.plot([x0, x0 + colw], [yy - 0.06, yy - 0.06], color=RUST, lw=0.5, alpha=.7); yy -= ROWH + 0.03
            else:
                ov.add_patch(Circle((x0 + 0.1, yy + 0.03), 0.07, fc=HALO, ec=RUST_D, lw=0.7))
                ov.text(x0 + 0.1, yy + 0.03 - 0.004, str(r_.num), fontproperties=CINZ('SemiBold', 5.6), color=RUST_D, ha='center', va='center')
                otext(x0 + 0.27, yy, r_.Name, CORM('SemiBold', 10.2), color=INK)
                otext(x0 + colw, yy, f'{r_.Acres:,.0f}' if r_.Acres >= 1 else f'{r_.Acres:.1f}', CORM('SemiBold', 10.2), color=INK, ha='right'); yy -= ROWH
        ends.append(yy)
    y = min(ends) - 0.14
    # histogram: acres by grove, in grove-number order
    HB = 0.92; base = y - 0.02 - 1.22; bw_ = RW / len(g)
    for gv in (1000, 2000):
        ov.plot([RX, RR], [base + HB * gv / g.Acres.max()] * 2, color=INK2, lw=0.35, alpha=0.45, ls=(0, (2, 2)))
        otext(RR, base + HB * gv / g.Acres.max() + 0.02, f'{gv:,} acres', CORMI('Medium', 8), color=INK2, ha='right')
    for _, r_ in g.iterrows():
        xb = RX + (r_.num - 0.5) * bw_; hb = max(HB * r_.Acres / g.Acres.max(), 0.012)
        ov.add_patch(Rectangle((xb - bw_ * 0.36, base), bw_ * 0.72, hb, fc=RUST, ec='none', alpha=0.92))
        if r_.Acres >= 900: otext(xb, base + hb + 0.04, f'{r_.Acres:,.0f}', CORM('SemiBold', 8.2), color=INK, ha='center', va='bottom', rotation=90)
    ov.plot([RX, RR], [base, base], color=INK, lw=0.8)
    for n_ in [1] + list(range(10, 81, 10)) + [83]:
        xb = RX + (n_ - 0.5) * bw_
        ov.plot([xb, xb], [base, base - 0.04], color=INK, lw=0.6)
        otext(xb, base - 0.06, str(n_), CORM('Medium', 8.5), color=INK2, ha='center', va='top')
    otext((RX + RR) / 2, base - 0.27, 'Grove number', CORMI('Medium', 9), color=INK2, ha='center', va='top')
    y = base - 0.78
    otext(RX, y, 'STOIC TREES', CINZ('SemiBold', 10), color=RUST_D)
    otext(RR, y, 'solitary giant sequoias outside of any grove', CORMI('Medium', 10), color=INK2, ha='right')
    ov.plot([RX, RR], [y - 0.06, y - 0.06], color=RUST, lw=0.5, alpha=.7); y -= ROWH + 0.04
    for k_, (_, r_) in enumerate(trees.iterrows()):
        x0 = RX + (k_ % 2) * (colw + 0.35); yk = y - (k_ // 2) * ROWH
        ov.plot([x0 + 0.1], [yk + 0.03], marker='D', ms=6.2, mfc=RUST, mec=HALO, mew=1.0)
        otext(x0 + 0.27, yk, r_.Name, CORMI('SemiBold', 10.2), color=INK)
        otext(x0 + colw, yk, f'{round(r_.emed * 3.28084, -1):,.0f} ft', CORM('Medium', 10), color=INK2, ha='right')
    y = y - ((len(trees) + 1) // 2) * ROWH - 0.3
# altered groves: documented industrial logging, and fire that took >= 75 % basal area over >= 70 % of the grove (USFS RAVG, 2012-2024)
FIRE_MIN = 50
LOGGED = [('Converse Basin', 'Heavily logged 1890s–1910s'), ('Big Stump', 'Heavily logged 1880s–1890s'), ('Dillonwood', 'Heavily logged mid-1900s')]
fire_ = sorted([f_ for f_ in json.load(open(D + 'fire_severity.json')) if f_['pct_class7'] >= FIRE_MIN], key=lambda f_: -f_['pct_class7'])
ALT = LOGGED + [(f_['name'], f'Burned {f_["year"]} · {f_["pct_class7"]}%') for f_ in fire_]
numof = dict(zip(g.Name, g.num))
otext(RX, y, 'ALTERED GROVES', CINZ('SemiBold', 10), color=RUST_D)
ov.plot([RX, RR], [y - 0.06, y - 0.06], color=RUST, lw=0.5, alpha=.7)
y -= ROWH + 0.02
for nm_, det_ in ALT:
    ov.add_patch(Circle((RX + 0.1, y + 0.03), 0.066, fc=HALO, ec=RUST_D, lw=0.7))
    ov.text(RX + 0.1, y + 0.03 - 0.004, str(numof[nm_]), fontproperties=CINZ('SemiBold', 5.4), color=RUST_D, ha='center', va='center')
    otext(RX + 0.26, y, nm_, CORM('SemiBold', 10), color=INK)
    otext(RR, y, det_, CORM('Medium', 10), color=INK2, ha='right')
    y -= ROWH
y -= 0.1
blurb2 = f'Heavily logged: most old growth removed by logging. Burned: severe fire, with 75% or more of tree basal area lost, across at least {FIRE_MIN}% of the grove.'
lines2 = wrap(blurb2, lambda s_: CORM('Medium', s_), 10.5, RW - 0.3)
bh2 = 0.27 + 0.178 * len(lines2) - 0.02
ov.add_patch(Rectangle((RX, y - bh2), RW, bh2, fc=HALO, ec=INK, lw=0.7, alpha=0.55))
yy = y - 0.27
for ln_ in lines2:
    otext(RX + 0.14, yy, ln_, CORM('Medium', 10.5), color=INK2); yy -= 0.178
y = y - bh2 - 0.3
def draw_habitat(y):
    # habitat key
    otext(RX, y, 'HABITAT', CINZ('Bold', 12), color=INK)
    ov.plot([RX, RR], [y - 0.1, y - 0.1], color=INK, lw=0.8)
    y -= 0.38
    gl = json.load(open(D + 'proc/veg_groups.json'))
    items_ = [(terrain.VEG_COL[gid], lab) for gid, lab in gl if gid not in (13, 14, 8)] + [(terrain.VEG_COL[8], 'Sagebrush & desert scrub')]
    ncol = 2 if P22 else 1; per = (len(items_) + ncol - 1) // ncol
    for k_, (col_, lab) in enumerate(items_):
        x0 = RX + (k_ // per) * (RW / 2); yk = y - (k_ % per) * 0.215
        ov.add_patch(Rectangle((x0, yk - 0.035), 0.32, 0.15, fc=col_, ec=INK2, lw=0.4))
        otext(x0 + 0.46, yk, lab, CORM('Medium', 10.5), color=INK)
    return y - per * 0.215

def draw_key(y):
    # symbol key (two columns)
    otext(RX, y, 'MAP KEY', CINZ('Bold', 12), color=INK); ov.plot([RX, RR], [y - 0.1, y - 0.1], color=INK, lw=0.8)
    y -= 0.4
    def _badge(x, yv): ov.add_patch(Circle((x, yv), 0.08, fc=HALO, ec=RUST_D, lw=0.8)); ov.text(x, yv - 0.004, '7', fontproperties=CINZ('SemiBold', 6), color=RUST_D, ha='center', va='center')
    KEY = [(lambda x, yv: ov.add_patch(Rectangle((x - 0.14, yv - 0.045), 0.28, 0.09, fc=RUST, ec=RUST_D, lw=0.6)), 'Sequoia grove'),
           (_badge, 'Grove number'),
           (lambda x, yv: ov.plot([x], [yv], marker='D', ms=6, mfc=RUST, mec=HALO, mew=1.0), 'Stoic tree'),
           (lambda x, yv: ov.plot([x - 0.16, x + 0.16], [yv, yv], color='#46778B', lw=1.6), 'River / creek'),
           (lambda x, yv: ov.add_patch(Rectangle((x - 0.14, yv - 0.05), 0.28, 0.1, fc='#8FB4C1', ec='#4F7C8F', lw=0.6)), 'Reservoir'),
           (lambda x, yv: ov.plot([x - 0.16, x + 0.16], [yv, yv], color='#243A22', lw=1.5, ls=(0, (5, 1.6, 1, 1.6))), 'National park'),
           (lambda x, yv: ov.plot([x - 0.16, x + 0.16], [yv, yv], color='#6E4420', lw=1.2, ls=(0, (3, 2))), 'National monument'),
           (lambda x, yv: ov.plot([x - 0.16, x + 0.16], [yv, yv], color='#38482F', lw=1.0, ls=(0, (1, 2))), 'Wilderness'),
           (lambda x, yv: ov.plot([x - 0.16, x + 0.16], [yv, yv], color=ROAD_COL, lw=1.3), 'Highway / road'),
           (lambda x, yv: ov.plot([x], [yv], marker='^', ms=6.5, mfc='#4A3A26', mec=HALO, mew=0.8), 'Peak'),
           (lambda x, yv: ov.plot([x], [yv], marker='o', ms=4, mfc='#F0E6CF', mec='#3A2D1B', mew=0.9), 'Community')]
    for k, (sym, txt) in enumerate(KEY):
        cxk = RX + (k % 2) * (RW / 2); cyk = y - (k // 2) * 0.27
        sym(cxk + 0.2, cyk + 0.04); otext(cxk + 0.5, cyk, txt, CORM('Medium', 10.5), color=INK)

    return y - ((len(KEY) + 1) // 2 - 1) * 0.27

n_hab = len([1 for gid_, _ in json.load(open(D + 'proc/veg_groups.json')) if gid_ not in (13, 14, 8)]) + 1
H_KEY = 0.4 + ((11 + 1) // 2 - 1) * 0.27 + 0.1; H_HAB = 0.38 + (((n_hab + 1) // 2) if P22 else n_hab) * 0.215
H_SRC = 3.0 if P22 else 0.0
free = (y - 0.05) - MY - H_SRC - H_KEY - H_HAB            # leftover height in the right column, spread evenly
gap_ = max(free / 2, 0.2)
y_key = y - gap_
y_end = draw_key(y_key)
y_hab = y_end - gap_ - 0.2
y_end2 = draw_habitat(y_hab)
print('right column bottom y =', round(y_end2, 2), '  map bottom y =', round(MY, 2))

# ---- footer
src = [('Groves & stoic trees', 'OGS Groves 2023 (92 groves + 4 stoic trees range-wide), compiled by the USDA Forest Service Pacific Southwest Region Mapping & Remote Sensing Team, Sequoia & Kings Canyon NPs, BLM, Save the Redwoods League and UC; hosted by GreenInfo Network. Groves north of Nelder are off this map.'),
       ('Habitat', 'USDA Forest Service Region 5 Existing Vegetation (CALVEG), South Sierra and Central Valley zones; regional dominance types grouped by dominant vegetation. Rock shown is CALVEG “Barren”.'),
       ('Terrain', 'USGS/NASA SRTM 1-arc-second elevation (AWS Terrain Tiles); multidirectional hillshade; elevations are surface heights, ±20 m.'),
       ('Farmland', 'California Department of Water Resources, 2023 Statewide Crop Mapping (final); crop classes shown as greens (crops, orchards, vineyards) and browns (idle and fallow).'),
       ('Fire & logging', 'USDA Forest Service Rapid Assessment of Vegetation Condition after Wildfire (RAVG), annual basal-area change, 2012–2024; logging dates from published grove histories.'),
       ('Hydrography & names', 'USGS National Hydrography Dataset (HU4 1803) and Watershed Boundary Dataset (HUC-8 watersheds); USGS Geographic Names Information System.'),
       ('Roads', 'Caltrans State Highway Network' + (' and Public Road Functional Classification (county roads)' if P22 else '') + '; NPS Sequoia & Kings Canyon road centerlines; USFS Enterprise Data Warehouse National Forest System roads' + (' (paved arterial and collector roads labelled; other roads in sequoia country shown faintly).' if P22 else ' (paved arterial and collector roads).')),
       ('Public lands', 'National Park Service land-resources boundary data; USDA Forest Service Enterprise Data Warehouse (wilderness, Giant Sequoia National Monument).')]
if P22:
    ys = y_end2 - 0.42
    otext(RX, ys, 'SOURCES', CINZ('Bold', 10), color=INK); ov.plot([RX, RR], [ys - 0.08, ys - 0.08], color=INK, lw=0.8); ys -= 0.3
    for a_, b_ in src:
        wl_ = wrap(a_ + ': ' + b_, lambda s_: CORM('Medium', s_), 8.4, RW)
        for li, ln_ in enumerate(wl_):
            if li == 0:
                t0 = otext(RX, ys, a_ + ':', CORM('Bold', 8.4), color=INK); w0 = TextPath((0, 0), a_ + ': ', prop=CORM('Bold', 8.4)).get_extents().width / 72.0
                otext(RX + w0 + 0.03, ys, ln_[len(a_) + 2:], CORM('Medium', 8.4), color=INK2)
            else: otext(RX, ys, ln_, CORM('Medium', 8.4), color=INK2)
            ys -= 0.143
        ys -= 0.035
    print('sources bottom y =', round(ys, 2), ' map bottom y =', round(MY, 2))
    otext(RR, 0.95, 'Projection: UTM Zone 11N (NAD83)  ·  Hillshade az 315°  ·  Map by Peter Caprio  ·  Generated with Claude Code', CORMI('Medium', 9), color=INK2, ha='right')
else:
    FY = 2.45
    ov.plot([MX, RR], [FY + 0.26, FY + 0.26], color=INK, lw=0.7)
    for k, (a, b) in enumerate(src):
        otext(MX, FY - k * 0.2, a + ':', CORM('Bold', 9.5), color=INK)
        wl = wrap(b, lambda s_: CORM('Medium', s_), 9.5, RR - MX - 2.15)
        otext(MX + 2.1, FY - k * 0.2, wl[0] + ('…' if len(wl) > 1 and False else ''), CORM('Medium', 9.5), color=INK2)
        if len(wl) > 1:
            # second line (rare) shifts remaining rows: handled by short sources above
            otext(MX + 2.1, FY - k * 0.2 - 0.15, wl[1], CORM('Medium', 9.5), color=INK2)
    otext(RR, 1.02, 'Projection: UTM Zone 11N (NAD83)  ·  Hillshade az 315°  ·  Map by Peter Caprio  ·  Generated with Claude Code', CORMI('Medium', 10), color=INK2, ha='right')
fig.savefig(OUT, dpi=DPI, facecolor=PAPER)
print('saved', OUT)
