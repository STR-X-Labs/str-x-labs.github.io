#!/usr/bin/env python3
"""Build the BrainBee web app's brain assets from the Human Reference Atlas brain.

Source (CC BY 4.0): HuBMAP CCF 3D Reference Object Library, VH_Male/v1.2/Allen_M_Brain.glb
  https://github.com/hubmapconsortium/ccf-3d-reference-object-library
  Built from the Allen Human Reference Atlas - 3D (Ding et al., 2016); the same HRA
  brain is published on NIH 3D as 3DPX-020960.

Outputs (written next to this folder's parent):
  brain.glb        merged, simplified teaching structures (metres, glTF Y-up)
  brain.stl        whole-brain surface for 3D printing / NIH 3D upload
  labels.bin.gz    uint8 label volume for slices (see labels.json for shape and spacing)
  labels.json      volume header + structure list (id, name, side, group, colour)

Usage: python3 build_brain.py path/to/Allen_M_Brain.glb
Needs: trimesh, fast-simplification, numpy, scipy
"""
import gzip
import json
import sys
from pathlib import Path

import fast_simplification
import numpy as np
import trimesh
from scipy import ndimage

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent
PITCH = 0.0008  # 0.8 mm voxels for slices

GROUPS = {
    "frontal":   ("Frontal lobe",      "#5b8def"),
    "parietal":  ("Parietal lobe",     "#f2c14e"),
    "temporal":  ("Temporal lobe",     "#5fc27a"),
    "occipital": ("Occipital lobe",    "#b07ce8"),
    "insula":    ("Insula",            "#3cc6c0"),
    "limbic":    ("Limbic system",     "#f08a4b"),
    "basal":     ("Basal ganglia",     "#e0559a"),
    "dien":      ("Diencephalon",      "#e5534b"),
    "stem":      ("Brainstem",         "#c9a27e"),
    "cereb":     ("Cerebellum",        "#f4a3c4"),
    "vent":      ("Ventricles",        "#22d3ee"),
    "wm":        ("White matter",      "#e9e4d8"),
    "olf":       ("Olfactory & basal forebrain", "#9bbf85"),
    "unl":       ("Unlabelled", "#6b7280"),
}

