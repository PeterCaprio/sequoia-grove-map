#!/usr/bin/env python3
"""Giant Sequoia Groves of the Southern Sierra Nevada -- wall-art map.
Usage:  python3 02_map.py [dpi] [outfile]
"""
import sys, json, glob, warnings, os
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, Circle, Polygon as MPoly, PathPatch
from matplotlib.path import Path
from matplotlib.textpath import TextPath
from matplotlib.colors import LinearSegmentedColormap
from shapely.geometry import box, Point, LineString, MultiLineString
from shapely.ops import linemerge, unary_union
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from rasterio.features import rasterize
from rasterio.transform import from_origin
import pyogrio
sys.path.insert(0, os.path.dirname(__file__))
import terrain

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
D = ROOT + 'data/'
DPI = int(sys.argv[1]) if len(sys.argv) > 1 else 60
OUT = sys.argv[2] if len(sys.argv) > 2 else ROOT + f'out/preview_{DPI}.png'
CRS = 'EPSG:32611'
M2FT = 3.28084

# ------------------------------------------------------------------ palette
PAPER = '#F3ECD9'; INK = '#2E2A22'; INK2 = '#5A5242'; RUST = '#8E3B1E'; RUST_D = '#5E2410'
WATER = '#6F9AAB'; WATER_D = '#4F7C8F'; WATER_T = '#3F6E82'; FOREST_T = '#33492F'; GOLD = '#B08A3E'
HALO = '#F7F2E4'

# ------------------------------------------------------------------ fonts
FD = ROOT + 'fonts/static/'
def FP(name, size): return FontProperties(fname=FD + name + '.ttf', size=size)
CORM = lambda w, s: FP('Cormorant-' + w, s)
CORMI = lambda w, s: FP('Cormorant-Italic-' + w, s)
CINZ = lambda w, s: FP('Cinzel-' + w, s)
EBG = lambda s: FP('EBGaramond-Regular', s)
PLAY = lambda s: FP('Playfair-Bold', s)
PLAYI = lambda s: FP('Playfair-Italic-Regular', s)

def spaced(t, sp=' '):
    return sp.join(list(t))
def lspace(t, n=1):
    return (' ' * 0 + ' ' * n).join(list(t))

def halo(w=2.2, c=HALO, a=0.9):
    return [pe.withStroke(linewidth=w, foreground=c, alpha=a)]

# ------------------------------------------------------------------ frame & data
fr = json.load(open(D + 'proc/frame.json'))
X0, X1, Y0, Y1 = fr['x0'], fr['x1'], fr['y0'], fr['y1']
W_M, H_M = X1 - X0, Y1 - Y0
dem = np.load(D + 'proc/dem.npy'); RES = 30.0
tfm = from_origin(X0, Y1, RES, RES)
FRAME = box(X0, Y0, X1, Y1)
to_ll = lambda x, y: gpd.GeoSeries([Point(x, y)], crs=CRS).to_crs(4326).iloc[0]
from pyproj import Transformer
T_FWD = Transformer.from_crs(4326, CRS, always_xy=True)
T_INV = Transformer.from_crs(CRS, 4326, always_xy=True)
def ll2xy(lon, lat): return T_FWD.transform(lon, lat)

# page geometry (inches)
PW, PH = 24.0, 36.0
MW = 19.2; MH = MW * H_M / W_M
MX = (PW - MW) / 2; MTOP = 31.3; MY = MTOP - MH
INCH_M = W_M / MW   # metres per inch on the map

# ------------------------------------------------------------------ groves
g = gpd.read_file(D + 'proc/groves.gpkg')
hu8 = gpd.read_file(D + 'proc/hu8.gpkg')
j = gpd.sjoin(g.assign(geometry=g.geometry.representative_point()), hu8[['name', 'geometry']], how='left')
g['hu8'] = j['name'].values
BASIN = {'Upper King': 'Kings River', 'Upper Kaweah': 'Kaweah River', 'Upper Tule': 'Tule River',
         'Upper Kern': 'Kern River & Deer Creek', 'Upper Deer-Upper White': 'Kern River & Deer Creek'}
g['basin'] = g.hu8.map(BASIN)
ORDER = ['Kings River', 'Kaweah River', 'Tule River', 'Kern River & Deer Creek']
g['cy'] = g.geometry.representative_point().y
g['bo'] = g.basin.map({b: i for i, b in enumerate(ORDER)})
g = g.sort_values(['bo', 'cy'], ascending=[True, False]).reset_index(drop=True)
g['num'] = np.arange(1, len(g) + 1)
g['pt'] = g.geometry.representative_point()
g['Name'] = g.Grove_Name.str.strip()
TOTAL_AC = g.Acres.sum(); NG = len(g)
g['is_tree'] = g.Name.str.contains(r'\bTree$', regex=True)
NGR = int((~g.is_tree).sum()); NTR = int(g.is_tree.sum())

# elevation stats weighted by area (pixel-level) for the histogram
bands = np.arange(3500, 9251, 250)  # ft
hist = np.zeros(len(bands) - 1); allz = []
for _, r in g.iterrows():
    m = rasterize([(r.geometry, 1)], out_shape=dem.shape, transform=tfm, all_touched=True).astype(bool)
    zf = dem[m] * M2FT
    zf = zf[~np.isnan(zf)]
    w = r.Acres / max(len(zf), 1)
    h, _ = np.histogram(zf, bins=bands); hist += h * w
    allz.append((zf, np.full(len(zf), w)))
zz = np.concatenate([a for a, _ in allz]); ww = np.concatenate([b for _, b in allz])
o = np.argsort(zz); cz = np.cumsum(ww[o]) / ww.sum()
pct = lambda p: float(zz[o][np.searchsorted(cz, p)])
P5, P10, P50, P90, P95 = [pct(p) for p in (.05, .10, .5, .9, .95)]
ZMIN, ZMAX = float(zz.min()), float(zz.max())
g['emean_ft'] = g.emean * M2FT; g['emed_ft'] = g.emed * M2FT
g['p10_ft'] = g.p10 * M2FT; g['p90_ft'] = g.p90 * M2FT
stats = dict(n=int(NG), acres=float(TOTAL_AC), p5=P5, p10=P10, p50=P50, p90=P90, p95=P95, zmin=ZMIN, zmax=ZMAX,
             low=g.sort_values('emin').iloc[0][['Name', 'emin']].tolist(),
             high=g.sort_values('emax').iloc[-1][['Name', 'emax']].tolist())
json.dump(stats, open(ROOT + 'out/stats.json', 'w'), indent=1, default=str)
print(stats)

# ------------------------------------------------------------------ terrain render
hu4 = pyogrio.read_dataframe(glob.glob(D + 'nhd/x/*.gdb')[0], layer='WBDHU4').to_crs(CRS)
inb = rasterize([(geom, 1) for geom in hu4.geometry], out_shape=dem.shape, transform=tfm).astype(bool)
dry = np.zeros(dem.shape, np.float32)
for r in range(dem.shape[0]):
    cols = np.where(inb[r])[0]
    east = cols.max() if len(cols) else int(dem.shape[1] * 0.60)
    dry[r, east + 6:] = 1.0
dry = gaussian_filter(dry, 14)
rgb, hs = terrain.render(dem, RES, dry=dry)
print('terrain rendered')

# ------------------------------------------------------------------ vector data
flow = gpd.read_file(D + 'proc/flow.gpkg')
water = gpd.read_file(D + 'proc/water.gpkg')
gn = gpd.read_file(D + 'proc/gnis.gpkg')
nps = gpd.read_file(D + 'ctx/nps.geojson').to_crs(CRS)
mon = gpd.read_file(D + 'ctx/onda.geojson').to_crs(CRS)
wild = gpd.read_file(D + 'ctx/wild.geojson').to_crs(CRS)
ca = gpd.read_file(D + 'ctx/ca.geojson').to_crs(4326)

