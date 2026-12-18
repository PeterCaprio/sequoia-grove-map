---
name: cartography
description: Rules and workflow for making any map — print posters, wall art, book figures, web/Leaflet maps, and creative or decorative maps (minimal line art, ridgeline/joy-plot, vintage engraving, risograph, night palettes, illustrated maps). Use whenever Claude renders, styles, labels, or revises a map, terrain/hillshade image, or any figure where text sits on geography. Covers label placement (no overlaps, ever), type hierarchy that stays subordinate to the landscape, an automatic QA script to run before showing any render, and an open menu of styles. For ecological, vegetation, habitat or natural-history maps, also use the ecological-map skill, which adds the house style on top of this.
---

# Cartography

A map is the landscape first and the words second. Most revision rounds on past maps went to
the same few fixes: labels colliding, type so big it hid the terrain, labels sitting on the feature
they name, stray notes in the title block. This skill makes those fixes up front, then **checks
them with code** before anyone looks at the render.

## 1. Settle the brief (30 seconds, not a questionnaire)

Before drawing, settle these. If the user didn't say, pick a sensible default, **state it in one
line**, and go. Ask only if a wrong guess would waste a full render.

| Decision | Options |
|---|---|
| Mode | **Reference** (informative, every feature findable) · **Wall art** (informative but beautiful at 2 m and at 30 cm) · **Expressive** (mood/form first, text minimal or none) · **Interactive** (web) |
| Medium & size | e.g. 24×36 in @300 dpi, 22×28, 11×17, letter, A-series, screen PNG, Leaflet page |
| Subject | The one thing the map is *about*. It gets the strongest color/weight; everything else recedes. |
| Extent & projection | Equal-area or conformal suited to region; local UTM / State Plane for small areas. Say which on the map. |
| Text budget | Reference: dense allowed. Wall art: selective. Expressive: title only, or none. |

`references/styles.md` lists expressive styles and the rules each one may bend.

## 2. Hard rules (all modes; these are never "nice to have")

1. **No text overlaps text, anywhere.** Map face, legend, sidebar, title block, footer. Halos do
   not make an overlap acceptable. If two labels can't both fit: shrink within the allowed range →
   move (try 8–16 candidate positions) → leader line → number + list in legend → drop the lower-
   priority one. Never ship a collision and never "fix" one by nudging until it *looks* fine at
   thumbnail size.
2. **Labels don't sit on what they name, or on other symbols.** A label beside a peak triangle,
   not on it; a grove name beside the polygon, not across it. Labels don't cover other features'
   point symbols, and they avoid covering the subject's polygons.
3. **Type is subordinate to the landscape.** The terrain must still read *through* the labels.
   Limits for on-map labels at final print size (the QA script enforces them):
   - poster/wall map: **6–14 pt** for point/line labels; spaced area names up to ~18 pt, and set
     lighter (alpha 0.55–0.9, letter-spaced caps, thin halo or none)
   - letter/book: 5.5–10 pt · screen: 10–18 px
   - label boxes cover **≤ 7 %** of the map face (poster); if more, cut low-priority labels
   - size follows importance in **3–5 tiers** (e.g. by area, rank, elevation). Not one size for
     everything, and not a continuous spread.
4. **Labels stay inside the neatline** unless they are deliberate marginalia.
5. **Leaders are thin (≈0.5 pt), short, straight, never cross each other, and never run through
   labels or other features.** Use leaders only when the label can't sit adjacent.
6. **Line labels follow the line** (rivers, roads, ridges): text on path, upright (never upside
   down), on a smooth stretch with bend ≤ ~60°, letter-spaced a little. Rivers in italic.
7. **Title block holds title, subtitle and a single fact line only.** Methods, caveats and data
   notes go in the legend or the sources block, not in the subtitle.
8. **Cite sources, credit the maker, and state projection** in a small, set block: bold lead-in
   per source (`Habitat:`, `Terrain:` …). Expressive maps may reduce this to one footer line, but
   still include it.
