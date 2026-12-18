---
name: ecological-map
description: House style and workflow for Peter's ecological and natural-history maps, such as the giant sequoia grove poster, the Mineral King habitat/wildflower map, and any vegetation, habitat, species-range, fire, watershed, geology or landscape-ecology map (print or web). Use whenever making or revising such a map. Builds on the cartography skill (hard label rules + QA script), which must also be followed; this skill adds the palette, terrain treatment, typography, legend/data-table layout, data-source standards and the recurring fixes from past maps so they never need to be requested again.
---

# Ecological map: house style

Follow **cartography** first (`../cartography/SKILL.md` when both skills sit side by side). Its hard
rules apply here unchanged: no text overlaps, type subordinate to the landscape, labels off the
features they name, the QA script passes before any render is shown. This file adds the house style.

The look: **a natural-history wall map**. Real habitat colors under soft multidirectional relief
on warm paper. One rust accent for the subject. Classic serif type. A data-rich right column that
reads like a field guide's plate. The landscape is the main act.

## Standing preferences (apply without being asked)

These came up as fixes on past maps. Get them right on the first render.

**Labels & type**
- Every subject feature (each grove, plot, population) is identified. Name it on the map beside
  the feature; when crowded, use a thin leader. Number + legend list is the fallback, not the default.
- Label size follows the feature's size/importance in tiers (e.g. grove acres ≥800 / ≥250 / ≥60 /
  ≥15 / smaller). Lone trees and minor features get the smallest tier.
- On-map text stays small enough that relief and habitat color still read through it everywhere.
  If a cluster looks like a word cloud, cut context labels (minor peaks, hamlets) before shrinking
  subject labels below the minimum.
- Peaks: triangle, name in upright serif, elevation `11,204 ft` in a smaller italic on the
  same side, consistently placed (name and elevation together, triangle not between them).
  Include the notable summits around the subject, plus their elevations for the main ones.
- Rivers: italic blue-grey text along the channel. Place each major river's label where it is
  recognizable (e.g. South Fork Kings at the Bubbs Creek bend), not on the first smooth stretch found.
- Region and range names (GREAT WESTERN DIVIDE, SAN JOAQUIN VALLEY): spaced Cinzel caps, light,
  angled along the feature.
- Specific label fixes are **named nudges** in one dict with a reason. Fix collisions in the
  placement code first.

**Color & terrain**
- Base = habitat raster (CALVEG / NPS veg / WorldCover) colored by broad assemblage, multiplied
  by multidirectional hillshade (Mark 1992 weights, NW light, VE≈2). Faint contours at 250 m and
  1000 m (alpha 0.13 / 0.24). Steep high terrain shades toward warm granite grey.
- Forest greens must be **visibly distinct from each other**: mixed conifer, red fir/lodgepole and
  subalpine each get a separate value and hue step. Subalpine stays a dark *green*, never
  drifting to blue-teal (blue means water).
- "Barren" shows as rock; snow/ice near white. Agriculture is drawn from **real field polygons**
  (DWR crop mapping), colored by crop class with muted greens and tans, never as a flat fill.
- The subject (groves) is the only saturated color: rust `#8E3B1E` with dark edge `#5E2410` and
  a paper halo outline.
- Context lines: roads thin brown, cased only for highways; park boundary dash-dot dark green;
  monument dashed brown; wilderness fine dotted. Water muted blue `#4F7C8F`, reservoirs `#8FB4C1`.

**Layout (print)**
- Paper `#F3ECD9`, faint paper grain, double neatline. Title in spaced Cinzel Bold; subtitle in
  Cormorant italic in the accent color; ornament rule with a small diamond; one descriptor line
  (scope · species · counties); one fact line (`83 groves · 24,461 acres`). **Nothing else in the
  title block.** No method or habitat notes in the subtitle.
- Locator inset of the state, top right. Graticule ticks on the neatline in `36°30′N` form.
  Scale bar km + mi and a small compass rose in a boxed corner of the map.
- Right column, in this order: **subject list** (grouped by watershed or region, numbered
  north→south, with acreage and elevation, and bars for magnitude when there is room) → summary
  chart (e.g. acres-by-grove histogram with labeled axis) → special cases (stoic trees, altered
  groves: logged / burned with thresholds stated) → **map key** → **habitat legend** → **sources**.
- Units: acres, feet for elevation (state the source datum/accuracy in sources), both km and mi
  on the scale bar.
- Sources block: bold lead-in per layer, full agency/dataset names and years. Then a credit line:
  `Projection: … · Hillshade az 315° · Map by Peter Caprio · Generated with Claude Code`.
- Several sheet sizes from one script via `PROFILE` (e.g. 24×36, 22×28). Same map extent, with
  type scaled by one factor, and the column layout reflowed (two-column lists on narrower sheets).

**Web (Leaflet) version of the same style**
- Custom shaded-relief raster layer, the same habitat palette, collision-free HTML labels in panes
  (labels pane `pointer-events:none`), toggles for layers and label classes, sources in a notes
  panel. Labels hide by priority as zoom changes. Run `label_qa.js` per zoom.

## Data standards

- Use authoritative public datasets and name them exactly. See `references/data-sources.md`.
- Thresholds and definitions go in the legend in words ("Burned: severe fire, with 75% or more of
  tree basal area lost, across at least 50% of the grove").
- No inline citations in legend boxes. Citations go in the sources block.
- Say what is modeled or approximate (e.g. "species notes are general botany, not surveys",
  "local name, approximate position"). Don't invent features, values or photos.
- Check counts and totals against the source (number of groves, total acres) and print them from
  the data, not by hand.

## Workflow

1. Brief per cartography §1. For this house style the defaults are wall-art mode, 24×36 @300 dpi,
   UTM zone for the region, and Southern Sierra datasets unless told otherwise.
2. Prep scripts produce cached arrays/geopackages in `data/proc/`; the map script only renders.
3. Render a preview at 60–100 dpi to check composition, color separation and legend fit.
4. Render at 300 dpi; run `map_qa.audit(fig, map_ax=ax, profile='poster')` before `savefig`; fix
   until PASS; write `qa_overlay.png` if anything was borderline.
5. Inspect 1:1 crops: the densest subject cluster, mountain labels, every corner, the right column,
   and the title. Check by eye that the forest greens separate and the subject reads first.
6. Report: QA result, anything unlabeled or dropped, nudges added, what changed. Save the output
   as JPG + PDF in `output/` with a descriptive name.

## Files

- `references/house-style.md`: exact palette (habitat classes, crops, context), fonts, sizes,
  layout measurements from the sequoia poster
- `references/data-sources.md`: datasets for California ecology maps and how they've been used
- Labeling algorithm, typography tables, QA scripts: in the **cartography** skill