# ------------------------------------------------------------------ figure
fig = plt.figure(figsize=(PW, PH), dpi=DPI, facecolor=PAPER)
# paper grain
rng = np.random.default_rng(3)
gr = gaussian_filter(rng.normal(0, 1, (int(PH * 40), int(PW * 40))), 1.2)
axg = fig.add_axes([0, 0, 1, 1]); axg.axis('off')
axg.imshow(gr, cmap='gray', extent=(0, 1, 0, 1), aspect='auto', alpha=0.045, vmin=-1.5, vmax=1.5, zorder=0)
ov = fig.add_axes([0, 0, 1, 1], facecolor='none'); ov.set_xlim(0, PW); ov.set_ylim(0, PH); ov.axis('off'); ov.set_zorder(20)
ax = fig.add_axes([MX / PW, MY / PH, MW / PW, MH / PH]); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_zorder(5)
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_visible(False)
ax.imshow(rgb, extent=(X0, X1, Y0, Y1), origin='upper', interpolation='lanczos', zorder=0)

# --- contours
zc = gaussian_filter(np.nan_to_num(dem, nan=60), 2.0)[::4, ::4]
xs = X0 + (np.arange(zc.shape[1]) * 4 + 2) * RES; ys = Y1 - (np.arange(zc.shape[0]) * 4 + 2) * RES
ax.contour(xs, ys, zc, levels=np.arange(250, 4500, 250), colors='#4A3A22', linewidths=0.22, alpha=0.16, zorder=1)
ax.contour(xs, ys, zc, levels=np.arange(500, 4500, 1000), colors='#4A3A22', linewidths=0.45, alpha=0.28, zorder=1)

# --- protected-area boundaries
def draw_poly_edges(gdf, color, lw, ls, z=2, alpha=0.9):
    for geom in gdf.geometry:
        for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
            xy = np.array(p.exterior.coords)
            ax.plot(xy[:, 0], xy[:, 1], color=color, lw=lw, ls=ls, alpha=alpha, zorder=z, solid_joinstyle='round')
npsU = nps.copy()
for geom in npsU.geometry:
    pass
# soft interior tint for the national parks
for geom in npsU.geometry:
    for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        ax.add_patch(MPoly(np.array(p.exterior.coords), closed=True, fc='#2F4A2D', ec='none', alpha=0.07, zorder=1.5))
draw_poly_edges(npsU, '#2F4A2D', 1.5 * DPI / 100 if False else 1.6, (0, (6, 2.2, 1.2, 2.2)), z=2.5)
draw_poly_edges(mon, '#7A4E22', 1.25, (0, (3.2, 2.0)), z=2.4)
wild_s = wild[wild.wildernessname.isin(['John Muir Wilderness', 'Golden Trout Wilderness', 'Dinkey Lakes Wilderness',
                                        'Jennie Lakes Wilderness', 'Monarch Wilderness', 'South Sierra Wilderness',
                                        'Domeland Wilderness', 'Kaiser Wilderness'])]
draw_poly_edges(wild_s, '#5B6B49', 0.8, (0, (1.0, 2.2)), z=2.3, alpha=0.9)

# --- water
fl = flow[(flow.ftype.isin([460, 558]))].copy()
fl = fl[~fl.fcode.isin([55800])] if False else fl
fl['nm'] = fl.gnis_name.fillna('')
T1 = ['Kings River', 'Kaweah River', 'Tule River', 'Kern River']
T2 = ['North Fork Kings River', 'Middle Fork Kings River', 'South Fork Kings River', 'Marble Fork Kaweah River',
      'Middle Fork Kaweah River', 'East Fork Kaweah River', 'North Fork Kaweah River', 'South Fork Kaweah River',
      'South Fork Tule River', 'North Fork Tule River', 'North Fork Middle Fork Tule River', 'Dinkey Creek', 'Little Kern River',
      'South Fork Kern River', 'Kern-Kaweah River', 'Deer Creek', 'White River', 'Bubbs Creek', 'Roaring River', 'Mill Creek',
      'South Branch Tule River', 'North Branch Tule River', 'South Fork Middle Fork Tule River', 'Rancheria Creek', 'Big Creek']
tier = np.where(fl.nm.isin(T1), 1, np.where(fl.nm.isin(T2), 2, 3))
fl['tier'] = tier
keep3 = (fl.tier == 3) & ((fl.fcode == 46006) | (fl.nm != '')) & (fl.lengthkm > 0.6)
fl = fl[(fl.tier < 3) | keep3]
for t, lw, a in [(3, 0.30, 0.75), (2, 0.75, 0.95), (1, 1.25, 1.0)]:
    sub = fl[fl.tier == t]
    # drop valley artifacts (canal-like names)
    sub = sub[~sub.nm.str.contains('Ditch|Canal|Slough|Wasteway|Drain|Lateral|Flume|Aqueduct', regex=True)]
    for geom in sub.geometry:
        for ln in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
            xy = np.array(ln.coords)
            ax.plot(xy[:, 0], xy[:, 1], color=WATER_D if t > 1 else '#46778B', lw=lw, alpha=a, zorder=3,
                    solid_capstyle='round', solid_joinstyle='round')
wb = water[(water.areasqkm > 0.04) & (water.ftype.isin([390, 436]))]
for geom in wb.geometry:
    for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        ax.add_patch(MPoly(np.array(p.exterior.coords)[:, :2], closed=True, fc='#8FB4C1', ec='#4F7C8F', lw=0.5, zorder=3.2))

# ------------------------------------------------------------------ groves on map
for _, r in g.iterrows():
    geoms = r.geometry.geoms if r.geometry.geom_type.startswith('Multi') else [r.geometry]
    for p in geoms:
        poly = np.array(p.exterior.coords)
        ax.add_patch(MPoly(poly, closed=True, fc=RUST, ec=HALO, lw=1.7, zorder=6, joinstyle='round', alpha=1.0))
        ax.add_patch(MPoly(poly, closed=True, fc=RUST, ec=RUST_D, lw=0.35, zorder=6.1, joinstyle='round'))
# small groves: ring marker so they are visible at poster scale
for _, r in g.iterrows():
    if r.Acres < 220:
        ax.add_patch(Circle((r.pt.x, r.pt.y), 360 if r.Acres > 8 else 280, fc='none', ec=RUST, lw=1.0, zorder=5.9, alpha=0.95))

# ------------------------------------------------------------------ label placement helpers
fig.canvas.draw()
REN = fig.canvas.get_renderer()
placed = []      # display-space bboxes
def bb_of(t, pad=1.5):
    b = t.get_window_extent(REN); return (b.x0 - pad, b.y0 - pad, b.x1 + pad, b.y1 + pad)
def hit(b, pool=None):
    for q in (pool if pool is not None else placed):
        if not (b[2] < q[0] or b[0] > q[2] or b[3] < q[1] or b[1] > q[3]): return True
    return False
def in_map(b):
    p0 = ax.transData.transform((X0, Y0)); p1 = ax.transData.transform((X1, Y1))
    m = 6
    return b[0] > p0[0] + m and b[2] < p1[0] - m and b[1] > p0[1] + m and b[3] < p1[1] - m
def inch2d(di):  # inches -> data metres
    return di * INCH_M
def put(x, y, s, font, color=INK, cands=None, halo_w=2.4, z=12, ha='left', va='center', ls='normal', rot=0, force=False,
        mark_r=0.0, **kw):
    """place text near (x,y) trying several offsets (in inches); registers its bbox."""
    cands = cands or [(0.09, 0.0, 'left', 'center'), (-0.09, 0.0, 'right', 'center'), (0.0, 0.1, 'center', 'bottom'),
                      (0.0, -0.1, 'center', 'top'), (0.09, 0.09, 'left', 'bottom'), (-0.09, 0.09, 'right', 'bottom'),
                      (0.09, -0.09, 'left', 'top'), (-0.09, -0.09, 'right', 'top'),
                      (0.2, 0.0, 'left', 'center'), (-0.2, 0.0, 'right', 'center'), (0.0, 0.2, 'center', 'bottom'), (0.0, -0.2, 'center', 'top')]
    best = None
    for dx, dy, h, v in cands:
        t = ax.text(x + inch2d(dx), y + inch2d(dy), s, fontproperties=font, color=color, ha=h, va=v, zorder=z, rotation=rot,
                    path_effects=halo(halo_w), clip_on=False, **kw)
        b = bb_of(t)
        if in_map(b) and not hit(b):
            placed.append(b); return t
        t.remove()
        if best is None: best = (dx, dy, h, v)
    if force:
        dx, dy, h, v = best
        t = ax.text(x + inch2d(dx), y + inch2d(dy), s, fontproperties=font, color=color, ha=h, va=v, zorder=z, rotation=rot,
                    path_effects=halo(halo_w), clip_on=False, **kw)
        placed.append(bb_of(t)); return t
    return None
