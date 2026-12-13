#!/usr/bin/env python3
"""Read-only structural audit of the Blender Studio Rain v4 CC-BY 4.0 rig study asset."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import bpy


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


def collection_tree(collection):
    return {
        "name": collection.name,
        "direct_objects": len(collection.objects),
        "all_objects": len(collection.all_objects),
        "children": [collection_tree(child) for child in collection.children],
    }


def object_summary(obj):
    summary = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "collections": [collection.name for collection in obj.users_collection],
        "hidden_viewport": bool(obj.hide_viewport),
        "hidden_render": bool(obj.hide_render),
        "dimensions": vector(obj.dimensions),
        "modifiers": [
            {
                "name": modifier.name,
                "type": modifier.type,
                "target": getattr(getattr(modifier, "object", None), "name", None),
            }
            for modifier in obj.modifiers
        ],
        "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
    }
    if obj.type == "MESH":
        mesh = obj.data
        shape_keys = mesh.shape_keys.key_blocks if mesh.shape_keys else []
        summary.update({
            "vertices": len(mesh.vertices),
            "edges": len(mesh.edges),
            "polygons": len(mesh.polygons),
            "vertex_groups": [group.name for group in obj.vertex_groups],
            "shape_keys": [key.name for key in shape_keys],
        })
    elif obj.type == "ARMATURE":
        bones = list(obj.data.bones)
        pose_bones = list(obj.pose.bones)
        constraint_types = Counter(
            constraint.type
            for pose_bone in pose_bones
            for constraint in pose_bone.constraints
        )
        summary.update({
            "bone_count": len(bones),
            "deform_bone_count": sum(1 for bone in bones if bone.use_deform),
            "bones": [
                {
                    "name": bone.name,
                    "parent": bone.parent.name if bone.parent else None,
                    "use_deform": bool(bone.use_deform),
                    "head": vector(bone.head_local),
                    "tail": vector(bone.tail_local),
                }
                for bone in bones
            ],
            "pose_bone_count": len(pose_bones),
            "pose_constraint_types": dict(constraint_types),
            "pose_bones_with_custom_shapes": [
                {
                    "bone": pose_bone.name,
                    "shape": pose_bone.custom_shape.name if pose_bone.custom_shape else None,
                    "constraints": [
                        {
                            "name": constraint.name,
                            "type": constraint.type,
                            "target": getattr(getattr(constraint, "target", None), "name", None),
                            "subtarget": getattr(constraint, "subtarget", None),
                            "influence": round(float(getattr(constraint, "influence", 0.0)), 4),
                            "mute": bool(constraint.mute),
                        }
                        for constraint in pose_bone.constraints
                    ],
                }
                for pose_bone in pose_bones
                if pose_bone.custom_shape or pose_bone.constraints
            ],
        })
    return summary


def main():
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    objects = list(bpy.data.objects)
    object_type_counts = Counter(obj.type for obj in objects)
    armatures = [obj for obj in objects if obj.type == "ARMATURE"]
    meshes = [obj for obj in objects if obj.type == "MESH"]

    actions = []
    for action in bpy.data.actions:
        try:
            frame_range = vector(action.frame_range)
        except Exception:
            frame_range = None
        try:
            fcurve_count = len(action.fcurves)
        except Exception:
            fcurve_count = None
        actions.append({
            "name": action.name,
            "frame_range": frame_range,
            "fcurve_count": fcurve_count,
            "layer_count": len(action.layers) if hasattr(action, "layers") else None,
            "slots": [slot.name for slot in action.slots] if hasattr(action, "slots") else [],
        })

    nla_tracks = []
    driver_count = 0
    for obj in objects:
        animation_data = obj.animation_data
        if not animation_data:
            continue
        driver_count += len(animation_data.drivers)
        for track in animation_data.nla_tracks:
            nla_tracks.append({
                "object": obj.name,
                "track": track.name,
                "strips": [
                    {
                        "name": strip.name,
                        "action": strip.action.name if strip.action else None,
                        "frame_start": round(float(strip.frame_start), 4),
                        "frame_end": round(float(strip.frame_end), 4),
                    }
                    for strip in track.strips
                ],
            })

    materials = []
    for material in bpy.data.materials:
        node_types = Counter()
        if material.use_nodes and material.node_tree:
            node_types.update(node.type for node in material.node_tree.nodes)
        materials.append({
            "name": material.name,
            "use_nodes": bool(material.use_nodes),
            "node_types": dict(node_types),
            "diffuse_color": vector(material.diffuse_color),
        })

    images = []
    for image in bpy.data.images:
        path = bpy.path.abspath(image.filepath) if image.filepath else ""
        images.append({
            "name": image.name,
            "filepath": image.filepath,
            "source": image.source,
            "size": vector(image.size),
            "channels": image.channels,
            "packed": bool(image.packed_file),
            "external_file_exists": Path(path).exists() if path else None,
        })

    object_constraints = Counter(
        constraint.type
        for obj in objects
        for constraint in obj.constraints
    )
    library_links = [
        {"name": library.name, "filepath": library.filepath}
        for library in bpy.data.libraries
    ]
    all_collections = list(bpy.data.collections)
    nested_collection_names = {
        child.name for collection in all_collections for child in collection.children
    }
    root_collections = [
        collection for collection in all_collections
        if collection.name not in nested_collection_names
    ]

    scene_summaries = [
        {
            "name": scene.name,
            "frame_start": scene.frame_start,
            "frame_end": scene.frame_end,
            "fps": scene.render.fps,
            "render_engine": scene.render.engine,
            "camera": scene.camera.name if scene.camera else None,
        }
        for scene in bpy.data.scenes
    ]

    report = {
        "status": "PASS",
        "purpose": "Read-only structural rig and asset-pipeline study; not a Gojo/Sukuna model and not a production deliverable",
        "source_asset": {
            "name": "Rain v4",
            "publisher": "Blender Studio",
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
        "scene_count": len(bpy.data.scenes),
        "scenes": scene_summaries,
        "collection_count": len(bpy.data.collections),
        "collections": [collection_tree(collection) for collection in root_collections],
        "object_count": len(objects),
        "object_type_counts": dict(object_type_counts),
        "objects": [object_summary(obj) for obj in sorted(objects, key=lambda item: (item.type, item.name))],
        "armature_count": len(armatures),
        "mesh_object_count": len(meshes),
        "actions": actions,
        "nla_tracks": nla_tracks,
        "driver_count": driver_count,
        "object_constraint_types": dict(object_constraints),
        "material_count": len(materials),
        "materials": materials,
        "image_count": len(images),
        "images": images,
        "library_links": library_links,
    }

    output_path = output_dir / "rain-v4-rig-report.json"
    output_path.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    attribution = (
        "Rain v4 character and rig study asset by Blender Studio.\n"
        "Source: " + args.source_url + "\n"
        "License: " + args.source_license + "\n"
        "This workflow downloads the source file for read-only inspection and does not upload or redistribute it.\n"
    )
    (output_dir / "rain-v4-attribution.txt").write_text(attribution, encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "blender_version": bpy.app.version_string,
        "object_count": len(objects),
        "object_type_counts": dict(object_type_counts),
        "armatures": [{"name": obj.name, "bones": len(obj.data.bones)} for obj in armatures],
        "meshes": len(meshes),
        "actions": len(actions),
        "nla_tracks": len(nla_tracks),
        "drivers": driver_count,
        "materials": len(materials),
        "images": len(images),
        "report_path": str(output_path),
    }, indent=2))


if __name__ == "__main__":
    main()
