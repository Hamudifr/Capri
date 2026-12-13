#!/usr/bin/env python3
"""Headless Blender runtime smoke test. This is a technical fixture, not character art."""

import argparse
import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(argv)


def clear_scene():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def add_camera(scene, output_path):
    camera_data = bpy.data.cameras.new("RuntimeSmokeCamera")
    camera = bpy.data.objects.new("RuntimeSmokeCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (4.2, -6.5, 2.8)
    target = Vector((0.0, 0.0, 1.0))
    camera.rotation_euler = (target - Vector(camera.location)).to_track_quat("-Z", "Y").to_euler()
    camera_data.lens = 55
    scene.camera = camera

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    if hasattr(scene.display.shading, "show_shadows"):
        scene.display.shading.show_shadows = True
    if hasattr(scene.display.shading, "show_cavity"):
        scene.display.shading.show_cavity = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(output_path)


def build_rigged_fixture():
    scene = bpy.context.scene
    arm_data = bpy.data.armatures.new("RuntimeSmokeRig")
    arm_obj = bpy.data.objects.new("RuntimeSmokeRig", arm_data)
    scene.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    root = arm_data.edit_bones.new("Root")
    root.head = (0.0, 0.0, 0.0)
    root.tail = (0.0, 0.0, 1.0)

    upper = arm_data.edit_bones.new("Upper")
    upper.head = (0.0, 0.0, 1.0)
    upper.tail = (0.0, 0.0, 2.0)
    upper.parent = root
    upper.use_connect = True

    bpy.ops.object.mode_set(mode="OBJECT")
    arm_obj.show_in_front = True

    # A deliberately simple three-ring mesh tests skinning and animation export.
    # It is a runtime fixture only, not a production character or visual deliverable.
    ring = [
        (-0.34, -0.24), (0.34, -0.24), (0.34, 0.24), (-0.34, 0.24),
        (-0.24, -0.18), (0.24, -0.18), (0.24, 0.18), (-0.24, 0.18),
        (-0.30, -0.21), (0.30, -0.21), (0.30, 0.21), (-0.30, 0.21),
    ]
    heights = (0.0, 1.0, 2.0)
    verts = [(x, y, z) for z, section in zip(heights, (ring[:4], ring[4:8], ring[8:12])) for x, y in section]
    faces = [(0, 3, 2, 1), (8, 9, 10, 11)]
    for level in range(2):
        for index in range(4):
            nxt = (index + 1) % 4
            lower = level * 4
            upper_offset = (level + 1) * 4
            faces.append((lower + index, lower + nxt, upper_offset + nxt, upper_offset + index))

    mesh_data = bpy.data.meshes.new("RuntimeSmokeMesh")
    mesh_data.from_pydata(verts, [], faces)
    mesh_data.update()
    mesh_obj = bpy.data.objects.new("RuntimeSmokeMesh", mesh_data)
    scene.collection.objects.link(mesh_obj)

    material = bpy.data.materials.new("RuntimeSmokeMaterial")
    material.diffuse_color = (0.18, 0.42, 0.82, 1.0)
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    if principled:
        principled.inputs["Base Color"].default_value = material.diffuse_color
        principled.inputs["Roughness"].default_value = 0.65
    mesh_obj.data.materials.append(material)

    root_group = mesh_obj.vertex_groups.new(name="Root")
    upper_group = mesh_obj.vertex_groups.new(name="Upper")
    for index in range(4):
        root_group.add([index], 1.0, "REPLACE")
    for index in range(4, 8):
        root_group.add([index], 0.5, "REPLACE")
        upper_group.add([index], 0.5, "REPLACE")
    for index in range(8, 12):
        upper_group.add([index], 1.0, "REPLACE")

    modifier = mesh_obj.modifiers.new("RuntimeSmokeSkin", "ARMATURE")
    modifier.object = arm_obj
    mesh_obj.parent = arm_obj

    arm_obj.animation_data_create()
    action = bpy.data.actions.new("RuntimeSmokeAction")
    arm_obj.animation_data.action = action
    pose_bone = arm_obj.pose.bones["Upper"]
    pose_bone.rotation_mode = "XYZ"

    scene.frame_start = 1
    scene.frame_end = 12
    scene.frame_set(1)
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)
    scene.frame_set(12)
    pose_bone.rotation_euler = (0.0, 0.0, 0.32)
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=12)
    scene.frame_set(1)

    return mesh_obj, arm_obj


