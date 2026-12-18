# Styles

Every style keeps the hard rules (no overlaps, sources/credit somewhere, honest geography).
Each style can relax the rest as listed. Mix freely; say what you chose.

| Style | Look | May bend |
|---|---|---|
| **Classic wall map** | paper tone, hillshade + tint, serif type, neatline + graticule ticks, legend column | — (baseline) |
| **Swiss / Imhof relief** | painterly shaded relief, aerial perspective (lower = warmer/greener, higher = cooler/paler), blue-grey shadows | contours none; fewer labels |
| **Minimal line** | single-weight linework (coast, rivers, contours or roads only), one accent, lots of paper | no legend, title can be tiny, text ≤ 10 labels |
| **Ridgeline / joy-plot** | stacked elevation profiles as lines, black on cream or cream on black | no hillshade, no labels on the face; title + coordinates in margin |
| **Tanaka / illuminated contours** | contours lit on NW side, shadowed SE, on flat tints | contours become the main layer |
| **Vintage engraving / USGS 1900** | hachures or fine contours, sepia/brown + blue water, copperplate script titles, cartouche | ornament allowed; keep data honest (no fake hachure detail beyond DEM) |
| **Risograph / screenprint** | 2–4 flat spot colors, overprint (multiply), slight misregistration and grain | photographic hillshade replaced by posterized shade bands |
| **Night / dark** | near-black ground, luminous water/rivers or city lights, light type with dark halos | paper rules invert |
| **Illustrated / pictorial** | drawn icons for trees, peaks, landmarks; hand-lettered feel | scale may be loose — say "not to scale" if so |
| **Abstract / data-art** | hex bins, dot density, flow lines, Voronoi, color fields from data | geography can be stylized; caption says what the marks are |
| **Interactive (web)** | Leaflet/MapLibre, custom raster terrain tiles, toggle layers, collision-aware HTML labels | sources can live in an info panel |

## Notes per style

- **Ridgelines:** sample rows of the DEM every N px, offset each line by k·row, draw back to
  front with fill = background so nearer lines occlude farther ones. Vertical exaggeration
  is part of the look; give it in the caption.
- **Risograph:** quantize hillshade into 3–5 bands, assign each band a spot color mix, then add
  noise (σ≈0.6 px) and a 1–2 px offset per ink layer.
- **Dark:** text #EDE6D6-ish with dark halo; water as glow (blur + add) rather than flat fill.
- **Expressive titles:** set the title like a book cover (big, centered, generous space),
  and keep the descriptor line factual: place, date, data.
- **Interactive:** labels need their own collision pass per zoom; hide by priority, never
  overlap. Test with `label_qa.js` at each zoom and at mobile width.
