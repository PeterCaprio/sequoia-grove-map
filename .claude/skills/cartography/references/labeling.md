# Label placement

## Core loop (point labels)

```
placed = []                         # display-space boxes (px) of every label, badge, symbol reserved so far
def hit(b): any box intersection with placed
for feature in priority order:      # subject > water > peaks > towns > roads > minor > area names
    for size in tiers_for(feature): # start at the feature's tier, step down at most 2 tiers, never below min
        for dx, dy, ha, va in CANDIDATES:      # 8 near positions, then 8 farther (see below)
            draw text, get bbox (+1.5 px pad at 100 dpi, scale pad with dpi)
            if inside_frame(b) and not hit(b) and not on_subject_polygons(b): keep; placed.append(b); break
            else remove
    else: leader fallback → numbered list → drop (log it)
```

Candidate order (Imhof's preferences): right, left, above, below, upper-right, upper-left,
lower-right, lower-left; then the same at ~2× distance. For features by the water, prefer
the land side. For peaks, prefer label above or beside, with elevation in smaller italic
beneath the name or on the other side of the symbol, never stacked so that name, elevation and
triangle read in an odd order.

**Reserve before you label:** push the boxes of point symbols, badges and markers into `placed`
before placing any text, so labels can't land on symbols.

**Size in pixels scales with dpi.** Tune pad constants at 100 dpi and multiply by `dpi/100`, or
previews and final renders will collide differently.

## Leaders

Use a leader only when no adjacent position fits. Search outward in rings (gap 0.05 → 2 in) at
16–32 angles; cost = distance + small angle preference + penalty for using a leader. Reject a
candidate if the leader:
- crosses another leader,
- passes through any label box or within ~0.1 in of another badge/symbol,
- crosses another feature's polygon.
Draw ≈0.5 pt in the label color, round caps, from the badge edge to the nearest point on the
label box. Then reserve small boxes along the leader so later labels don't sit on it.

## Line labels (text on path)

- Merge the line (`linemerge`), simplify/smooth it (Gaussian on vertices), find the stretch
  whose length ≥ label length × 1.2 with max turning ≤ ~60° and min clearance from other labels.
- Lay each glyph along the path at its advance width; rotate to the tangent; flip the whole label
  if it would read right-to-left.
- Track +0.2–0.6 pt; repeat every ~8–12 in on long rivers only if each instance is clear.
- Offset slightly off the line for roads (name beside, not on the casing).
- Glyph patches are not Text artists: register them with `map_qa.add_path_label` so QA sees them.

## Area labels

Place last. Spaced caps, curved or angled along the long axis of the region, centered on the
region's open interior (e.g. the max of a distance transform of the region minus placed boxes).
Lower alpha and thin/no halo. Skip if it would cross subject features.

## Density control

- Coverage (label box area / map area) ≤ ~7 % for posters. When over: drop the lowest-priority
  class first (minor peaks, secondary towns), not random labels.
- Clusters: when a cluster of subject features can't all be named adjacent, number them and list
  numbers in the legend; still name the large ones on the map.
- A label you dropped is a decision; log it (`print('unlabelled:', ...)`) and tell the user.

## Tiers

Pick 3–5 sizes and map importance to them with explicit thresholds, e.g. for groves by acres:
≥800 → 12.5 pt, ≥250 → 11, ≥60 → 9.6, ≥15 → 8.4, else 7.6; isolated single trees smallest.
On alternate sheet sizes scale all tiers by one factor (e.g. 0.8 for 22×28 vs 24×36) rather than
re-tuning individually.
