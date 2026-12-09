# Mayo Clinic–MML–STR-X BrainBee WebApp experiment (v0.1)

Phone-first neuroanatomy study app for high school Brain Bee students: a labelled 3D brain, matching slices, quizzes and life-size AR. Education only.

## Files
- `index.html`, `app.css`, `app.js`: the app (three.js from `../../vendor/`, addons in `vendor/jsm/`; model-viewer loads only for AR).
- `brain.glb`: 146 parts (72 teaching structures per side plus one grey "unlabelled" part per side), glTF 2.0, metres, Y up, +Z anterior, +X = patient left.
- `brain.usdz`: Apple AR Quick Look / Reality Composer version of `brain.glb` (life size, resting on y = 0). Rebuild with `python3 build/make_usdz.py` after `build_brain.py` (needs `usd-core`).
- `brain-ar.png`: thumbnail inside the iPhone AR link (Safari needs an image as the link's first child).
- `brain.stl`: outer brain surface for 3D printing, millimetres.
- `labels.bin.gz` + `labels.json`: 0.8 mm label volume cut from the same model, used for the Slices tab.
- `facts.json`: one short description per structure. Edit text here.
- `build/build_brain.py`: regenerates the model, STL and label volume.

## Source and licence
Human Reference Atlas brain, HuBMAP CCF 3D Reference Object Library `VH_Male/v1.2/Allen_M_Brain.glb`
(https://github.com/hubmapconsortium/ccf-3d-reference-object-library), built from the Allen Human Reference Atlas – 3D
(Ding et al., 2016), licensed CC BY 4.0. The same HRA brain is on NIH 3D as 3DPX-020960. We merged the 141 source
structures per side into 72 teaching structures, simplified the meshes and derived the slice volume; white matter in
the slices is inferred as the space between labelled structures because the source white-matter surface is open.

Two corrections to the source, both checked by position (2026-12-09):
- Sides: the source's `_L` meshes sit at -x, but in the same HRA body frame the spleen and left kidney sit at +x,
  so -x is the patient's right. Sides here follow position, not the `_L`/`_R` suffix.
- Five source names do not match where their meshes sit (frontal pole, frontomarginal gyrus, atrium of the lateral
  ventricle, posteroventral putamen, perirhinal gyrus). They are shown grey as "unlabelled" and left out of the quiz.
  The two meshes that do sit at the front tip (rostral and paracingulate gyri in the source) are labelled frontal pole.

three.js (MIT) and model-viewer (Apache-2.0) are vendored with their licences.

## Rebuild
    pip install trimesh fast-simplification numpy scipy
    python3 build/build_brain.py path/to/Allen_M_Brain.glb

## Credits
Melissa Wren, PhD, Mayo Clinic MML · Dr Giselle Coelho · Cice Chen · W. D. Freeman
