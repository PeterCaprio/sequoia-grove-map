# House style: exact values

Taken from `sequoia-grove-map/scripts/04_map.py` and `terrain.py` (24×36 poster, 22×28 edition).
Use as defaults. A new subject gets a new accent color only if rust would be wrong (e.g. water-
or fire-themed maps); keep everything else.

## Core palette

| Role | Hex |
|---|---|
| Paper | `#F3ECD9` (+ Gaussian grain, alpha 0.045) |
| Halo / light fill | `#F7F2E4` |
| Ink / secondary ink | `#2E2A22` / `#5A5242` |
| Subject accent / dark | `#8E3B1E` / `#5E2410` |
| Water line / water text / reservoir fill | `#4F7C8F` / `#3F6E82` / `#8FB4C1` |
| Roads | `#6A5640`; highway casing = halo color |
| Peak symbol / peak text / elevation text | `#4A3A26` / `#3A2D1B` / `#5A4A33` |
| Town text | `#2C2418` |
| National park edge | `#243A22`, dash-dot `(6,2.2,1.2,2.2)`, 1.7 pt |
| National monument edge | `#6E4420`, dashed `(3.2,2.0)`, 1.35 pt |
| Wilderness edge | `#38482F`, dotted `(1.0,2.2)`, 0.9 pt |
| Contours | `#3E3020`, 250 m @0.2 pt α0.13; 1000 m @0.42 pt α0.24 |
| Region label colors | parks `#223820`, monument `#6B4218`, wilderness `#3A4B30`, terrain `#4B4637` |

## Habitat classes (CALVEG broad assemblages, `terrain.VEG_COL`)

| id | Assemblage | Hex |
|---|---|---|
| 1 | Giant sequoia–mixed conifer | `#476A30` |
| 2 | Sierran mixed conifer & pine forest | `#628A47` |
| 3 | Red fir, Jeffrey & lodgepole pine | `#3A5E4B` |
| 4 | Subalpine conifer | `#2C4A27` (dark green, not teal) |
| 5 | Montane hardwood (oak) forest | `#96AA4C` |
| 6 | Blue oak–foothill pine woodland | `#B6B06B` |
| 7 | Chaparral & montane shrub | `#9A8D5B` |
| 8 | Sagebrush, pinyon–juniper & desert scrub (legend: "Sagebrush & desert scrub") | `#B6AE88` |
| 9 | Grassland & herbaceous | `#D8C88F` |
| 10 | Meadow & alpine herbaceous | `#A8BF79` |
| 11 | Barren rock & talus | `#C2BAAA` |
| 12 | Snow & ice | `#F4F5F2` |
| 13 | Urban / developed | `#CDBFAE` |
| 14 | Water | `#9DBBC4` |
| 15 | Agriculture & orchards | `#CBC797` (replaced by DWR field polygons where available) |

Hypsometric fallback ramp (no veg data): `terrain.RAMP`, cream `#E8E0BF` at sea level → greens
through 2000 m → grey-tan → `#F6F4EE` at 4450 m.

Crops (DWR 2023 class letter → weighted color mix): citrus `#55713C`; deciduous orchards
`#7D9A50`; vineyards `#8E9B5A`; grain & hay `#C8B46F`; field `#8FAD58`; pasture `#9DB46A`;
truck/berry `#86A950`; idle `#A88F69`; fallow `#B39C76`; young orchards `#A8A072`.
Each field gets a randomized weighted pick, so the valley reads as a patchwork of fields.

## Terrain recipe

`zs = gaussian(dem, 0.8)`; multidirectional hillshade, azimuths 315/270/360/225/45 with weights
.40/.20/.20/.12/.08, altitude 38°, VE 2.0; stretch to the 1–99.5 percentile. Shade multiply
`0.60 + 0.62·hs`, local-relief term `×(1 + 0.10·ao)` (ao from DEM minus σ=18 blur, /260 m).
Steep (>38°) terrain above 1500 m blends 28 % toward grey `(.62,.60,.56)`.

## Fonts (bundled, OFL, `fonts/static/`)

- Cinzel: title (Bold 64 pt on 24×36), legend heads (Bold 24 / 12), region names (Medium 10–14),
  town caps (SemiBold 9), badge numerals (SemiBold 5.6)
- Cormorant Garamond: subtitle (Italic Medium 46), descriptor (Medium 19.5), subject names on map
  (Italic SemiBold, tiers 12.5 / 11 / 9.6 / 8.4 / 7.6), peaks (SemiBold 11 / 9.5), elevations
  (Italic Medium 9), towns (Medium 10.5), legend body (Medium 10.5–11.5), sources (Medium 9.5,
  lead-in Bold), graticule (Medium 10.5)
- Playfair Display Bold: big numerals in stat callouts
- EB Garamond: available for dense tables

22×28 edition: all type × 0.8 (`FS`), title block positions × 0.78 (`TK`).

## Layout (24×36)

Outer neatline 0.45 in (2.6 pt) + inner 0.62 in (0.7 pt). Map face 28.2 in tall at x=1.25 in,
top at 31.4 in. Right column from map edge + 0.62 in to 0.95 in from the sheet edge. Scale/compass box at
the map's lower left, 4.75 × 1.42 in, double rule. Locator inset top right. Sources across the foot
(24×36) or at the bottom of the right column (22×28). Credit line bottom right, italic.

Subject marks: polygon fill = accent, 1.7 pt halo outline + 0.35 pt dark edge; small subjects get
a 300 m ring. Numbered badge = halo-filled circle, dark accent edge, Cinzel numeral. Lone trees =
accent diamond with halo edge.
