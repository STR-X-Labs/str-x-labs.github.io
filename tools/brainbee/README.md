# Mayo Clinic–MML–STR-X BrainBee WebApp experiment (v0.1)

Phone-first neuroanatomy study app for high school Brain Bee students: a labelled 3D brain, matching slices, quizzes and life-size AR. Education only.

## Files
- `index.html`, `app.css`, `app.js`: the app (three.js from `../../vendor/`, addons in `vendor/jsm/`; model-viewer loads only for AR).
- `brain.glb`: 144 labelled parts (72 teaching structures per side), glTF 2.0, metres, Y up, +Z anterior, -X left.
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

three.js (MIT) and model-viewer (Apache-2.0) are vendored with their licences.

## Rebuild
    pip install trimesh fast-simplification numpy scipy
    python3 build/build_brain.py path/to/Allen_M_Brain.glb

## Credits
Melissa Wren, PhD, Mayo Clinic MML · Dr Giselle Coelho · Cice Chen · W. D. Freeman