def parse_glb(path):
    raw = path.read_bytes()
    if len(raw) < 20:
        raise RuntimeError("GLB is too small to contain a header and JSON chunk")
    magic, version, declared_length = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or declared_length != len(raw):
        raise RuntimeError("GLB header or declared length is invalid")

    chunk_length, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A or 20 + chunk_length > len(raw):
        raise RuntimeError("GLB JSON chunk is missing or malformed")
    document = json.loads(raw[20:20 + chunk_length].decode("utf-8").rstrip("\x00 \t\r\n"))
    materials = document.get("materials", [])
    animations = document.get("animations", [])
    rotation_channels = sum(
        1
        for animation in animations
        for channel in animation.get("channels", [])
        if channel.get("target", {}).get("path") == "rotation"
    )
    summary = {
        "meshes": len(document.get("meshes", [])),
        "skins": len(document.get("skins", [])),
        "animations": len(animations),
        "materials": len(materials),
        "animation_names": [item.get("name", "") for item in animations],
        "rotation_channels": rotation_channels,
        "material_base_colors": [
            item.get("pbrMetallicRoughness", {}).get("baseColorFactor") for item in materials
        ],
    }
    blue_material_preserved = any(
        color and len(color) >= 3 and color[2] > color[0] and color[2] > color[1]
        for color in summary["material_base_colors"]
    )
    if not summary["meshes"] or not summary["skins"] or not summary["animations"] or not rotation_channels:
        raise RuntimeError(f"GLB is missing required mesh/skin/animation data: {summary}")
    if not blue_material_preserved:
        raise RuntimeError(f"GLB did not preserve the authored material color: {summary}")
    return summary


def main():
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    scene = bpy.context.scene
    mesh_obj, arm_obj = build_rigged_fixture()

    add_camera(scene, output_dir / "runtime-smoke-source.png")
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_dir / "runtime-smoke-source.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    glb_path = output_dir / "runtime-smoke.glb"
    operator = bpy.ops.export_scene.gltf
    available = {prop.identifier for prop in operator.get_rna_type().properties}
    required = {"filepath", "export_format", "use_selection", "export_animations", "export_skins"}
    missing = sorted(required - available)
    if missing:
        raise RuntimeError(f"Blender glTF exporter is missing required properties: {missing}")
    export_args = {
        "filepath": str(glb_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_animations": True,
        "export_skins": True,
        "export_nla_strips": False,
        "export_apply": True,
        "export_force_sampling": True,
        "export_frame_range": True,
    }
    operator(**{key: value for key, value in export_args.items() if key in available})

    glb_summary = parse_glb(glb_path)

    clear_scene()
    for old_action in list(bpy.data.actions):
        bpy.data.actions.remove(old_action)
    if not hasattr(bpy.ops.import_scene, "gltf"):
        raise RuntimeError("Blender glTF importer is unavailable")
    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    imported_meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
    imported_rigs = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
    imported_actions = [action.name for action in bpy.data.actions]
    geometry_meshes = [obj for obj in imported_meshes if obj.name == "RuntimeSmokeMesh"]
    helper_meshes = [obj for obj in imported_meshes if obj.name != "RuntimeSmokeMesh"]
    control_shape_bones = {}
    for rig in imported_rigs:
        for pose_bone in rig.pose.bones:
            if pose_bone.custom_shape:
                control_shape_bones.setdefault(pose_bone.custom_shape.name, []).append(pose_bone.name)
    if len(geometry_meshes) != 1 or len(imported_rigs) != 1 or not imported_actions:
        raise RuntimeError(
            "GLB round-trip did not restore the expected geometry mesh, one armature and animation: "
            f"geometry={[obj.name for obj in geometry_meshes]}, "
            f"all_meshes={[obj.name for obj in imported_meshes]}, "
            f"rigs={[obj.name for obj in imported_rigs]}, actions={imported_actions}"
        )
    # Some Blender import paths create viewport-only armature control-shape helpers.
    # They are not glTF mesh payloads; hide them from the render and report them separately.
    for helper in helper_meshes:
        helper.hide_render = True
    imported_materials = [mat for obj in geometry_meshes for mat in obj.data.materials if mat]
    if not imported_materials:
        raise RuntimeError("GLB round-trip did not restore the authored material")
    imported_color = tuple(imported_materials[0].diffuse_color)
    if not (imported_color[2] > imported_color[0] and imported_color[2] > imported_color[1]):
        raise RuntimeError(f"GLB round-trip did not preserve the authored blue material: {imported_color}")

    roundtrip_scene = bpy.context.scene
    add_camera(roundtrip_scene, output_dir / "runtime-smoke-roundtrip.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_dir / "runtime-smoke-roundtrip.blend"))

    output_files = [
        "runtime-smoke-source.png",
        "runtime-smoke-roundtrip.png",
        "runtime-smoke-source.blend",
        "runtime-smoke-roundtrip.blend",
        "runtime-smoke.glb",
    ]
    sizes = {name: (output_dir / name).stat().st_size for name in output_files}
    if any(size <= 0 for size in sizes.values()):
        raise RuntimeError(f"One or more output files are empty: {sizes}")

    report = {
        "status": "PASS",
        "purpose": "Blender runtime, armature/skin, animation, GLB export/import and headless render smoke test only",
        "not_a_production_character": True,
        "blender_version": bpy.app.version_string,
        "blender_build_hash": bpy.app.build_hash.decode("utf-8", errors="replace") if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),
        "glb": glb_summary,
        "roundtrip": {
            "geometry_mesh_objects": [obj.name for obj in geometry_meshes],
            "importer_helper_mesh_objects": [obj.name for obj in helper_meshes],
            "control_shape_bones": control_shape_bones,
            "armature_objects": [obj.name for obj in imported_rigs],
            "actions": imported_actions,
            "material_diffuse_color": imported_color,
        },
        "file_sizes_bytes": sizes,
    }
    (output_dir / "runtime-smoke.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
