# Typography for maps

## Sizes at final print size (pt)

| Element | 24×36 poster | 22×28 / 18×24 | 11×17 | Letter / A4 | Screen (CSS px) |
|---|---|---|---|---|---|
| Title | 56–72 | 44–56 | 30–40 | 18–24 | 28–40 |
| Subtitle | 36–46 (italic) | 30–38 | 20–26 | 12–16 | 18–24 |
| Fact/descriptor line | 16–20 | 13–17 | 10–12 | 8–9 | 13–15 |
| Legend heading | 20–24 caps | 16–20 | 12–14 | 9–10 | 14–16 |
| Legend body / table | 9.5–11.5 | 8.5–10 | 7.5–8.5 | 6.5–7.5 | 12–13 |
| On-map labels: major | 11–14 | 10–12.5 | 8–10 | 7–9 | 13–15 |
| On-map labels: minor | 6.5–9 | 6.4–8.5 | 6–7 | 5.5–6.5 | 10–12 |
| Area/region names (spaced caps) | 10–18, alpha ≤0.9 | 9–14 | 8–11 | 7–9 | 12–16 |
| Sources / credit | 8.5–10 | 8–9 | 6.5–7.5 | 5.5–6.5 | 11–12 |

The ratio matters more than the absolute numbers: **largest on-map label ≈ 1/5 of title size**;
on-map major labels ≈ legend body size. If an on-map name approaches subtitle size, it is too big.

## Pairing and roles

- Classic: Cinzel (spaced caps: title, region names, legend heads) + Cormorant Garamond (names,
  italic for water and subject features) + EB Garamond (dense tables/sources) + Playfair Display
  (big numerals). All SIL OFL. Bundle the static TTFs.
- Modern: one humanist sans in 2–3 weights + one serif italic for water.
- Expressive: one display face is fine, but keep a legible face for any data.
- Italic = water and living/natural features named as such; upright = landforms, places;
  caps + tracking = regions and administrative areas.

## Halos

Paper-colored stroke, 1.5–2.5 pt, alpha 0.55–0.9. Thicker only for text on very busy imagery,
and then consider moving the label instead. On dark styles use a dark halo (text-shadow
stack) and light text.

## Spacing

- Tracking: caps +5–15 %; spaced area names use real letter-spacing (or `' '.join(text)`).
- Line spacing in multi-line labels 1.1–1.25.
- Legend rows on a fixed baseline grid; rules 0.5 pt at reduced alpha between groups.
