# sequoia-grove-map

Print wall map of the southern Sierra giant sequoia groves. Use the **ecological-map** skill (house
style) and the **cartography** skill (label rules + QA) in `.claude/skills/` for any change to the map.

- Render: `python3 scripts/04_map.py 300 output/<name>.png` (24×36) or `PROFILE=22x28 python3 scripts/04_map.py 300 ...`.
  Preview at 60 dpi first. `data/proc/` must be built by the prep scripts (see README); large inputs aren't committed.
- Before showing a render: `map_qa.audit(fig, map_ax=ax, profile='poster')` (from
  `.claude/skills/cartography/scripts/map_qa.py`) just before `fig.savefig` must PASS. Leaders should carry
  `gid='leader'`, region names `gid='area'`, and `text_on_path` glyphs `map_qa.add_path_label(...)`.
  These tags are not in `04_map.py` yet, so add them the first time you touch the labeling code.
- Hand label fixes go in `NUDGE_PX`, `BADGE_NUDGE_IN` (in `04_map.py`) with a reason comment.
- Both editions share one extent; type scales with `FS` (22×28 = 0.8). Keep them in step.
- Final outputs: `output/Giant_Sequoia_Groves_Southern_Sierra_<size>.jpg` + `.pdf`.
