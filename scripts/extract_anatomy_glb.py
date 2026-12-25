#!/usr/bin/env python3
"""Anatomy Builder 3D — Stage 1 Headless Blender Anatomical Mesh Extractor & Smoother.

Reads `anatomy_extract` from `project_manifest.json`, launches Blender in headless mode (`-b`),
extracts ONLY the requested body-part meshes from the cached Z-Anatomy 9-system GLBs,
applies Smooth Shading + Catmull-Clark Subdivision (level 1), normalizes the joint center to (0,0,0),
and exports one lightweight `build/anatomy_clean.glb` (~1–2 MB)!

Usage:
  python scripts/extract_anatomy_glb.py project_manifest.json
  python scripts/extract_anatomy_glb.py project_manifest.json --glb-dir ./z_anatomy/glb
  python scripts/extract_anatomy_glb.py project_manifest.json --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fetch_anatomy_library import default_cache_dir, ensure_library

BLENDER_WORKER = r'''
import json, sys
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
manifest_path = Path(argv[0])
glb_dir = Path(argv[1])
out_glb = Path(argv[2])

manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
ext_cfg = manifest["anatomy_extract"]
targets = ext_cfg["systems"]
anchor_tags = set(ext_cfg.get("anchor_parts", []))
ref_part = ext_cfg.get("scale_reference_part", "")
ref_target_span = float(ext_cfg.get("scale_target_height", 3.6))

def find_glb(name: str) -> Path:
    hits = list(glb_dir.rglob(name))
    if not hits:
        raise FileNotFoundError(f"Could not find {name} inside {glb_dir}")
    return hits[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
kept = []

for glb_name, wanted in targets.items():
    p = find_glb(glb_name)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(p))
    new_objs = [o for o in bpy.data.objects if o not in before]
    found = set()
    for o in new_objs:
        if o.type == "MESH" and o.name in wanted:
            tag = wanted[o.name]
            found.add(o.name)
            bpy.context.view_layer.update()
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            o.name = tag
            for poly in o.data.polygons:
                poly.use_smooth = True
            if not tag.startswith("skin_"):
                mod = o.modifiers.new(name="Subsurf", type="SUBSURF")
                mod.levels = 1
                mod.render_levels = 1
            kept.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    missing = set(wanted.keys()) - found
    print(f"[{glb_name}] Kept {len(found)}/{len(wanted)} | Missing: {missing}")

bpy.context.view_layer.update()
for o in kept:
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def world_bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts)), (min(p.y for p in pts), max(p.y for p in pts)), (min(p.z for p in pts), max(p.z for p in pts))

anchors = [o for o in kept if o.name in anchor_tags] or kept[:2]
pts = []
for a in anchors:
    pts.extend([a.matrix_world @ Vector(c) for c in a.bound_box])
center = sum(pts, Vector((0, 0, 0))) / max(1, len(pts))

ref_obj = bpy.data.objects.get(ref_part) if ref_part else kept[0]
_, _, rbz = world_bbox(ref_obj)
span = max(rbz[1] - rbz[0], 1e-4)
scale_factor = ref_target_span / span
print(f"Joint center={center} | ref={ref_obj.name} span={span:.4f} -> scale={scale_factor:.4f}")

for o in kept:
    for v in o.data.vertices:
        v.co = (v.co - center) * scale_factor
    o.data.update()

bpy.context.view_layer.update()
bpy.ops.object.select_all(action="SELECT")
out_glb.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(out_glb),
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_materials="NONE",
)
print(f"Exported clean smooth GLB ({len(kept)} parts) -> {out_glb} ({out_glb.stat().st_size/1024:.1f} KB)")
'''


def find_blender(explicit: str | None) -> str:
    if explicit and Path(explicit).exists():
        return explicit
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    # Common Windows / macOS install roots
    candidates: list[Path] = []
    bf_root = Path(r"C:\Program Files\Blender Foundation")
    if bf_root.exists():
        for sub in sorted(bf_root.glob("Blender*"), reverse=True):
            candidates.append(sub / "blender.exe")
    candidates.append(Path("/Applications/Blender.app/Contents/MacOS/Blender"))
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError(
        "Blender not found! Install Blender 4.x/5.x or pass --blender <path-to-blender>."
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract and smooth body-part meshes via headless Blender")
    ap.add_argument("manifest", type=Path, help="Path to project_manifest.json")
    ap.add_argument("--glb-dir", type=Path, default=None, help="Path to Z-Anatomy glb folder (auto-fetches if omitted)")
    ap.add_argument("--blender", type=str, default=None, help="Optional explicit path to blender executable")
    ap.add_argument("-o", "--output", type=Path, default=None, help="Output GLB path (default: <project>/build/anatomy_clean.glb)")
    args = ap.parse_args()

    mpath = args.manifest.resolve()
    base_dir = mpath.parent
    glb_dir = args.glb_dir.resolve() if args.glb_dir else ensure_library(default_cache_dir())
    out_glb = args.output.resolve() if args.output else (base_dir / "build" / "anatomy_clean.glb")
    blender_exe = find_blender(args.blender)

    with tempfile.TemporaryDirectory(prefix="anat_bpy_") as td:
        worker = Path(td) / "worker.py"
        worker.write_text(BLENDER_WORKER, encoding="utf-8")
        print(f"Running Blender headless ({blender_exe})...")
        proc = subprocess.run(
            [blender_exe, "-b", "-P", str(worker), "--", str(mpath), str(glb_dir), str(out_glb)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        for line in proc.stdout.splitlines():
            if any(k in line for k in ("[", "Joint center", "Exported clean", "Error")):
                print(" ", line)
        if proc.returncode != 0 or not out_glb.exists():
            print(proc.stderr)
            raise RuntimeError(f"Blender extraction failed (code={proc.returncode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
