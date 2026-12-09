#!/usr/bin/env python3
"""Make brain.usdz (Apple AR Quick Look / Reality Composer) from brain.glb.

Keeps every named part as its own mesh, coloured by brain system, in metres
(life size). The model sits with its lowest point at y = 0 so AR Quick Look
places it on the table or floor rather than half inside it.

Usage (from tools/brainbee): python3 build/make_usdz.py
Needs: trimesh, numpy, usd-core
"""
import json
from pathlib import Path

import numpy as np
import trimesh
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdUtils, Vt

HERE = Path(__file__).resolve().parent.parent
labels = json.loads((HERE / "labels.json").read_text())
groups = labels["groups"]
by_node = {f'{s["key"]}__{s["side"]}': s for s in labels["structures"]}


def linear(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


scene = trimesh.load(HERE / "brain.glb")
parts = {}
for node in scene.graph.nodes_geometry:
    T, g = scene.graph[node]
    m = scene.geometry[g].copy()
    m.apply_transform(T)
    parts[node] = m
lo = np.min([m.bounds[0] for m in parts.values()], 0)
hi = np.max([m.bounds[1] for m in parts.values()], 0)
shift = np.array([-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2])

usdc = HERE / "build" / "brain.usdc"
stage = Usd.Stage.CreateNew(str(usdc))
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
root = UsdGeom.Xform.Define(stage, "/Brain")
stage.SetDefaultPrim(root.GetPrim())
Usd.ModelAPI(root.GetPrim()).SetKind("component")
stage.GetRootLayer().customLayerData = {"creator": "STR-X Labs BrainBee app; source: HRA Allen_M_Brain v1.2, CC BY 4.0"}

mats = {}
for gkey, g in groups.items():
    path = f"/Brain/Materials/{gkey}"
    mat = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Surface")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*linear(g["colour"])))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.6)
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.0)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    mats[gkey] = mat

for node, m in sorted(parts.items()):
    s = by_node[node]
    mesh = UsdGeom.Mesh.Define(stage, f"/Brain/{node}")
    v = (m.vertices + shift).astype(np.float32)
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(v))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(m.faces), 3, np.int32)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(m.faces.astype(np.int32).ravel()))
    mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(m.vertex_normals.astype(np.float32)))
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    mesh.CreateDoubleSidedAttr(True)
    mesh.CreateExtentAttr([Gf.Vec3f(*v.min(0).tolist()), Gf.Vec3f(*v.max(0).tolist())])
    mesh.GetPrim().SetDisplayName(f'{s["name"]} ({"left" if s["side"] == "L" else "right"})')
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[s["group"]])

stage.GetRootLayer().Save()
out = HERE / "brain.usdz"
if out.exists():
    out.unlink()
assert UsdUtils.CreateNewARKitUsdzPackage(Sdf.AssetPath(str(usdc)), str(out))
usdc.unlink()
size = (hi - lo) * 100
print(f"brain.usdz: {len(parts)} parts, {out.stat().st_size / 1e6:.2f} MB, size {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} cm (w x h x l)")
