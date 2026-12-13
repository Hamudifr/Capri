#!/usr/bin/env python3
"""Read-only topology and asset audit of Blender Studio's CC0 Human Base Meshes bundle."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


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
        "location": vector(obj.location),
        "rotation_euler": vector(obj.rotation_euler),
        "scale": vector(obj.scale),
        "world_location": vector(obj.matrix_world.translation),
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


def render_preview(name, source_objects, output_path, view_direction, apply_toon_male=False):
    if not source_objects:
        return False

    scene = bpy.data.scenes.new("Preview_" + name)
    collection = bpy.data.collections.new("PreviewObjects_" + name)
    scene.collection.children.link(collection)

    clay = bpy.data.materials.get("PreviewClay")
    if clay is None:
        clay = bpy.data.materials.new("PreviewClay")
        clay.diffuse_color = (0.52, 0.56, 0.62, 1.0)

    duplicates = []
    for source in source_objects:
        duplicate = source.copy()
        if source.data:
            duplicate.data = source.data.copy()
        collection.objects.link(duplicate)
        duplicate.matrix_world = source.matrix_world.copy()
        duplicate.hide_render = False
        duplicate.hide_viewport = False
        if duplicate.type == "MESH":
            duplicate.data.materials.clear()
            duplicate.data.materials.append(clay)
            if apply_toon_male and duplicate.data.shape_keys:
                for key in duplicate.data.shape_keys.key_blocks:
                    if key.name == "Toon_MALE":
                        key.value = 1.0
        duplicates.append(duplicate)

    corners = [
        duplicate.matrix_world @ Vector(corner)
        for duplicate in duplicates
        for corner in duplicate.bound_box
    ]
    minimum = Vector((
        min(point.x for point in corners),
        min(point.y for point in corners),
        min(point.z for point in corners),
    ))
    maximum = Vector((
        max(point.x for point in corners),
        max(point.y for point in corners),
        max(point.z for point in corners),
    ))
    center = (minimum + maximum) * 0.5
    extent = max(maximum - minimum)
    if extent <= 0:
        raise RuntimeError(f"Cannot frame empty preview group: {name}")

    camera_data = bpy.data.cameras.new("PreviewCamera_" + name)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent * 1.25
    camera = bpy.data.objects.new("PreviewCamera_" + name, camera_data)
    collection.objects.link(camera)
    offset = Vector(view_direction).normalized() * extent * 2.8
    camera.location = center + offset
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    if hasattr(scene.display.shading, "show_shadows"):
        scene.display.shading.show_shadows = True
    if hasattr(scene.display.shading, "show_cavity"):
        scene.display.shading.show_cavity = True
    if hasattr(scene.display.shading, "show_specular_highlight"):
        scene.display.shading.show_specular_highlight = True
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    if not Path(output_path).is_file() or Path(output_path).stat().st_size == 0:
        raise RuntimeError(f"Preview render was not created: {output_path}")
    return True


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

    body_objects = [
        obj for obj in bpy.data.objects
        if "Body Male - Stylized" in [collection.name for collection in obj.users_collection]
    ]
    head_objects = [
        obj for obj in bpy.data.objects
        if "Head - Stylized" in [collection.name for collection in obj.users_collection]
    ]
    generic_head = bpy.data.objects.get("Head - Generic Topology")
    planar_head = bpy.data.objects.get("Head - Planar")
    preview_specs = [
        ("body-male-stylized-front", body_objects, (0.0, -1.0, 0.0), False),
        ("body-male-stylized-three-quarter", body_objects, (4.0, -6.0, 3.0), False),
        ("head-stylized-front", head_objects, (0.0, -1.0, 0.0), False),
        ("head-stylized-three-quarter", head_objects, (4.0, -6.0, 3.0), False),
        ("body-and-head-source-layout", body_objects + head_objects, (4.0, -6.0, 3.0), False),
        ("generic-head-toon-male", [generic_head] if generic_head else [], (0.0, -1.0, 0.0), True),
        ("planar-head", [planar_head] if planar_head else [], (0.0, -1.0, 0.0), False),
    ]
    preview_images = []
    for preview_name, preview_objects, direction, apply_toon in preview_specs:
        preview_path = output_dir / (preview_name + ".png")
        if render_preview(preview_name, preview_objects, preview_path, direction, apply_toon):
            preview_images.append(preview_path.name)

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
        "preview_images": preview_images,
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
        "preview_images": preview_images,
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
