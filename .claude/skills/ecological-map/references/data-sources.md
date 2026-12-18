# Data sources for California ecology maps

Datasets used on past maps, and the reason each was picked. Prefer these. Cite them in the sources block with
the exact dataset name and year.

| Layer | Dataset | Notes |
|---|---|---|
| Giant sequoia groves | OGS Groves 2023, FeatureServer layer 16 (USFS PSW Region, SEKI NPs, BLM, Save the Redwoods League, UC; hosted by GreenInfo Network) | Official grove boundaries + 4 stoic trees. NPS/CALVEG "sequoia stands" are vegetation stands, not grove boundaries. Say which you used. |
| Vegetation (USFS land) | USFS Region 5 Existing Vegetation (CALVEG), by zone (South Sierra, Central Valley…) from data.fs.usda.gov | Group dominance types into ~15 broad assemblages; keep the grouping table in code. |
| Vegetation (parks) | NPS Vegetation Inventory, Sequoia & Kings Canyon (Haultain et al. 2007; CDFW BIOS ds984) | Finer than CALVEG inside SEKI; predates the 2020–21 fires. |
| Gap fill | ESA WorldCover 2021 (10 m) | Only where the above have no data. |
| Elevation | SRTM 1″ via AWS Terrain Tiles (±20 m); USGS 3DEP 1 m lidar where available | State accuracy; SRTM elevations are canopy-surface heights. |
| Fire severity | USFS RAVG annual basal-area change mosaics (2012–2024) | Define classes in the legend (e.g. 75–100 % BA loss). |
| Hydrography | USGS NHD / NHDPlus HR (e.g. HU4 1803), WBD HUC-8 for watershed grouping | Group subject features by HUC-8 watershed. |
| Place names | USGS GNIS | Flag local or unofficial names as approximate. |
| Roads | Caltrans State Highway Network; NPS road centerlines; USFS EDW NFS roads (paved arterial/collector); Caltrans functional classification for county roads | Faint context only; label highways and main park roads. |
| Trails | USGS National Transportation Dataset (USFS/NPS trails) | Add "do not navigate by this map" on web maps. |
| Farmland | California DWR Statewide Crop Mapping (latest final year) | Draw real field polygons by crop class. |
| Public lands | NPS land-resources boundaries; USFS EDW (wilderness, national monument) | |
| Geology | USGS SGMC (CGS 1:750k); USGS OFR 2013-1096 (Sisson & Moore, 1:24k) for southwest SEKI | |
| Species occurrences | GBIF (api.gbif.org), CCH/UC Jepson herbaria (ucjeps.berkeley.edu) | Herbarium records as hints, not range maps; say so. |
| Photos | Wikimedia Commons (license + author per photo) | |

Network note: the cloud environment allowlists most of these hosts (USGS, USFS, NPS, CNRA,
CDFW, Caltrans GIS, GBIF, UC Jepson, Wikimedia). A source on another host needs to be added to
the environment's allowed hosts.