def reserve(x, y, r_in):
    p = ax.transData.transform((x, y)); r = r_in * DPI
    placed.append((p[0] - r, p[1] - r, p[0] + r, p[1] + r))

# ------------------------------------------------------------------ text along a path
def text_on_path(xy, s, font, color, off_in=0.0, halo_w=2.0, z=11, track=0.0):
    """xy: Nx2 polyline in data (m), left-to-right. Draws each glyph rotated along the path."""
    size = font.get_size()
    path = np.vstack([[0, 0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))[:, None].repeat(2, 1) * 0]) if False else None
    seg = np.hypot(*np.diff(xy, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    tp = lambda t: TextPath((0, 0), t, prop=font).get_extents().width * (1.0)  # points at font size
    # advance of prefix (includes kerning) in inches
    pt_to_m = INCH_M / 72.0
    adv = [TextPath((0, 0), s[:i] + 'x', prop=font).get_extents().width - TextPath((0, 0), 'x', prop=font).get_extents().width
           for i in range(len(s))]
    total = (TextPath((0, 0), s, prop=font).get_extents().width + track * (len(s) - 1)) * pt_to_m
    if total > cum[-1]:
        print('  len', round(total), round(cum[-1]), len(xy)); return None
    start = (cum[-1] - total) / 2
    out = []
    for i, ch in enumerate(s):
        if ch == ' ': continue
        d = start + (adv[i] + track * i) * pt_to_m
        cw = TextPath((0, 0), ch, prop=font).get_extents().width * pt_to_m
        dc = d + cw / 2
        x = np.interp(dc, cum, xy[:, 0]); y = np.interp(dc, cum, xy[:, 1])
        i0 = np.searchsorted(cum, dc); i0 = min(max(i0, 1), len(cum) - 1)
        ang = np.degrees(np.arctan2(xy[i0, 1] - xy[i0 - 1, 1], xy[i0, 0] - xy[i0 - 1, 0]))
        nx, ny = -np.sin(np.radians(ang)), np.cos(np.radians(ang))
        x += nx * off_in * INCH_M; y += ny * off_in * INCH_M
        t = ax.text(x, y, ch, fontproperties=font, color=color, rotation=ang, rotation_mode='anchor', ha='center', va='center',
                    zorder=z, path_effects=halo(halo_w, HALO, 0.85), clip_on=True)
        out.append(t)
    return out
def clear_of_labels(seg, pad=5):
    pts = ax.transData.transform(seg[::3])
    for px, py in pts:
        for q in placed:
            if q[0] - pad < px < q[2] + pad and q[1] - pad < py < q[3] + pad: return False
    return True
def best_path(lines, need_m, margin_m=5000, maxang=62, avoid=True):
    geoms = []
    for ln in lines:
        geoms += list(ln.geoms) if ln.geom_type.startswith('Multi') else [ln]
    mg = linemerge(unary_union(geoms))
    parts = list(mg.geoms) if mg.geom_type == 'MultiLineString' else [mg]
    inner = box(X0 + margin_m, Y0 + margin_m, X1 - margin_m, Y1 - margin_m)
    best = None
    for p in parts:
        if p.length < need_m * 1.02: continue
        n = int(p.length // 150)
        pts = np.array([p.interpolate(i * p.length / n).coords[0] for i in range(n + 1)])
        pts[:, 0] = gaussian_filter1d(pts[:, 0], 7, mode='nearest'); pts[:, 1] = gaussian_filter1d(pts[:, 1], 7, mode='nearest')
        cs_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        if cs_[-1] < need_m: continue
        u = np.arange(0, cs_[-1], 150.0)
        pts = np.c_[np.interp(u, cs_, pts[:, 0]), np.interp(u, cs_, pts[:, 1])]
        step = 150.0; w = int(need_m / step) + 2
        for s0 in range(0, len(pts) - w, 4):
            seg = pts[s0:s0 + w]
            if not all(inner.contains(Point(q)) for q in seg[::6]): continue
            d = np.diff(seg, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
            turn = np.abs(np.diff(a)).sum() + np.ptp(a) * 2
            if abs(np.degrees(np.median(a)) % 360 - 180) < 0.0: pass
            dirx = seg[-1, 0] - seg[0, 0]; diry = seg[-1, 1] - seg[0, 1]
            if abs(dirx) < 0.35 * abs(diry): dirx = diry   # near-vertical: read bottom-to-top
            if dirx < 0: seg = seg[::-1]; d = np.diff(seg, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
            if abs(np.degrees(a).mean()) > maxang: continue
            if avoid and not clear_of_labels(seg): continue
            # reject windows lying on reservoirs/groves
            score = turn
            if best is None or score < best[0]: best = (score, seg.copy())
    return None if best is None else best[1]

# ------------------------------------------------------------------ geographic labels
fl2 = flow[flow.gnis_name.notna()]
def river_label(name, size, track=0.0, off=0.07, italic=True, color=WATER_T, label=None, need_extra=1.06, must=False, maxang=62):
    sub = fl2[(fl2.gnis_name == name)]
    if not len(sub): print('no river', name); return
    lab = label or name
    fnt = CORMI('Medium', size) if italic else CORM('SemiBold', size)
    w_m = (TextPath((0, 0), lab, prop=fnt).get_extents().width + track * (len(lab) - 1)) * INCH_M / 72.0
    seg = best_path(list(sub.geometry), w_m * need_extra, maxang=maxang)
    if seg is None and not must:      # try a shorter / smaller version before giving up
        alts = [(name.replace(' River', '').replace(' Creek', ''), size), (name.replace(' River', '').replace(' Creek', ''), size - 1.2)]
        if 'Fork' in name: alts.append((' '.join(name.split()[:2]), size - 0.5))
        for lab2, size2 in alts:
            fnt2 = CORMI('Medium', size2)
            w2 = (TextPath((0, 0), lab2, prop=fnt2).get_extents().width + track * (len(lab2) - 1)) * INCH_M / 72.0
            seg = best_path(list(sub.geometry), w2 * need_extra, maxang=75)
            if seg is not None: lab, fnt = lab2, fnt2; break
    if seg is None and must: seg = best_path(list(sub.geometry), w_m * need_extra, avoid=False, maxang=maxang)
    if seg is None: print('no path for', name); return
    out = text_on_path(seg, lab, fnt, color, off_in=off, track=track)
    if out:
        for t in out: placed.append(bb_of(t, 0))
    else: print('too long', name)

# peaks
PEAKS = [('Mount Whitney', 'Mount Whitney', 14505), ('Mount Langley', 'Mount Langley', 14032), ('Mount Tyndall', 'Mount Tyndall', 14019),
         ('Mount Williamson', 'Mount Williamson', 14379), ('Mount Brewer', 'Mount Brewer', 13570),
         ('Mount Kaweah', 'Mount Kaweah', 13807), ('Mount Goddard', 'Mount Goddard', 13568), ('Alta Peak', 'Alta Peak', 11204),
         ('Moro Rock', 'Moro Rock', 6725), ('Mount Silliman', 'Mount Silliman', 11188), ('Olancha Peak', 'Olancha Peak', 12123),
         ('Triple Divide Peak', 'Triple Divide Peak', 12634), ('Homers Nose', 'Homers Nose', None), ('Buck Rock', 'Buck Rock', None),
         ('Spanish Mountain', 'Spanish Mountain', None), ('Mount Eisen', 'Mount Eisen', None), ('Mount Stewart', 'Mount Stewart', None),
         ('Table Mountain', 'Table Mountain', None), ('Mount Hutchings', 'Mount Hutchings', None),
         ('Lone Pine Peak', 'Lone Pine Peak', None), ('Jordan Peak', 'Jordan Peak', None), ('Sirretta Peak', 'Sirretta Peak', None),
         ('Kern Peak', 'Kern Peak', None), ('The Needles', 'The Needles', None), ('Tehipite Dome', 'Tehipite Dome', None),
         ('Dome Rock', 'Dome Rock', None)]
sm = gn[gn.feature_class == 'Summit']
def lookup(nm, lonlat=None):
    c = sm[sm.feature_name == nm]
    if len(c) > 1:
        c = c[(c.lat > 35.75) & (c.lat < 37.2) & (c.lon > -119.45) & (c.lon < -117.8)]
        if nm == 'Table Mountain': c = c[c.county_name == 'Tulare'][c.lat > 36.5]
        if nm == 'Dome Rock': c = c[c.lat > 36.0][c.lat < 36.1]
    return None if not len(c) else c.iloc[0].geometry
# --------------------------------------------------------------- grove badges (relaxed placement)
BR = 0.092  # badge radius in inches
anch = np.array([[p.x, p.y] for p in g.pt]); pos = anch.copy().astype(float)
rM = BR * INCH_M
rng2 = np.random.default_rng(5)
for it in range(600):
    mv = np.zeros_like(pos)
    for i in range(len(pos)):
        d = pos - pos[i]; dist = np.hypot(d[:, 0], d[:, 1]); dist[i] = 1e9
        close = dist < rM * 2.35
        for k in np.where(close)[0]:
            push = (pos[i] - pos[k]) / max(dist[k], 1) * (rM * 2.35 - dist[k]) * 0.5
            mv[i] += push
        # spring back towards anchor (weak) so leaders stay short
        mv[i] += (anch[i] - pos[i]) * 0.02
    pos += mv
    if np.abs(mv).max() < 3: break
g['bx'] = pos[:, 0]; g['by'] = pos[:, 1]
# leaders + badges
for _, r in g.iterrows():
    dd = np.hypot(r.bx - r.pt.x, r.by - r.pt.y)
    if dd > rM * 1.05:
        ax.plot([r.pt.x, r.bx], [r.pt.y, r.by], color=RUST_D, lw=0.55, zorder=7)
        ax.add_patch(Circle((r.pt.x, r.pt.y), 120, fc=RUST_D, ec=HALO, lw=0.4, zorder=7.1))
for _, r in g.iterrows():
    ax.add_patch(Circle((r.bx, r.by), rM, fc=HALO, ec=RUST_D, lw=0.9, zorder=8))
    ax.text(r.bx, r.by - rM * 0.04, str(r.num), fontproperties=CINZ('SemiBold', 6.0 if r.num < 100 else 5), color=RUST_D,
            ha='center', va='center', zorder=9)
    reserve(r.bx, r.by, BR * 1.15)
for _, r in g.iterrows():  # reserve footprint of larger groves
    if r.Acres > 150: reserve(r.pt.x, r.pt.y, 0.1)

# ---- named labels for the most important groves
NAMED = g[(g.Acres >= 800) | g.Name.isin(['General Grant', 'Big Stump', 'Muir', 'Kennedy', 'Redhill', 'Peyrone', 'Alder Creek', 'Middle Tule', 'Eden Creek', 'Castle Creek', 'South Fork'])]
for _, r in NAMED.iterrows():
    fnt = CORMI('SemiBold', 11.5)
    put(r.bx, r.by, r.Name + ' Grove' if False else r.Name, fnt, color=RUST_D, halo_w=2.8,
        cands=[(BR + 0.07, 0, 'left', 'center'), (-BR - 0.07, 0, 'right', 'center'), (0, BR + 0.07, 'center', 'bottom'), (0, -BR - 0.07, 'center', 'top'),
               (BR + .05, BR + .05, 'left', 'bottom'), (-BR - .05, BR + .05, 'right', 'bottom'), (BR + .05, -BR - .05, 'left', 'top'), (-BR - .05, -BR - .05, 'right', 'top')], force=True)

# ---- peaks
for key, label, ft in PEAKS:
    pt = lookup(key)
    if pt is None: print('peak not found', key); continue
    ax.plot(pt.x, pt.y, marker='^', ms=6.2, mfc='#4A3A26', mec=HALO, mew=0.8, zorder=10)
    reserve(pt.x, pt.y, 0.09)
    s = label if ft is None else label
    lft = [(-0.1, 0, 'right', 'center'), (0.1, 0.0, 'left', 'center')] if key in ('Moro Rock',) else [(0.1, 0.0, 'left', 'center'), (-0.1, 0, 'right', 'center')]
    t = put(pt.x, pt.y, s, CORM('SemiBold', 11), color='#3A2D1B', cands=lft + [ (-0.1, 0, 'right', 'center'), (0.0, 0.12, 'center', 'bottom'),
                                                                     (0.0, -0.12, 'center', 'top'), (0.1, 0.1, 'left', 'bottom'), (-0.1, 0.1, 'right', 'bottom')],
            force=True)
    if t is not None and ft is not None:
        bx = t.get_window_extent(REN)
        inv = ax.transData.inverted(); cx = inv.transform(((bx.x0 + bx.x1) / 2, bx.y0))
        t2 = ax.text(cx[0], cx[1] - inch2d(0.015), f'{ft:,} ft', fontproperties=CORMI('Medium', 9), color='#5A4A33', ha='center', va='top', zorder=12,
                     path_effects=halo(2.2), clip_on=False)
        placed.append(bb_of(t2))

# ---- communities
CITY = ['Visalia', 'Porterville', 'Lone Pine', 'Exeter', 'Woodlake', 'Lindsay', 'Dinuba', 'Orange Cove', 'Tulare', 'Independence']
TOWN = ['Three Rivers', 'Springville', 'Shaver Lake', 'Dinkey Creek', 'Miramonte', 'Badger', 'Pinehurst', 'Dunlap', 'Wilsonia', 'Grant Grove Village',
        'Cedar Grove', 'Camp Nelson', 'Johnsondale', 'Ponderosa', 'Posey', 'California Hot Springs', 'Mineral King', 'Olancha', 'Lemon Cove',
        'Terra Bella', 'Cartago', 'Aberdeen', 'Whitney Portal', 'Hume', 'Alder Springs', 'Roads End', 'Sugarloaf Village', 'Mountain Home']
pp = gn[gn.feature_class == 'Populated Place']
def town(nm, big=False):
    c = pp[pp.feature_name == nm]
    if nm == 'Dinkey Creek': c = c[c.county_name == 'Fresno']
    if nm == 'Hume': c = c
    if not len(c): print('no town', nm); return
    p = c.iloc[0].geometry
    if big:
        ax.plot(p.x, p.y, marker='s', ms=5.2, mfc='#3A2D1B', mec=HALO, mew=0.9, zorder=10)
        reserve(p.x, p.y, 0.08)
        put(p.x, p.y, spaced(nm.upper(), ' '), CINZ('SemiBold', 9), color='#2C2418',
            cands=[(0.1, 0, 'left', 'center'), (-0.1, 0, 'right', 'center'), (0, 0.11, 'center', 'bottom'), (0, -0.11, 'center', 'top')], force=True)
    else:
        ax.plot(p.x, p.y, marker='o', ms=3.6, mfc='#F0E6CF', mec='#3A2D1B', mew=0.9, zorder=10)
        reserve(p.x, p.y, 0.06)
        put(p.x, p.y, nm, CORM('Medium', 10.5), color='#2C2418',
            cands=[(0.07, 0, 'left', 'center'), (-0.07, 0, 'right', 'center'), (0, 0.09, 'center', 'bottom'), (0, -0.09, 'center', 'top'),
                   (0.07, 0.07, 'left', 'bottom'), (-0.07, 0.07, 'right', 'bottom'), (0.07, -0.07, 'left', 'top'), (-0.07, -0.07, 'right', 'top')])
for nm in CITY: town(nm, True)
# manual Sequoia NP villages
for nm, lon, lat in [('Lodgepole', -118.7186, 36.6049), ('Giant Forest Village', -118.7686, 36.5614)]:
    x, y = ll2xy(lon, lat)
    ax.plot(x, y, marker='o', ms=3.6, mfc='#F0E6CF', mec='#3A2D1B', mew=0.9, zorder=10); reserve(x, y, 0.06)
    put(x, y, nm, CORM('Medium', 10.5), color='#2C2418')
for nm in TOWN: town(nm)

# ---- regional / designation labels (letterspaced, collision-aware)
def area_try(cands, lines, font, color, rot=0, nsp=1, alpha=1.0, halo_w=2.4, sp='\u2009'):
    txt = '\n'.join((sp * nsp).join(list(l)) for l in lines)
    for k, (lon, lat) in enumerate(cands):
        x, y = ll2xy(lon, lat)
        t = ax.text(x, y, txt, fontproperties=font, color=color, ha='center', va='center', rotation=rot, zorder=11, alpha=alpha,
                    path_effects=halo(halo_w, HALO, 0.55) if halo_w else None, clip_on=True, linespacing=1.25)
        b = bb_of(t, 3)
        if in_map(b) and not hit(b):
            placed.append(b); return True
        t.remove()
    lon, lat = cands[0]; x, y = ll2xy(lon, lat)
    t = ax.text(x, y, txt, fontproperties=font, color=color, ha='center', va='center', rotation=rot, zorder=11, alpha=alpha,
                path_effects=halo(halo_w, HALO, 0.55) if halo_w else None, clip_on=True, linespacing=1.25)
    placed.append(bb_of(t, 3)); print('forced area label', lines[0]); return False
GREEN = '#27401F'; BROWN = '#6B4218'; WILD = '#44563A'; TERR = '#4B4637'
area_try([(-118.52, 36.97), (-118.45, 36.92), (-118.58, 36.88)], ['KINGS CANYON NATIONAL PARK'], CINZ('SemiBold', 13.5), GREEN, rot=-12, nsp=2)
area_try([(-118.49, 36.50), (-118.47, 36.44), (-118.50, 36.40), (-118.46, 36.56)], ['GREAT WESTERN DIVIDE'], CINZ('Medium', 10), TERR, rot=80, alpha=0.9)
area_try([(-118.45, 36.385), (-118.40, 36.45), (-118.50, 36.33), (-118.42, 36.28)], ['SEQUOIA', 'NATIONAL PARK'], CINZ('SemiBold', 13.5), GREEN, nsp=2)
area_try([(-118.95, 36.90), (-118.98, 36.94), (-118.90, 36.84), (-118.99, 36.82)], ['GIANT SEQUOIA', 'NATIONAL MONUMENT'], CINZ('Medium', 10), BROWN)
area_try([(-118.80, 35.995), (-118.84, 36.07), (-118.78, 35.93), (-118.95, 36.12), (-118.70, 35.86)], ['GIANT SEQUOIA', 'NATIONAL MONUMENT'], CINZ('Medium', 10), BROWN)
area_try([(-118.33, 36.22), (-118.30, 36.17), (-118.36, 36.26)], ['GOLDEN TROUT', 'WILDERNESS'], CORMI('SemiBold', 12), WILD)
area_try([(-118.36, 36.82), (-118.40, 36.78)], ['JOHN MUIR WILDERNESS'], CORMI('SemiBold', 12), WILD, rot=-28)
area_try([(-118.98, 36.585), (-118.96, 36.60), (-118.99, 36.55)], ['JENNIE LAKES', 'WILDERNESS'], CORMI('SemiBold', 10), WILD)
area_try([(-119.23, 36.42)], ['SAN JOAQUIN', 'VALLEY'], CINZ('Medium', 15), '#8A7B52', nsp=2, alpha=0.85, halo_w=0)
area_try([(-118.12, 36.75)], ['OWENS VALLEY'], CINZ('Medium', 16), '#7C6D44', rot=-76, nsp=3, alpha=0.9, halo_w=0)
area_try([(-117.93, 36.60), (-117.95, 36.55)], ['INYO MOUNTAINS'], CINZ('Medium', 12), '#6D6048', rot=-70, nsp=3, alpha=0.9)
area_try([(-118.0, 36.38), (-117.98, 36.33)], ['COSO RANGE'], CINZ('Medium', 10), '#6D6048', rot=-72, nsp=2, alpha=.9)
area_try([(-118.26, 36.04), (-118.30, 36.01), (-118.22, 36.08)], ['KERN PLATEAU'], CINZ('Medium', 12), WILD, nsp=3, alpha=.9)
area_try([(-118.20, 37.07), (-118.25, 37.10)], ['SIERRA CREST'], CINZ('Medium', 10), TERR, rot=-56, nsp=3, alpha=.9)

# ---- rivers
for nm, sz, tr, off in [('Kings River', 15, 4.5, 0.09), ('Kaweah River', 14, 4.0, 0.09), ('Tule River', 14, 4.0, 0.09), ('Kern River', 14, 4.0, 0.09),
                        ('North Fork Kings River', 11, 0.6, 0.07), ('Middle Fork Kings River', 11, 0.6, 0.07), ('South Fork Kings River', 11, 0.6, 0.07),
                        ('Marble Fork Kaweah River', 10, 0.4, 0.06), ('Middle Fork Kaweah River', 10, 0.4, 0.06),
                        ('East Fork Kaweah River', 10, 0.4, 0.06), ('North Fork Kaweah River', 10, 0.4, 0.06), ('South Fork Kaweah River', 10, 0.4, 0.06),
                        ('South Fork Tule River', 10, 0.4, 0.06), ('Little Kern River', 10, 0.4, 0.06), ('South Fork Kern River', 11, 0.6, 0.07),
                        ('Dinkey Creek', 10, 0.4, 0.06), ('Deer Creek', 10, 0.4, 0.06), ('White River', 10, 0.4, 0.06),
                        ('Bubbs Creek', 9.5, 0.3, 0.06), ('Roaring River', 9.5, 0.3, 0.06), ('Kern-Kaweah River', 9.5, 0.3, 0.06),
                        ('Mill Creek', 9.5, 0.3, 0.06), ('North Fork Tule River', 9.5, 0.3, 0.06), ('Big Creek', 9.5, 0.3, 0.06)]:
    river_label(nm, sz, tr, off, must=nm in ('Kings River', 'Kaweah River', 'Tule River', 'Kern River'), maxang=89 if nm in ('Kern River', 'South Fork Kern River', 'Little Kern River') else 62)

# reservoirs labels
for nm, lab in [('Pine Flat Lake', 'Pine Flat Lake'), ('Lake Kaweah', 'Lake Kaweah'), ('Lake Success', 'Lake Success'),
                ('Courtright Reservoir', 'Courtright Res.'), ('Wishon Reservoir', 'Wishon Res.'), ('Hume Lake', 'Hume Lake'),
                ('Isabella Lake', 'Lake Isabella')]:
    s = water[water.gnis_name == nm].sort_values('areasqkm')
    if len(s):
        c = s.iloc[-1].geometry.representative_point()
        put(c.x, c.y, lab, CORMI('Medium', 10), color=WATER_T, force=False,
            cands=[(0.1, 0.0, 'left', 'center'), (-0.1, 0, 'right', 'center'), (0, 0.1, 'center', 'bottom'), (0, -0.1, 'center', 'top')])

# ---------------------------------------------------------------- graticule / neatline on map
ax.add_patch(Rectangle((X0, Y0), W_M, H_M, fc='none', ec=INK, lw=1.6, zorder=30, clip_on=False))
def ticks():
    lat_lo, lat_hi = 35.7, 37.3
    # parallels crossing left/right edges, meridians crossing top/bottom edges
    lons = np.linspace(-119.6, -117.7, 400); lats = np.linspace(lat_lo, lat_hi, 400)
    for la in np.arange(35.8333, 37.21, 1 / 6):
        xs_, ys_ = T_FWD.transform(lons, np.full_like(lons, la))
        for edge_x, sgn in ((X0, -1), (X1, 1)):
            if np.all(np.diff(xs_) > 0):
                yv = np.interp(edge_x, xs_, ys_)
                if Y0 < yv < Y1:
                    major = abs(la * 2 - round(la * 2)) < 1e-6
                    L = 0.17 if major else 0.09
                    ax.plot([edge_x, edge_x + sgn * inch2d(L)], [yv, yv], color=INK, lw=1.0, clip_on=False, zorder=31)
                    if major:
                        tm = int(round(la * 60)); d, m = tm // 60, tm % 60
                        ax.text(edge_x + sgn * inch2d(0.24), yv, f"{d}°{m:02d}′N", fontproperties=CORM('Medium', 10.5), color=INK, ha='right' if sgn < 0 else 'left',
                                va='center', rotation=90 if False else 0, clip_on=False, zorder=31)
    for lo in np.arange(-119.5, -117.7, 1 / 6):
        xs_, ys_ = T_FWD.transform(np.full_like(lats, lo), lats)
        for edge_y, sgn in ((Y0, -1), (Y1, 1)):
            xv = np.interp(edge_y, ys_, xs_)
            if X0 < xv < X1:
                major = abs(lo * 2 - round(lo * 2)) < 1e-6
                L = 0.17 if major else 0.09
                ax.plot([xv, xv], [edge_y, edge_y + sgn * inch2d(L)], color=INK, lw=1.0, clip_on=False, zorder=31)
                if major:
                    tm = int(round(abs(lo) * 60)); d, m = tm // 60, tm % 60
                    ax.text(xv, edge_y + sgn * inch2d(0.26), f"{d}°{m:02d}′W", fontproperties=CORM('Medium', 10.5), color=INK, ha='center',
                            va='top' if sgn < 0 else 'bottom', clip_on=False, zorder=31)
ticks()
# ------------------------------------------------------------------ cross-section transect line on map
YT = ll2xy(-118.2924, 36.5786)[1]
ax.plot([X0, X1], [YT, YT], color=INK, lw=0.8, ls=(0, (7, 3)), zorder=9, alpha=.7)
for xx, lab, ha_ in [(X0 + inch2d(0.1), 'A', 'left'), (X1 - inch2d(0.1), 'A′', 'right')]:
    ax.text(xx, YT + inch2d(0.05), lab, fontproperties=CORM('Bold', 16), color=INK, ha=ha_, va='bottom', zorder=31, path_effects=halo(2.4))

# ------------------------------------------------------------------ in-map furniture (scale bar, north arrow, key)
lx, ly = X0 + inch2d(0.35), Y0 + inch2d(0.45)
def km2x(km): return km * 1000.0
seg = 10_000
for i in range(4):
    ax.add_patch(Rectangle((lx + i * seg, ly), seg, inch2d(0.075), fc=INK if i % 2 == 0 else HALO, ec=INK, lw=0.7, zorder=30))
for i in range(5):
    ax.text(lx + i * seg, ly + inch2d(0.13), f'{i * 10}', fontproperties=CORM('SemiBold', 10), color=INK, ha='center', va='bottom', zorder=31, path_effects=halo(2))
ax.text(lx + 4 * seg + inch2d(0.1), ly + inch2d(0.13), 'km', fontproperties=CORMI('Medium', 10), color=INK, ha='left', va='bottom', zorder=31, path_effects=halo(2))
mi = 1609.344
for i in range(3):
    ax.add_patch(Rectangle((lx + i * 10 * mi, ly - inch2d(0.115)), 10 * mi, inch2d(0.075), fc=INK if i % 2 == 0 else HALO, ec=INK, lw=0.7, zorder=30))
for i in range(4):
    ax.text(lx + i * 10 * mi, ly - inch2d(0.15), f'{i * 10}', fontproperties=CORM('SemiBold', 10), color=INK, ha='center', va='top', zorder=31, path_effects=halo(2))
ax.text(lx + 3 * 10 * mi + inch2d(0.1), ly - inch2d(0.15), 'mi', fontproperties=CORMI('Medium', 10), color=INK, ha='left', va='top', zorder=31, path_effects=halo(2))

# north arrow (compass-rose style)
nx_, ny_ = X0 + inch2d(2.55), Y0 + inch2d(0.95); R = inch2d(0.46)
ax.add_patch(MPoly([[nx_, ny_ + R], [nx_ + R * .22, ny_], [nx_, ny_ - R * .28], [nx_ - R * .22, ny_]], closed=True, fc=INK, ec=INK, lw=0.6, zorder=30))
ax.add_patch(MPoly([[nx_, ny_ + R], [nx_ + R * .22, ny_], [nx_, ny_ - R * .04]], closed=True, fc=HALO, ec=INK, lw=0.6, zorder=31))
ax.add_patch(MPoly([[nx_ - R * .62, ny_], [nx_, ny_ + R * .09], [nx_ + R * .62, ny_], [nx_, ny_ - R * .09]], closed=True, fc='none', ec=INK, lw=0.7, zorder=30))
ax.add_patch(Circle((nx_, ny_), R * 0.8, fc='none', ec=INK, lw=0.6, zorder=30))
ax.text(nx_, ny_ + R * 1.12, 'N', fontproperties=CINZ('Bold', 13), color=INK, ha='center', va='bottom', zorder=31, path_effects=halo(2))

fig.canvas.draw()

# ======================================================================= OVERLAY (page, inches)
def otext(x, y, s, font, color=INK, ha='left', va='baseline', **kw):
    return ov.text(x, y, s, fontproperties=font, color=color, ha=ha, va=va, **kw)
# outer border
ov.add_patch(Rectangle((0.45, 0.45), PW - 0.9, PH - 0.9, fc='none', ec=INK, lw=2.6))
ov.add_patch(Rectangle((0.62, 0.62), PW - 1.24, PH - 1.24, fc='none', ec=INK, lw=0.7))

# ---- title block
cx = PW / 2
otext(cx, 34.28, spaced('GIANT SEQUOIA GROVES', '\u200a'), CINZ('Bold', 64), color=INK, ha='center')
otext(cx, 33.34, 'of the Southern Sierra Nevada', CORMI('Medium', 46), color=RUST_D, ha='center')
ov.plot([cx - 4.6, cx - 0.35], [32.8, 32.8], color=INK, lw=0.9); ov.plot([cx + 0.35, cx + 4.6], [32.8, 32.8], color=INK, lw=0.9)
ov.add_patch(MPoly([[cx, 32.88], [cx + .13, 32.8], [cx, 32.72], [cx - .13, 32.8]], closed=True, fc=RUST, ec=RUST, lw=0.5))
otext(cx, 32.33, 'Kings River to Deer Creek  ·  Sequoiadendron giganteum  ·  Tulare, Fresno & Kern Counties, California', CORM('Medium', 20), color=INK2, ha='center')
otext(cx, 31.98, f'{NGR} groves + {NTR} isolated trees  ·  {TOTAL_AC:,.0f} acres  ·  median elevation {P50:,.0f} ft  ·  80% of grove area between {P10:,.0f} and {P90:,.0f} ft', CORMI('Medium', 16.5), color=RUST_D, ha='center')

def bignum(x, y, num, label):
    otext(x, y, num, PLAY(40), color=RUST_D, ha='center')
    otext(x, y - 0.38, label, CORMI('Medium', 16), color=INK2, ha='center')
bignum(3.7, 34.0, f'{NGR}', f'groves + {NTR} stoic trees')
bignum(3.7, 32.75, f'{TOTAL_AC:,.0f}', 'acres of giant sequoia')

# ---- legend / key of groves
LG_TOP = MY - 0.78
otext(MX, LG_TOP, spaced('THE GROVES', ' '), CINZ('Bold', 26), color=INK)
otext(MX + 4.0, LG_TOP + 0.01, 'numbered north to south within each river basin  ·  bars show acreage  ·  † isolated “stoic” tree  ·  elevation = mean surface height (SRTM 1″)',
      CORMI('Medium', 13.5), color=INK2)
ov.plot([MX, MX + MW], [LG_TOP - 0.16, LG_TOP - 0.16], color=INK, lw=1.0)
ncol = 4; colw = MW / ncol; ROWH = 0.16; CAP = 24
rows = []
for b in ORDER:
    sub = g[g.basin == b]
    rows.append(('H', b, len(sub), sub.Acres.sum(), int((~sub.is_tree).sum()), int(sub.is_tree.sum())))
    for _, r in sub.iterrows(): rows.append(('G', r))
# paginate into columns with continuation headers
cols = [[] for _ in range(ncol)]; ci = 0; cur_hdr = None
for rw in rows:
    if rw[0] == 'H': cur_hdr = rw
    if len(cols[ci]) >= CAP:
        ci += 1
        if rw[0] == 'G': cols[ci].append(('C', cur_hdr[1]))
    cols[ci].append(rw)
BARMAX = 0.62
LTOP = LG_TOP - 0.50
for c, items in enumerate(cols):
    x0c = MX + c * colw
    for k, it in enumerate(items):
        y = LTOP - k * ROWH
        if it[0] in ('H', 'C'):
            title = it[1] + (' basin' if it[0] == 'H' else ' (continued)')
            otext(x0c, y - 0.02, title.upper() if it[0] == 'H' else title, CINZ('SemiBold', 11) if it[0] == 'H' else CORMI('Medium', 11), color=RUST_D)
            if it[0] == 'H':
                otext(x0c + colw - 0.25, y - 0.02, f'{it[4]} groves' + (f' + {it[5]} tree' + ('s' if it[5] > 1 else '') if it[5] else '') + f' · {it[3]:,.0f} ac', CORMI('Medium', 11), color=INK2, ha='right')
            ov.plot([x0c, x0c + colw - 0.25], [y - 0.075, y - 0.075], color=RUST, lw=0.5, alpha=.7)
            continue
        r = it[1]
        ov.add_patch(Circle((x0c + 0.1, y + 0.03), 0.068, fc=HALO, ec=RUST_D, lw=0.7))
        ov.text(x0c + 0.1, y + 0.03 - 0.004, str(r.num), fontproperties=CINZ('SemiBold', 5.6), color=RUST_D, ha='center', va='center')
        otext(x0c + 0.26, y, r.Name + (' †' if r.is_tree else ''), CORM('SemiBold', 10.2) if not r.is_tree else CORMI('SemiBold', 10.2), color=INK)
        bw = max(BARMAX * r.Acres / g.Acres.max(), 0.015)
        ov.add_patch(Rectangle((x0c + 2.28, y - 0.005), bw, 0.085, fc=RUST, ec='none', alpha=0.92))
        otext(x0c + 3.78, y, f'{r.Acres:,.0f}' if r.Acres >= 1 else f'{r.Acres:.1f}', CORM('SemiBold', 10.2), color=INK, ha='right')
        otext(x0c + 4.52, y, f'{r.emean_ft:,.0f} ft', CORM('Medium', 10.2), color=INK2, ha='right')
    # column header (once per column)
    hy = LG_TOP - 0.28
    otext(x0c + 3.78, hy, 'ACRES', CINZ('Medium', 7.5), color=INK2, ha='right'); otext(x0c + 4.52, hy, 'MEAN ELEV.', CINZ('Medium', 7.5), color=INK2, ha='right')
    if c < ncol - 1:
        ov.plot([x0c + colw - 0.14] * 2, [LTOP + 0.1, LTOP - CAP * ROWH + 0.02], color=INK, lw=0.4, alpha=.35)

# ---- lower row: cross-section + elevation distribution
LOW_TOP = LTOP - CAP * ROWH - 0.42
LOW_H = 2.1
AX_BOT = LOW_TOP - 0.5 - LOW_H
PROF_W = 11.9
ax_p = fig.add_axes([MX / PW, AX_BOT / PH, PROF_W / PW, LOW_H / PH], facecolor='none')
row = int((Y1 - YT) / RES)
prof = gaussian_filter1d(np.nan_to_num(dem[row - 1:row + 2].mean(axis=0)), 1.2)
dist_km = np.arange(len(prof)) * RES / 1000
ZTOP = 4900
ax_p.set_xlim(0, dist_km[-1]); ax_p.set_ylim(0, ZTOP)
xc = (ll2xy(-118.2924, 36.5786)[0] - X0) / 1000.0     # Sierra crest at Whitney: dry side beyond
polyfull = np.vstack([[0, 0], np.c_[dist_km, prof], [dist_km[-1], 0]])
def grad(tintfn):
    zz_ = np.linspace(0, ZTOP, 400)
    return tintfn(zz_)[::-1][:, None, :] * np.ones((1, 2, 1))
imw = ax_p.imshow(grad(terrain.tint), extent=(0, dist_km[-1], 0, ZTOP), aspect='auto', zorder=1)
imd = ax_p.imshow(grad(terrain.tint_dry), extent=(0, dist_km[-1], 0, ZTOP), aspect='auto', zorder=1)
imw.set_clip_path(MPoly(polyfull, closed=True, transform=ax_p.transData))
dm = dist_km >= xc
polyd = np.vstack([[xc, 0], np.c_[dist_km[dm], prof[dm]], [dist_km[-1], 0]])
imd.set_clip_path(MPoly(polyd, closed=True, transform=ax_p.transData))
# valley margin foothill: crude west (flat) region keeps wet-ramp pale yellow already
ax_p.plot(dist_km, prof, color=INK, lw=1.1, zorder=3)
ax_p.axhspan(P5 / M2FT, P95 / M2FT, color=RUST, alpha=0.17, zorder=2, lw=0)
ax_p.axhspan(P10 / M2FT, P90 / M2FT, color=RUST, alpha=0.22, zorder=2, lw=0)
ax_p.text(dist_km[-1] * 0.012, P50 / M2FT, 'sequoia belt', fontproperties=CORMI('SemiBold', 12.5), color=RUST_D, va='center', zorder=5, path_effects=halo(2))
gm = rasterize([(geom, 1) for geom in g.geometry], out_shape=dem.shape, transform=tfm, all_touched=True).astype(bool)
r0, r1 = max(row - 80, 0), min(row + 80, dem.shape[0])
band = gm[r0:r1].any(axis=0)
ax_p.plot(dist_km[band], prof[band], '|', color=RUST_D, ms=9, mew=1.8, zorder=4)
CALL = [(-119.22, 'San Joaquin Valley', 0), (-118.905, 'Three Rivers', 0), (-118.765, 'Moro Rock · Giant Forest', 1), (-118.663, 'Alta Peak', 2),
        (-118.531, 'Great Western Divide', 1), (-118.4, 'Kern Canyon', 0), (-118.2924, 'Mount Whitney', 1), (-118.09, 'Lone Pine · Owens Valley', 0)]
for lon, lab, kind in CALL:
    x, _ = ll2xy(lon, 36.5786); km = (x - X0) / 1000
    i = int(km * 1000 / RES); w = 70 if kind else 0
    zloc = prof[max(i - w, 0):i + w + 1].max() if kind else prof[i]
    dy = 330 if kind == 2 else 0
    ax_p.plot([km, km], [zloc + 60, zloc + 380 + dy], color=INK, lw=0.6, zorder=6)
    ax_p.text(km, zloc + 430 + dy, lab, fontproperties=CORM('SemiBold', 11.5), color=INK, ha='center', va='bottom', zorder=6, path_effects=halo(2))
ft_ticks = [0, 4000, 8000, 12000, 16000]
ax_p.set_yticks([v / M2FT for v in ft_ticks]); ax_p.set_yticklabels([f'{v:,}' for v in ft_ticks], fontproperties=CORM('Medium', 10.5))
ax_p.set_xticks([0, 20, 40, 60, 80, 100, 120, 140]); ax_p.set_xticklabels([str(v) for v in [0, 20, 40, 60, 80, 100, 120, 140]], fontproperties=CORM('Medium', 10.5))
ax_p.tick_params(length=3, color=INK, labelcolor=INK)
for s_ in ('top', 'right'): ax_p.spines[s_].set_visible(False)
for s_ in ('left', 'bottom'): ax_p.spines[s_].set_color(INK)
ax_p.set_ylabel('feet', fontproperties=CORMI('Medium', 11.5), color=INK2, labelpad=4)
ax_p.set_xlabel('kilometres east along the transect', fontproperties=CORMI('Medium', 11.5), color=INK2, labelpad=2)
ve = (dist_km[-1] * 1000 / PROF_W) / (ZTOP / LOW_H)
otext(MX, LOW_TOP + 0.02, 'West–East Cross-Section  A–A′', CORM('Bold', 21), color=INK)
otext(MX, LOW_TOP - 0.28, f'along 36°35′N through Giant Forest and Mount Whitney  ·  vertical exaggeration ≈ {ve:.0f}×  ·  dark ticks mark where the line crosses a grove',
      CORMI('Medium', 12.5), color=INK2)

# elevation distribution
HX = MX + PROF_W + 0.75; HW = MW - PROF_W - 0.75 - 0.05
H_TOP_H = LOW_H * 0.60; H_STRIP = LOW_H * 0.26
ax_h = fig.add_axes([HX / PW, (AX_BOT + LOW_H - H_TOP_H) / PH, HW / PW, H_TOP_H / PH], facecolor='none')
ctr = (bands[:-1] + bands[1:]) / 2
ax_h.axvspan(P10, P90, color=GOLD, alpha=0.20, zorder=1, lw=0)
ax_h.bar(ctr, hist, width=240, color=RUST, alpha=0.95, ec=HALO, lw=0.6, zorder=3)
ax_h.axvline(P50, color=INK, lw=1.0, ls=(0, (4, 2)), zorder=4)
ax_h.text(P50 + 70, hist.max() * 1.30, f'median {P50:,.0f} ft', fontproperties=CORMI('SemiBold', 12), color=INK, va='top', ha='left', zorder=6, path_effects=halo(2))
ax_h.text(P90 + 120, hist.max() * 0.55, '80% of\ngrove area', fontproperties=CORMI('Medium', 11), color='#6B5320', ha='left', va='center', zorder=6)
ax_h.set_xlim(3500, 9250); ax_h.set_ylim(0, hist.max() * 1.32)
ax_h.set_xticks(np.arange(4000, 9001, 1000)); ax_h.set_xticklabels([])
ax_h.set_yticks(np.arange(0, hist.max(), 1000)); ax_h.set_yticklabels([f'{int(v):,}' for v in np.arange(0, hist.max(), 1000)], fontproperties=CORM('Medium', 10.5))
ax_h.tick_params(length=3, color=INK, labelcolor=INK)
for s_ in ('top', 'right'): ax_h.spines[s_].set_visible(False)
for s_ in ('left', 'bottom'): ax_h.spines[s_].set_color(INK)
ax_h.set_ylabel('acres per 250-ft band', fontproperties=CORMI('Medium', 11.5), color=INK2, labelpad=4)
otext(HX, LOW_TOP + 0.02, 'Elevation Distribution of the Groves', CORM('Bold', 21), color=INK)
otext(HX, LOW_TOP - 0.28, 'area-weighted over every grove pixel  ·  SRTM 1″ surface heights', CORMI('Medium', 12.5), color=INK2)
ax_r = fig.add_axes([HX / PW, AX_BOT / PH, HW / PW, H_STRIP / PH], facecolor='none')
gs = g.sort_values('emed_ft').reset_index(drop=True)
for i, r in gs.iterrows():
    ax_r.plot([r.p10_ft, r.p90_ft], [i, i], color=RUST, lw=1.2, alpha=0.8, solid_capstyle='butt')
    ax_r.plot([r.emed_ft], [i], 'o', ms=1.5, color=RUST_D)
ax_r.set_xlim(3500, 9250); ax_r.set_ylim(-1, len(gs)); ax_r.set_yticks([]); ax_r.set_xticks(np.arange(4000, 9001, 1000))
ax_r.set_xticklabels([f'{v:,}' for v in np.arange(4000, 9001, 1000)], fontproperties=CORM('Medium', 10.5))
ax_r.tick_params(length=3, color=INK, labelcolor=INK)
for s_ in ('top', 'right', 'left'): ax_r.spines[s_].set_visible(False)
ax_r.spines['bottom'].set_color(INK)
ax_r.set_xlabel('elevation (ft)', fontproperties=CORMI('Medium', 11.5), color=INK2, labelpad=2)
ax_r.text(9250, len(gs) * 0.55, 'one line per grove\n(10th–90th percentile,\nsorted by median)', fontproperties=CORMI('Medium', 10.5), color=INK2, ha='right', va='center')

# ---- map key (valley, lower-left on the map)
kx, ky = MX + 0.28, MY + 1.75
kw, kh = 3.15, 3.08
ov.add_patch(Rectangle((kx, ky), kw, kh, fc=HALO, ec=INK, lw=0.8, alpha=0.88, zorder=1))
otext(kx + 0.15, ky + kh - 0.27, 'MAP KEY', CINZ('Bold', 11), color=INK)
yy = ky + kh - 0.58
def krow(sym, text):
    global yy
    sym(kx + 0.32, yy + 0.04); otext(kx + 0.68, yy, text, CORM('Medium', 11), color=INK); yy -= 0.265
krow(lambda x, y: ov.add_patch(Rectangle((x - 0.14, y - 0.045), 0.28, 0.09, fc=RUST, ec=RUST_D, lw=0.6)), 'Giant sequoia grove')
def _badge(x, y): ov.add_patch(Circle((x, y), 0.08, fc=HALO, ec=RUST_D, lw=0.8)); ov.text(x, y - 0.004, '7', fontproperties=CINZ('SemiBold', 6), color=RUST_D, ha='center', va='center')
krow(_badge, 'Grove number (see key below)')
krow(lambda x, y: ov.plot([x - 0.16, x + 0.16], [y, y], color='#46778B', lw=1.6), 'River / creek')
krow(lambda x, y: ov.add_patch(Rectangle((x - 0.14, y - 0.05), 0.28, 0.1, fc='#8FB4C1', ec='#4F7C8F', lw=0.6)), 'Reservoir / lake')
krow(lambda x, y: ov.plot([x - 0.16, x + 0.16], [y, y], color='#2F4A2D', lw=1.5, ls=(0, (5, 1.6, 1, 1.6))), 'National park')
krow(lambda x, y: ov.plot([x - 0.16, x + 0.16], [y, y], color='#7A4E22', lw=1.2, ls=(0, (3, 2))), 'Giant Sequoia Nat’l Monument')
krow(lambda x, y: ov.plot([x - 0.16, x + 0.16], [y, y], color='#5B6B49', lw=1.0, ls=(0, (1, 2))), 'Wilderness')
krow(lambda x, y: ov.plot([x], [y], marker='^', ms=6.5, mfc='#4A3A26', mec=HALO, mew=0.8), 'Peak')
krow(lambda x, y: ov.plot([x], [y], marker='o', ms=4, mfc='#F0E6CF', mec='#3A2D1B', mew=0.9), 'Community')

# ---- locator inset (California)
lx0, ly0, lw_, lh_ = 20.0, 32.55, 1.85, 2.45
caU = ca.to_crs(3310)
cb = caU.total_bounds; sc = min(lw_ / (cb[2] - cb[0]), lh_ / (cb[3] - cb[1]))
ox = lx0 + (lw_ - (cb[2] - cb[0]) * sc) / 2; oy = ly0 + (lh_ - (cb[3] - cb[1]) * sc) / 2
for geom in caU.geometry:
    for p in (geom.geoms if geom.geom_type.startswith('Multi') else [geom]):
        xy = np.array(p.exterior.coords); ov.add_patch(MPoly(np.c_[(xy[:, 0] - cb[0]) * sc + ox, (xy[:, 1] - cb[1]) * sc + oy], closed=True, fc='#E6DCBF', ec=INK, lw=0.7))
fb = gpd.GeoSeries([FRAME], crs=CRS).to_crs(3310).total_bounds
ov.add_patch(Rectangle(((fb[0] - cb[0]) * sc + ox, (fb[1] - cb[1]) * sc + oy), (fb[2] - fb[0]) * sc, (fb[3] - fb[1]) * sc, fc=RUST, ec=RUST_D, lw=0.9, alpha=0.85))
otext(lx0 + lw_ / 2 - 0.05, ly0 - 0.2, 'CALIFORNIA', CINZ('Medium', 9), color=INK2, ha='center')

# ---- footer / sources
FY = 1.82
ov.plot([MX, MX + MW], [FY + 0.22, FY + 0.22], color=INK, lw=0.7)
src = [('Grove boundaries & acreage', 'OGS Groves 2023 (92 groves + 4 stoic trees range-wide), compiled by USDA Forest Service Pacific Southwest Region Mapping & Remote Sensing Team, Sequoia & Kings Canyon NPs, BLM, Save the Redwoods League and UC; hosted by GreenInfo Network. Groves north of Nelder are outside this map.'),
       ('Terrain', 'USGS/NASA SRTM 1-arc-second elevation (AWS Terrain Tiles), hypsometric tint with multidirectional hillshade; elevations are surface heights, ±20 m.'),
       ('Hydrography & names', 'USGS National Hydrography Dataset (HU4 1803) and Watershed Boundary Dataset; USGS Geographic Names Information System (Domestic Names).'),
       ('Public lands', 'National Park Service land-resources boundary data; USDA Forest Service Enterprise Data Warehouse (wilderness, Giant Sequoia National Monument).')]
yb = FY + 0.02
for k, (a, b) in enumerate(src):
    otext(MX, yb - k * 0.2, a + ':', CORM('Bold', 10), color=INK)
    otext(MX + 2.05, yb - k * 0.2, b, CORM('Medium', 10), color=INK2)
otext(MX + MW, 0.92, 'Projection: UTM Zone 11N (NAD83)  ·  Hillshade az 315°  ·  Map & design: generated with Claude Code', CORMI('Medium', 10), color=INK2, ha='right')
otext(MX, 0.92, 'Grove numbers and acreages follow the data release; basins assigned by USGS HUC-8 watershed.', CORMI('Medium', 10), color=INK2)

fig.savefig(OUT, dpi=DPI, facecolor=PAPER)
print('saved', OUT)
