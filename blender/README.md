# 3-D relief render of the 22 x 28 poster

Tested with Blender 4.2 (Cycles). Needs only Blender; no extra Python packages.

1. Put these three files in one folder: `build_scene.py`, `Giant_Sequoia_Groves_Southern_Sierra_22x28.jpg`, `heightmap_16bit_2416x4523.png`.
2. Quick draft (about 1 minute on a laptop CPU):

```bash
blender -b -P build_scene.py -- --poster Giant_Sequoia_Groves_Southern_Sierra_22x28.jpg --height heightmap_16bit_2416x4523.png --render draft.png --width 1100 --samples 64 --save scene.blend
```

3. Final print-size render (6600 px wide is 300 dpi at 22 in; use `--gpu` if you have a supported GPU, and expect a long CPU render):

```bash
blender -b -P build_scene.py -- --poster Giant_Sequoia_Groves_Southern_Sierra_22x28.jpg --height heightmap_16bit_2416x4523.png --render final.png --width 6600 --samples 128 --stride 1
```

Options: `--exag` vertical exaggeration (default 2.5; 1 is true scale), `--sun-az` / `--sun-alt` light direction in degrees (default 315 / 44, i.e. upper left), `--sun` light strength, `--stride 1` for the full 30 m terrain mesh (about 22 M triangles, needs roughly 6-8 GB of RAM), `--save scene.blend` to open the scene in Blender and tweak it.

Only the map rectangle is raised; the title, legend and margins stay flat on the paper sheet. The poster image is the colour texture, so its own printed hillshade is still visible under the real shadows. Edit `--exag` lower if the double shading looks heavy.
