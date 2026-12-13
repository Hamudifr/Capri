#!/usr/bin/env python3
"""Read-only topology and asset audit of Blender Studio's CC0 Human Base Meshes bundle."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import bmesh


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--source-license", required=True)
    parser.add_argument("--source-sha256", required=True)
    return parser.parse_args(argv)


def vector(value):
    try:
        return [round(float(component), 6) for component in value]
    except Exception:
        return None


def mesh_topology(mesh):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        return {
            "boundary_edges": sum(1 for edge in bm.edges if edge.is_boundary),
            "non_manifold_edges": sum(1 for edge in bm.edges if not edge.is_manifold),
            "wire_edges": sum(1 for edge in bm.edges if edge.is_wire),
        }
    finally:
        bm.free()


def mesh_summary(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    polygons = list(mesh.polygons)
    shape_keys = mesh.shape_keys.key_blocks if mesh.shape_keys else []
    topology = mesh_topology(mesh)
    return {
        "name": obj.name,
        "data_name": mesh.name,
        "dimensions": vector(obj.dimensions),
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(polygons),
        "triangles": sum(1 for polygon in polygons if len(polygon.vertices) == 3),
        "quads": sum(1 for polygon in polygons if len(polygon.vertices) == 4),
        "n_gons": sum(1 for polygon in polygons if len(polygon.vertices) > 4),
        "loop_triangles": len(mesh.loop_triangles),
        "topology": topology,
        "uv_layers": [layer.name for layer in mesh.uv_layers],
        "color_attributes": [attribute.name for attribute in mesh.color_attributes],
        "attributes": [
            {
                "name": attribute.name,
                "data_type": attribute.data_type,
                "domain": attribute.domain,
            }
            for attribute in mesh.attributes
        ],
        "shape_keys": [key.name for key in shape_keys],
        "vertex_groups": [group.name for group in obj.vertex_groups],
        "modifiers": [
            {
                "name": modifier.name,
                "type": modifier.type,
                "levels": getattr(modifier, "levels", None),
                "render_levels": getattr(modifier, "render_levels", None),
            }
            for modifier in obj.modifiers
        ],
        "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
        "collections": [collection.name for collection in obj.users_collection],
        "hidden_viewport": bool(obj.hide_viewport),
        "hidden_render": bool(obj.hide_render),
    }


def main():
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    objects = list(bpy.data.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    object_types = Counter(obj.type for obj in objects)
    reports = [mesh_summary(obj) for obj in sorted(meshes, key=lambda item: item.name)]

    collections = [
        {
            "name": collection.name,
            "direct_objects": len(collection.objects),
            "all_objects": len(collection.all_objects),
            "children": [child.name for child in collection.children],
        }
        for collection in bpy.data.collections
    ]

    report = {
        "status": "PASS",
        "purpose": "Read-only audit of source topology and sculpting bases; no character asset was modified",
        "source_asset": {
            "name": "Human Base Meshes v1.4.1",
            "publisher": "Blender Studio and community contributions",
            "url": args.source_url,
            "license": args.source_license,
            "sha256": args.source_sha256,
            "source_file_uploaded_or_redistributed": False,
        },
        "blender": {
            "version": bpy.app.version_string,
            "build_hash": bpy.app.build_hash.decode("utf-8", errors="replace") if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),
            "blend_filepath": bpy.data.filepath,
        },
        "object_count": len(objects),
        "object_type_counts": dict(object_types),
        "mesh_object_count": len(meshes),
        "mesh_objects": reports,
        "collections": collections,
        "material_names": [material.name for material in bpy.data.materials],
        "image_names": [image.name for image in bpy.data.images],
    }

    output_path = output_dir / "human-base-meshes-report.json"
    output_path.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    notice = (
        "Human Base Meshes v1.4.1 by Blender Studio and community contributors.\n"
        "Source: " + args.source_url + "\n"
        "License: " + args.source_license + " (public domain dedication).\n"
        "This workflow downloads the source bundle for read-only inspection and does not upload or redistribute the source bundle.\n"
    )
    (output_dir / "human-base-meshes-source-notice.txt").write_text(notice, encoding="utf-8")

    print(json.dumps({
        "status": report["status"],
        "blender_version": bpy.app.version_string,
        "object_count": len(objects),
        "object_type_counts": dict(object_types),
        "mesh_object_count": len(meshes),
        "mesh_objects": [
            {
                "name": mesh["name"],
                "vertices": mesh["vertices"],
                "polygons": mesh["polygons"],
                "quads": mesh["quads"],
                "n_gons": mesh["n_gons"],
                "shape_keys": len(mesh["shape_keys"]),
                "modifiers": [modifier["type"] for modifier in mesh["modifiers"]],
                "boundary_edges": mesh["topology"]["boundary_edges"],
                "non_manifold_edges": mesh["topology"]["non_manifold_edges"],
            }
            for mesh in reports
        ],
        "report_path": str(output_path),
    }, indent=2))


if __name__ == "__main__":
    main()