9. **Real data over plausible fakes.** Don't invent field boundaries, trails, names or values to
   fill space; if something is approximate or modeled, say so in the notes.
10. **Halos only as thick as legibility needs** (≈1.5–2.5 pt, paper-colored, alpha 0.55–0.9).
    Fat white halos punch holes in the terrain.

If two rules conflict (e.g. "label every grove" vs "no overlaps" in a crowded valley), the order
is: **no overlap > legible minimum size > subject labeled (via leader or numbered list) > other
labels**. Say which fallback you used.

## 3. Workflow

1. **Brief** (§1). State defaults you chose.
2. **Base first, text last.** Get terrain/fills/linework right at preview dpi before labeling.
3. **Place labels in priority order** with an automatic collision system: subject features →
   major water → peaks/towns → roads → minor features → area names last (they fill whatever room is left).
   A shared `placed` list of bounding boxes (display space, small pad) that every placer checks
   is the minimum. See `references/labeling.md` for the candidate-position algorithm, leaders,
   text-on-path, and tier sizing. Hand nudges go in **one named dict** (`NUDGE = {name: (dx,dy)}`)
   with a reason comment, never scattered literals.
4. **Run the QA script, every render, before showing it.**
   - matplotlib: `scripts/map_qa.py` → `rep = map_qa.audit(fig, map_ax=ax, profile='poster')`;
     `print(rep.summary())`; `map_qa.save_overlay(fig, rep, 'qa.png')` boxes problems in red.
     Tag leaders `gid='leader'`, area labels `gid='area'`, and curved glyph labels with
     `map_qa.add_path_label(patch, name, size_pt)`.
   - web (Leaflet/SVG/HTML): `scripts/label_qa.js` via Playwright at **every zoom level** and at
     phone + desktop viewports.
   - Other tools (QGIS, R, D3 to PNG): apply the same checks; at minimum export label bboxes and
     test pairwise intersection.
5. **Look at it at print scale, not just as a thumbnail.** Render at final dpi and view 3–6 crops
   at ~1:1 (e.g. 1800 px squares from a 300 dpi poster): the densest cluster, each corner, the
   legend, the title block. A 24×36 poster viewed at 1100 px wide hides most collisions and makes
   type look smaller than it prints.
6. **Fix it in the algorithm, re-run QA, then report.** Tell the user what QA found and what you
   changed. If anything was left unlabeled or dropped, name it. Never say "no overlaps" without a
   QA PASS behind it.

## 4. Taste defaults (override freely in expressive mode)

- One accent hue for the subject; everything else muted and natural. Saturation is a budget.
- Paper-toned background over pure white for print; true black only for ink-heavy styles.
- Serif families with italics and small caps for classic maps (Cormorant Garamond, EB Garamond,
  Cinzel for spaced caps, Playfair for numerals); a humanist sans (DM Sans, Source Sans) for web
  UI. Bundle OFL fonts with the project and load them by file path. Never depend on system fonts.
- Water: italic, blue-grey, along the line. Terrain features: upright. Regions: spaced caps, light.
- Scale bar in both km and mi; north arrow small; graticule ticks on the neatline rather than a
  grid over the terrain.
- Hillshade: multidirectional, light from NW (~315°), modest vertical exaggeration; contours
  faint (alpha ≈0.1–0.25) or absent.
- Legends: grouped, aligned, swatches the same size, units stated, thresholds defined in words.

## 5. Files

- `references/labeling.md`: placement algorithm, leaders, text-on-path, tiering, density control
- `references/typography.md`: size tables by sheet size, font pairing, halos, spacing
- `references/styles.md`: expressive/creative styles and what each may bend
- `scripts/map_qa.py`: matplotlib audit (overlaps, frame, size limits, coverage, leaders, markers)
- `scripts/label_qa.js`: same checks for web maps in a browser