# teaching id -> (display name, group, [source base names without Allen_ prefix and _L/_R suffix])
S = {
 "precentral": ("Precentral gyrus", "frontal", ["precentral_gyrus"]),
 "sfg": ("Superior frontal gyrus", "frontal", ["superior_frontal_gyrus"]),
 "mfg": ("Middle frontal gyrus", "frontal", ["middle_frontal_gyrus"]),
 "ifg_tri": ("Inferior frontal gyrus, triangular part", "frontal", ["inferior_frontal_gyrus_triangular_part"]),
 "ifg_oper": ("Inferior frontal gyrus, opercular part", "frontal", ["inferior_frontal_gyrus_opercular_part", "frontal_operculum"]),
 "orbital": ("Orbital gyri", "frontal", ["medial_orbital_gyrus", "anterior_intermediate_orbital_gyrus", "posterior_intermediate_orbital_gyrus", "lateral_orbital_gyrus"]),
 "rectus": ("Gyrus rectus", "frontal", ["gyrus_rectus_straight_gyrus"]),
 "frontal_pole": ("Frontal pole", "frontal", ["rostral_gyrus", "paracingulate_gyrus"]),  # the two meshes that actually sit at the front tip
 "paracentral": ("Paracentral lobule", "frontal", ["paracentral_lobule_rostral_part", "paracentral_lobule_caudal_part"]),
 "postcentral": ("Postcentral gyrus", "parietal", ["postcentral_gyrus"]),
 "spl": ("Superior parietal lobule", "parietal", ["supraparietal_lobule"]),
 "supramarginal": ("Supramarginal gyrus", "parietal", ["supramarginal_gyrus", "parietal_operculum"]),
 "angular": ("Angular gyrus", "parietal", ["angular_gyrus"]),
 "precuneus": ("Precuneus", "parietal", ["precuneus"]),
 "stg": ("Superior temporal gyrus", "temporal", ["superior_temporal_gyrus", "planum_polare"]),
 "heschl": ("Heschl's gyrus (transverse temporal gyrus)", "temporal", ["transverse_temporal_gyrus_Heschls_gyrus"]),
 "planum_temporale": ("Planum temporale", "temporal", ["planum_temporale"]),
 "mtg": ("Middle temporal gyrus", "temporal", ["middle_temporal_gyrus"]),
 "itg": ("Inferior temporal gyrus", "temporal", ["inferior_temporal_gyrus"]),
 "fusiform": ("Fusiform gyrus", "temporal", ["occipitotemporal_fusiform_gyrus_temporal_part", "lateral_occipitotemporal_fusiform_gyrus_occipital_part"]),
 "temporal_pole": ("Temporal pole", "temporal", ["temporal_pole"]),
 "cuneus": ("Cuneus", "occipital", ["cuneus"]),
 "lingual": ("Lingual gyrus", "occipital", ["lingual_gyrus_medial_occipitotemporal_gyrus"]),
 "occ_lat": ("Lateral occipital gyri", "occipital", ["superior_occipital_gyrus", "inferior_occipital_gyrus"]),
 "occ_pole": ("Occipital pole", "occipital", ["occipital_pole"]),
 "insula": ("Insula", "insula", ["long_insular_gyri", "short_insular_gyri", "limen_insula", "frontal_agranular_insular_cortex_area_Fl", "temporal_agranular_insular_cortex_area_Tl"]),
 "acc": ("Anterior cingulate gyrus", "limbic", ["cingulate_gyrus_rostral_anterior_part", "subcallosal_gyrus_parolfactory_gyrus"]),
 "pcc": ("Posterior cingulate gyrus", "limbic", ["cingulate_gyrus_caudal_posterior_part", "ingulo_parahippocampal_isthmus"]),
 "parahippocampal": ("Parahippocampal gyrus", "limbic", ["anterior_parahippocampal_gyrus", "posterior_parahippocampal_gyrus", "gyrus_ambiens"]),
 "hippocampus": ("Hippocampus", "limbic", ["head_of_hippocampus", "body_of_hippocampus", "tail_of_hippocampus"]),
 "amygdala": ("Amygdala", "limbic", ["amygdaloid_complex", "anterior_amygdaloid_area", "central_nuclear_group", "lateral_nucleus", "basolateral_nucleus_basal_nucleus", "basomedial_nucleus_accessory_basal_nucleus", "anterior_cortical_nucleus", "posterior_cortical_nucleus", "medial_nucleus", "amygdalohippocampal_area"]),
 "fornix": ("Fornix", "limbic", ["fornix", "mammillothalamic_tract"]),
 "septal": ("Septal nuclei", "limbic", ["septal_nuclei"]),
 "caudate": ("Caudate nucleus", "basal", ["head_of_caudate", "body_of_caudate", "tail_of_caudate"]),
 "putamen": ("Putamen", "basal", ["putamen"]),
 "pallidus": ("Globus pallidus", "basal", ["external_segment_of_globus_pallidus", "internal_segment_of_globus_pallidus"]),
 "accumbens": ("Nucleus accumbens", "basal", ["nucleus_accumbens"]),
 "claustrum": ("Claustrum", "basal", ["claustrum"]),
 "stn": ("Subthalamic nucleus", "basal", ["subthalamic_nucleus"]),
 "thalamus": ("Thalamus", "dien", ["thalamus", "anterior_nuclear_complex_of_thalamus", "lateral_dorsal_nucleus_of_thalamus", "mediodorsal_nucleus_of_thalamus", "reuniens_nucleus_medioventral_nucleus_of_thalamus", "lateral_posterior_nucleus_of_thalamus", "pulvinar_of_thalamus", "ventral_anterior_nucleus_of_thalamus", "ventral_lateral_nucleus_of_thalamus", "ventral_posterior_lateral_nucleus", "ventral_posterior_medial_nucleus", "dorsal_lateral_geniculate_nucleus", "medial_geniculate_nuclei", "centromedian_nucleus_of_thalamus", "parafascicular_nucleus_of_thalamus", "midline_nuclear_complex"]),
 "hypothalamus": ("Hypothalamus", "dien", ["hypothalamus", "mammillary_region_of_HTH", "supraoptic_region_of_HTH", "preoptic_region_of_HTH", "tuberal_region_of_HTH"]),
 "epithalamus": ("Pineal gland and habenula", "dien", ["pineal_body", "habenular_nuclei"]),
 "zona_incerta": ("Zona incerta", "dien", ["zona_incerta"]),
 "tectum": ("Superior colliculus", "stem", ["superior_colliculus", "pretectal_region"]),
 "inf_coll": ("Inferior colliculus", "stem", ["inferior_colliculus"]),
 "mb_teg": ("Midbrain tegmentum", "stem", ["midbrain_tegmentum"]),
 "red": ("Red nucleus", "stem", ["red_nucleus"]),
 "nigra": ("Substantia nigra", "stem", ["substantia_nigra"]),
 "peduncle": ("Cerebral peduncle", "stem", ["cerebral_peduncle_crus_cerebri"]),
 "pons": ("Pons", "stem", ["basilar_part_of_pons", "pontine_tegmentum"]),
 "medulla": ("Medulla oblongata", "stem", ["tegmentum_of_medulla_oblongata"]),
 "pyramid": ("Medullary pyramid", "stem", ["pyramidal_part_of_medulla_oblongata"]),
 "olive": ("Inferior olive", "stem", ["inferior_olive"]),
 "vermis": ("Cerebellar vermis", "cereb", ["cerebellar_vermis"]),
 "cb_hemi": ("Cerebellar hemisphere", "cereb", ["paravermis_of_cerebellum", "lateral_hemisphere_of_cerebellum"]),
 "cb_nuclei": ("Deep cerebellar nuclei", "cereb", ["cerebellar_deep_nuclei"]),
 "scp": ("Superior cerebellar peduncle", "cereb", ["superior_cerebellar_peduncle_brachium_conjunctivum"]),
 "mcp": ("Middle cerebellar peduncle", "cereb", ["middle_cerebellar_peduncle"]),
 "icp": ("Inferior cerebellar peduncle", "cereb", ["inferior_cerebellar_peduncle"]),
 "lat_vent": ("Lateral ventricle", "vent", ["anterior_horn_of_lateral_ventricle", "body_of_lateral_ventricle", "posterior_horn_of_lateral_ventricle", "inferior_horn_of_lateral_ventricle"]),
 "third_vent": ("Third ventricle", "vent", ["third_ventricle"]),
 "aqueduct": ("Cerebral aqueduct", "vent", ["cerebral_aqueduct"]),
 "fourth_vent": ("Fourth ventricle", "vent", ["fourth_ventricle", "central_canal_of_medulla_oblongata"]),
 "cc": ("Corpus callosum", "wm", ["corpus_callosum"]),
 "ac": ("Anterior commissure", "wm", ["anterior_commissure"]),
 "optic": ("Optic tract and chiasm", "wm", ["optic_tract"]),
 "optic_rad": ("Optic radiation", "wm", ["optic_radiation"]),
 "wm_fore": ("Cerebral white matter", "wm", ["white_matter_of_forebrain"]),
 "wm_hind": ("Hindbrain white matter", "wm", ["white_matter_of_hindbrain"]),
 "olf_bulb": ("Olfactory bulb and tract", "olf", ["olfactory_bulb", "anterior_olfactory_nucleus", "olfactory_tract", "lateral_olfactory_gyrus"]),
 "piriform": ("Piriform (olfactory) cortex", "olf", ["piriform_region"]),
 "basal_forebrain": ("Basal forebrain", "olf", ["basal_forebrain", "bed_nucleus_of_stria_terminalis"]),
 # Source meshes whose names do not match where they sit in the model (checked 2026-12-09):
 # "frontal pole" and "frontomarginal gyrus" lie far behind the front of the brain, the "atrium of the lateral
 # ventricle" lies at the front, "posteroventral putamen" lies high on the midline and "perirhinal gyrus" lies too
 # far back. Left unnamed rather than guessed.
 "unlabelled": ("Unlabelled region (source label under review)", "unl", ["frontal_pole", "frontomarginal_gyrus", "atrium_of_lateral_ventricle", "posteroventral_putamen", "perirhinal_gyrus_rostral_part_of_FuGt"]),
}

