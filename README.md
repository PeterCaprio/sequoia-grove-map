# sequoia-grove-map

Wall-art map of the giant sequoia groves of the southern Sierra Nevada (western slope, Kings River to Deer Creek), 24 × 36 in. The map shows the 83 named groves, numbered north to south within each river watershed, with acreage and mean elevation in the legend. The four stoic trees are marked separately with diamonds. Terrain is colored by USFS CALVEG habitat under a multidirectional hillshade.

Final output: `output/Giant_Sequoia_Groves_Southern_Sierra_24x36.jpg` (300 dpi, 7200 × 10800 px; a PDF copy sits beside it).

## Pipeline

Python 3 with numpy, scipy, geopandas, rasterio, pyogrio, shapely, matplotlib, pillow, pyproj and fonttools.

```bash
python3 scripts/01_prep.py     # frame, DEM, grove stats, names, hydrography -> data/proc/
python3 scripts/03_veg.py      # CALVEG -> broad habitat raster -> data/proc/veg.npy
python3 scripts/05_roads.py data/roads/   # roads -> data/roads.gpkg (raw downloads in data/roads/)
python3 scripts/06_crops.py data/crops/i15_Crop_Mapping_Final_2023.shp   # farmland -> data/crops.gpkg
python3 scripts/04_map.py 300 output/map.png
```

`scripts/02_map.py` is the earlier wide-frame version. `scripts/terrain.py` holds the hillshade and habitat rendering. Fonts (Cinzel, Cormorant Garamond, EB Garamond, Playfair Display; SIL OFL) are in `fonts/`.

## Data

Large downloads are not committed. Put them under `data/` as the scripts expect. Small inputs are included: `data/roads.gpkg`, `data/groves.geojson`, `data/ctx/` and `data/veg/dom.json`.

| Layer | Source |
|---|---|
| Groves and stoic trees | OGS Groves 2023 FeatureServer, layer 16 (compiled by the USFS Pacific Southwest Region, Sequoia & Kings Canyon NPs, BLM, Save the Redwoods League and UC; hosted by GreenInfo Network) |
| Fire | USFS RAVG annual post-fire basal-area change mosaics, 2012–2024 (`scripts/07_fire.py`); share of each grove's area with 75–100 % basal-area loss |
| Habitat | USFS Region 5 Existing Vegetation (CALVEG), South Sierra and Central Valley zones, from data.fs.usda.gov |
| Elevation | SRTM 1-arc-second via AWS Terrain Tiles (about ±20 m) |
| Hydrography | USGS NHD HU4 1803 and WBD (HUC-8) |
| Place names | USGS GNIS |
| Roads | Caltrans State Highway Network (SHN Odometer); NPS Sequoia & Kings Canyon road centerlines; USFS EDW National Forest System roads (paved arterial/collector). Processed copy: `data/roads.gpkg` |
| Farmland | California DWR Statewide Crop Mapping 2023 (final) field polygons; processed copy `data/crops.gpkg` (`scripts/06_crops.py`) |
| Public lands | NPS boundaries; USFS EDW (wilderness, Giant Sequoia National Monument) |

CALVEG dominance types are grouped into 15 broad assemblages in `scripts/03_veg.py`. "Barren" is shown as rock.

## 22 x 28 in edition

`PROFILE=22x28 python3 scripts/04_map.py 300 output/preview.png` renders a 22 x 28 in sheet: same map extent, with a two-column grove list (acres only), shorter title block and the sources moved into the right column.