# voxel paint order: containers first, small/deep structures later, ventricles last
FIRST = ["wm_fore", "wm_hind"]
LAST = ["cc", "ac", "fornix", "optic", "optic_rad", "lat_vent", "third_vent", "aqueduct", "fourth_vent"]


def main():
    scene = trimesh.load(SRC)
    world = {}
    for node in scene.graph.nodes_geometry:
        T, gname = scene.graph[node]
        m = scene.geometry[gname].copy()
        m.apply_transform(T)
        world[gname] = m

    lo, hi = np.min([m.bounds[0] for m in world.values()], 0), np.max([m.bounds[1] for m in world.values()], 0)
    centre = (lo + hi) / 2
    for m in world.values():
        m.apply_translation(-centre)

    used = set()
    parts = {}  # (tid, side) -> mesh
    # The source's "_L" meshes sit at -x, but in the same HRA body frame the spleen and left kidney sit at +x
    # (+y up, +z anterior), so -x is the patient's RIGHT. Sides are therefore taken from position, not the suffix.
    SRC_SUFFIX = {"L": "R", "R": "L"}  # our side -> source suffix
    for tid, (_, _, bases) in S.items():
        for side in ("L", "R"):
            ms = []
            for b in bases:
                key = f"Allen_{b}_{SRC_SUFFIX[side]}"
                if key in world:
                    ms.append(world[key]); used.add(key)
            if tid == "optic" and side == "R" and "VH_M_optic_chiasm" in world:
                ms.append(world["VH_M_optic_chiasm"]); used.add("VH_M_optic_chiasm")
            if ms:
                parts[(tid, side)] = trimesh.util.concatenate(ms)
    missing = sorted(set(world) - used)
    if missing:
        raise SystemExit(f"unmapped source structures: {missing}")

    # ----- structure table and ids
    structs = []
    sid = {}
    for tid, (name, grp, _) in S.items():
        for side in ("L", "R"):
            if (tid, side) in parts:
                sid[(tid, side)] = len(structs) + 1
                structs.append({"id": len(structs) + 1, "key": tid, "side": side, "name": name, "group": grp,
                                "colour": GROUPS[grp][1]})

    # ----- simplified GLB
    out = trimesh.Scene()
    total = 0
    for (tid, side), m in parts.items():
        f = len(m.faces)
        target = 6000 if tid.startswith("wm_") else max(260, int(f * 0.22))
        if f > target:
            red = 1 - target / f
            v, fc = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=red)
            m2 = trimesh.Trimesh(v, fc, process=True)
        else:
            m2 = m.copy()
        m2.merge_vertices()
        m2.fix_normals()
        col = GROUPS[S[tid][1]][1]
        srgb = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        rgba = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb] + [1.0]  # glTF wants linear
        mat = trimesh.visual.material.PBRMaterial(name=f"{tid}_{side}", baseColorFactor=rgba, roughnessFactor=0.65, metallicFactor=0.0)
        m2.visual = trimesh.visual.TextureVisuals(material=mat)
        out.add_geometry(m2, node_name=f"{tid}__{side}", geom_name=f"{tid}__{side}")
        total += len(m2.faces)
    glb = out.export(file_type="glb", include_normals=True)
    (OUT / "brain.glb").write_bytes(glb)
    print(f"brain.glb: {len(parts)} parts, {total} faces, {len(glb)/1e6:.2f} MB")

    # whole-brain surface for printing: cortex + cerebellum + brainstem outer structures
    outer_groups = {"frontal", "parietal", "temporal", "occipital", "insula", "stem", "cereb", "olf"}
    shell = trimesh.util.concatenate([m for (tid, side), m in parts.items() if S[tid][1] in outer_groups])
    v, fc = fast_simplification.simplify(shell.vertices.astype(np.float32), shell.faces.astype(np.int32), target_reduction=0.85)
    stl = trimesh.Trimesh(v * 1000.0, fc)  # millimetres for printing
    (OUT / "brain.stl").write_bytes(stl.export(file_type="stl"))
    print(f"brain.stl: {len(fc)} faces")

    # ----- voxel label volume
    lo2 = np.min([m.bounds[0] for m in parts.values()], 0) - 2 * PITCH
    hi2 = np.max([m.bounds[1] for m in parts.values()], 0) + 2 * PITCH
    shape = np.ceil((hi2 - lo2) / PITCH).astype(int) + 1
    vol = np.zeros(shape, np.uint8)
    order = [k for k in parts if k[0] in FIRST] + \
            [k for k in parts if k[0] not in FIRST and k[0] not in LAST] + \
            [k for k in parts if k[0] in LAST]
    # put larger non-container structures first so small nuclei are not overwritten
    mid = [k for k in parts if k[0] not in FIRST and k[0] not in LAST]
    mid.sort(key=lambda k: -parts[k].area)
    order = [k for k in parts if k[0] in FIRST] + mid + [k for k in parts if k[0] in LAST]
    for key in order:
        m = parts[key]
        pts = m.sample(int(max(4000, m.area / (PITCH * PITCH) * 3)))
        pts = np.vstack([pts, m.vertices])
        idx = np.floor((pts - lo2) / PITCH).astype(int)
        idx = np.clip(idx, 0, shape - 1)
        mask = np.zeros(shape, bool)
        mask[idx[:, 0], idx[:, 1], idx[:, 2]] = True
        sl = ndimage.find_objects(mask.astype(np.uint8))[0]
        sl = tuple(slice(max(s.start - 2, 0), min(s.stop + 2, n)) for s, n in zip(sl, shape))
        sub = mask[sl]
        sub = ndimage.binary_closing(sub, iterations=1)
        filled = ndimage.binary_fill_holes(sub)
        if filled.sum() < sub.sum() * 1.05:  # open surface: fill slice by slice, keep voxels filled along >= 2 axes
            votes = np.zeros(sub.shape, np.uint8)
            for ax in range(3):
                f2 = np.zeros_like(sub)
                for i in range(sub.shape[ax]):
                    s = [slice(None)] * 3; s[ax] = i
                    f2[tuple(s)] = ndimage.binary_fill_holes(sub[tuple(s)])
                votes += f2
            filled = (votes >= 2) | sub
        region = vol[sl]
        region[filled] = sid[key]
    # Fill gaps inside the brain: specks within ~1 mm take the nearest label; larger interior
    # spaces in the cerebrum are white matter (the source white-matter mesh is an open surface).
    env = ndimage.binary_closing(vol > 0, iterations=3)
    for ax in range(3):
        for i in range(env.shape[ax]):
            s_ = [slice(None)] * 3; s_[ax] = i
            env[tuple(s_)] = ndimage.binary_fill_holes(env[tuple(s_)])
    env = ndimage.binary_erosion(env, iterations=3) | (vol > 0)
    gaps = env & (vol == 0)
    dist, (ix, iy, iz) = ndimage.distance_transform_edt(vol == 0, return_indices=True)
    near = vol[ix, iy, iz]
    by_id = {v_: k for k, v_ in sid.items()}
    cerebral = np.zeros(256, bool)
    side_of = np.zeros(256, np.uint8)
    for (tid, side), i_ in sid.items():
        cerebral[i_] = S[tid][1] not in ("stem", "cereb", "unl")
        side_of[i_] = 0 if side == "L" else 1
    wm_ids = np.array([sid[("wm_fore", "L")], sid[("wm_fore", "R")]], np.uint8)
    fill = np.where((dist > 1.5) & cerebral[near], wm_ids[side_of[near]], near)
    vol[gaps] = fill[gaps]
    print(f"gap voxels filled: {int(gaps.sum())}")
    (OUT / "labels.bin.gz").write_bytes(gzip.compress(vol.transpose(2, 1, 0).tobytes(order="C"), 9))
    hdr = {
        "shape_xyz": [int(x) for x in shape],
        "order": "x fastest, then y, then z (bytes = vol[z][y][x])",
        "spacing_m": PITCH,
        "origin_m": [float(x) for x in lo2],
        "axes": "x: patient right (-) to patient left (+); y: inferior (-) to superior (+); z: posterior (-) to anterior (+)",
        "structures": structs,
        "groups": {k: {"name": v[0], "colour": v[1]} for k, v in GROUPS.items()},
        "source": "HuBMAP Human Reference Atlas, Allen_M_Brain v1.2 (CC BY 4.0); Allen Human Reference Atlas - 3D (Ding et al., 2016)",
    }
    (OUT / "labels.json").write_text(json.dumps(hdr, indent=1))
    counts = np.bincount(vol.ravel(), minlength=len(structs) + 1)
    empty = [s["name"] + "_" + s["side"] for s in structs if counts[s["id"]] == 0]
    print(f"labels: shape {shape.tolist()}, {np.count_nonzero(vol)} labelled voxels, gz {(OUT/'labels.bin.gz').stat().st_size/1e3:.0f} kB, empty: {empty}")


if __name__ == "__main__":
    main()
