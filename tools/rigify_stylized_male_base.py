#!/usr/bin/env python3
"""Build and validate a Rigify-rigged CC0 stylized male base from Blender Studio's asset bundle."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import addon_utils
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(argv)


def remove_drivers(obj):
    if not obj.animation_data:
        return 0
    count = len(obj.animation_data.drivers)
    for curve in list(obj.animation_data.drivers):
        obj.animation_data.drivers.remove(curve)
    return count


def clear_unused_objects(keep):
    keep_ids = {obj.as_pointer() for obj in keep}
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in keep_ids:
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in keep:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
    character_collection = bpy.data.collections.new("StylizedMaleBase")
    bpy.context.scene.collection.children.link(character_collection)
    for obj in keep:
        character_collection.objects.link(obj)
    for collection in list(bpy.data.collections):
        if collection != character_collection and collection.users == 0:
            bpy.data.collections.remove(collection)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    return character_collection


def enable_rigify():
    modules = [module.__name__ for module in addon_utils.modules() if module.__name__.split(".")[-1] == "rigify"]
    if not modules:
        raise RuntimeError("Rigify module is not present in this Blender distribution")
    module_name = modules[0]
    try:
        # The preferences entry must exist before Rigify registers its preferences class.
        bpy.ops.preferences.addon_enable(module=module_name)
    except Exception as enable_error:
        try:
            addon_utils.enable(module_name, default_set=True, persistent=True)
        except Exception as fallback_error:
            raise RuntimeError(
                f"Unable to enable Rigify ({module_name}): {enable_error}; fallback: {fallback_error}"
            ) from fallback_error
    if bpy.context.preferences.addons.get(module_name) is None:
        raise RuntimeError(f"Rigify preferences were not registered for module {module_name}")
    if not hasattr(bpy.ops.object, "armature_human_metarig_add"):
        raise RuntimeError(f"Rigify enabled as {module_name}, but Human metarig operator is unavailable")
    if not hasattr(bpy.ops.pose, "rigify_generate"):
        raise RuntimeError(f"Rigify enabled as {module_name}, but rig generation operator is unavailable")
    return module_name


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return minimum, maximum


def evaluated_world_vertices(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        matrix = evaluated.matrix_world.copy()
        return [matrix @ vertex.co for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def deformation_delta(before, after):
    if len(before) != len(after):
        raise RuntimeError("Evaluated mesh vertex count changed during pose test")
    distances = [(left - right).length for left, right in zip(before, after)]
    return {
        "max_displacement_m": max(distances, default=0.0),
        "mean_displacement_m": sum(distances) / max(1, len(distances)),
        "moved_vertex_count": sum(1 for distance in distances if distance > 0.0001),
    }


def probe_arm_controls(scene, body, rig, controls):
    candidate_names = [
        name for name in controls
        if any(token in name.lower() for token in (
            "upper_arm_fk", "forearm_fk", "hand_ik", "upper_arm_ik", "hand_fk"
        ))
    ]
    if not candidate_names:
        raise RuntimeError("Rigify generated no arm FK/IK controls for deformation testing")

    scene.frame_set(1)
    bpy.context.view_layer.update()
    baseline = evaluated_world_vertices(body)
    trials = []

    for name in candidate_names:
        pose_bone = rig.pose.bones[name]
        original_mode = pose_bone.rotation_mode
        original_euler = pose_bone.rotation_euler.copy()
        original_quaternion = pose_bone.rotation_quaternion.copy()
        original_axis_angle = tuple(pose_bone.rotation_axis_angle)
        original_location = pose_bone.location.copy()

        pose_bone.rotation_mode = "XYZ"
        for axis in range(3):
            pose_bone.rotation_euler = original_euler.copy()
            pose_bone.location = original_location.copy()
            rotation = list(pose_bone.rotation_euler)
            rotation[axis] += 0.6
            pose_bone.rotation_euler = rotation
            bpy.context.view_layer.update()
            trial = deformation_delta(baseline, evaluated_world_vertices(body))
            trials.append({
                "control": name,
                "side": name[-1] if name.endswith((".L", ".R")) else "unknown",
                "property": "rotation_euler",
                "axis": axis,
                "value": 0.6,
                **trial,
            })

        if "ik" in name.lower():
            for axis in range(3):
                pose_bone.rotation_euler = original_euler.copy()
                pose_bone.location = original_location.copy()
                location = list(pose_bone.location)
                location[axis] += 0.18
                pose_bone.location = location
                bpy.context.view_layer.update()
                trial = deformation_delta(baseline, evaluated_world_vertices(body))
                trials.append({
                    "control": name,
                    "side": name[-1] if name.endswith((".L", ".R")) else "unknown",
                    "property": "location",
                    "axis": axis,
                    "value": 0.18,
                    **trial,
                })

        pose_bone.rotation_mode = original_mode
        if original_mode == "QUATERNION":
            pose_bone.rotation_quaternion = original_quaternion
        elif original_mode == "AXIS_ANGLE":
            pose_bone.rotation_axis_angle = original_axis_angle
        else:
            pose_bone.rotation_euler = original_euler
        pose_bone.location = original_location
        bpy.context.view_layer.update()

    best_by_side = {}
    for side in ("L", "R"):
        side_trials = [trial for trial in trials if trial["side"] == side]
        if not side_trials:
            raise RuntimeError(f"Rigify generated no testable arm controls for side {side}")
        best_side = max(side_trials, key=lambda trial: trial["max_displacement_m"])
        if best_side["max_displacement_m"] < 0.005 or best_side["moved_vertex_count"] < 50:
            raise RuntimeError(
                f"Rigify arm controls on side {side} did not deform the skinned mesh: "
                + json.dumps({"best_trial": best_side, "trials": side_trials}, sort_keys=True)
            )
        best_by_side[side] = best_side

    best = max(best_by_side.values(), key=lambda trial: trial["max_displacement_m"])
    return best, trials, best_by_side


def inspect_bilateral_arm_weights(body):
    coverage = {}
    for side in ("L", "R"):
        prefixes = (
            f"DEF-shoulder.{side}",
            f"DEF-upper_arm.{side}",
            f"DEF-forearm.{side}",
            f"DEF-hand.{side}",
        )
        group_indices = {
            group.index for group in body.vertex_groups
            if group.name.startswith(prefixes)
        }
        if not group_indices:
            raise RuntimeError(f"No deform vertex groups were generated for arm side {side}")
        weighted_vertices = sum(
            1 for vertex in body.data.vertices
            if any(
                item.group in group_indices and item.weight > 0.0001
                for item in vertex.groups
            )
        )
        coverage[side] = {
            "group_names": [
                group.name for group in body.vertex_groups
                if group.index in group_indices
            ],
            "weighted_vertex_count": weighted_vertices,
        }
        if weighted_vertices < 50:
            raise RuntimeError(
                f"Automatic weights did not cover arm side {side}: {coverage[side]}"
            )
    return coverage


def set_pose_test_keyframes(scene, rig, pose_test):
    control = rig.pose.bones[pose_test["control"]]
    original_mode = control.rotation_mode
    original_euler = control.rotation_euler.copy()
    original_location = control.location.copy()
    scene.frame_start = 1
    scene.frame_end = 12

    scene.frame_set(1)
    if pose_test["property"] == "rotation_euler":
        control.rotation_mode = "XYZ"
        control.rotation_euler = original_euler
        control.keyframe_insert(data_path="rotation_euler", frame=1)
        scene.frame_set(12)
        rotation = list(original_euler)
        rotation[pose_test["axis"]] += pose_test["value"]
        control.rotation_euler = rotation
        control.keyframe_insert(data_path="rotation_euler", frame=12)
    else:
        control.location = original_location
        control.keyframe_insert(data_path="location", frame=1)
        scene.frame_set(12)
        location = list(original_location)
        location[pose_test["axis"]] += pose_test["value"]
        control.location = location
        control.keyframe_insert(data_path="location", frame=12)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    return control, original_mode


def add_clay_material(obj, name, color):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    obj.data.materials.clear()
    obj.data.materials.append(material)


def render_pose(scene, body, eyes, rig, output_path, frame, camera_center, camera_extent):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for obj in [body, *eyes]:
        obj.hide_render = False

    center = Vector(camera_center)
    extent = camera_extent

    camera_data = bpy.data.cameras.new("RigifyPreviewCamera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent * 1.2
    camera = bpy.data.objects.new("RigifyPreviewCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + Vector((4.0, -6.0, 2.5)).normalized() * extent * 2.8
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    if hasattr(scene.display.shading, "show_shadows"):
        scene.display.shading.show_shadows = True
    if hasattr(scene.display.shading, "show_cavity"):
        scene.display.shading.show_cavity = True
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)
    if not Path(output_path).is_file() or Path(output_path).stat().st_size == 0:
        raise RuntimeError(f"Rig preview render missing: {output_path}")
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)


def parse_glb(path):
    raw = path.read_bytes()
    magic, version, declared_length = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or declared_length != len(raw):
        raise RuntimeError("Rigify GLB header is invalid")
    chunk_length, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A or 20 + chunk_length > len(raw):
        raise RuntimeError("Rigify GLB JSON chunk is invalid")
    doc = json.loads(raw[20:20 + chunk_length].decode("utf-8").rstrip("\x00 \t\r\n"))
    rotation_channels = sum(
        1
        for animation in doc.get("animations", [])
        for channel in animation.get("channels", [])
        if channel.get("target", {}).get("path") == "rotation"
    )
    summary = {
        "meshes": len(doc.get("meshes", [])),
        "skins": len(doc.get("skins", [])),
        "animations": len(doc.get("animations", [])),
        "rotation_channels": rotation_channels,
        "animation_names": [item.get("name", "") for item in doc.get("animations", [])],
        "skin_joint_counts": [len(skin.get("joints", [])) for skin in doc.get("skins", [])],
    }
    if not summary["meshes"] or not summary["skins"] or not summary["animations"] or not rotation_channels:
        raise RuntimeError(f"Rigify GLB is missing mesh/skin/animation data: {summary}")
    return summary


def main():
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    body = bpy.data.objects.get("GEO-body_male_stylized")
    left_eye = bpy.data.objects.get("GEO-body_male_stylized.eye.L")
    right_eye = bpy.data.objects.get("GEO-body_male_stylized.eye.R")
    if not body or not left_eye or not right_eye:
        raise RuntimeError("Required CC0 stylized male body/eye objects are missing")

    keep = [body, left_eye, right_eye]
    stale_driver_count = sum(remove_drivers(obj) for obj in keep)
    clear_unused_objects(keep)

    add_clay_material(body, "BaseSkinClay", (0.66, 0.48, 0.39))
    for eye in (left_eye, right_eye):
        add_clay_material(eye, "EyeClay", (0.82, 0.84, 0.88))

    rigify_module = enable_rigify()

    body_min, body_max = world_bounds(body)
    body_height = body_max.z - body_min.z
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.object
    metarig.name = "metarig"

    bone_z = [
        coordinate
        for bone in metarig.data.bones
        for coordinate in (bone.head_local.z, bone.tail_local.z)
    ]
    metarig_height = max(bone_z) - min(bone_z)
    if metarig_height <= 0:
        raise RuntimeError("Rigify human metarig has invalid dimensions")
    scale_factor = body_height / metarig_height
    body_center = (body_min + body_max) * 0.5
    metarig.scale = (scale_factor, scale_factor, scale_factor)
    metarig.location.x = body_center.x
    metarig.location.y = body_center.y
    metarig.location.z = body_min.z - min(bone_z) * scale_factor
    bpy.context.view_layer.objects.active = metarig
    metarig.select_set(True)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.pose.rigify_generate()

    rigs = [
        obj for obj in bpy.data.objects
        if obj.type == "ARMATURE" and obj != metarig and len(obj.data.bones) > len(metarig.data.bones)
    ]
    if not rigs:
        raise RuntimeError("Rigify did not create a generated control rig")
    rig = max(rigs, key=lambda obj: len(obj.data.bones))
    rig.name = "rig"
    rig.show_in_front = True

    # Rigify may create its generated object at the scene origin even when the metarig
    # was translated to the source mesh. Align the generated rig's world-space X/Y
    # origin to the body bounds before automatic weights; otherwise one arm can sit
    # outside the source mesh and receive no influence groups.
    rig_world = rig.matrix_world.copy()
    rig_world.translation.x = body_center.x
    rig_world.translation.y = body_center.y
    rig.matrix_world = rig_world
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    bpy.context.view_layer.update()

    armature_modifiers = [modifier for modifier in body.modifiers if modifier.type == "ARMATURE"]
    if not armature_modifiers:
        raise RuntimeError("Automatic weights did not create an armature modifier")
    if not any(
        modifier.object == rig
        and modifier.use_vertex_groups
        and modifier.show_viewport
        and modifier.show_render
        for modifier in armature_modifiers
    ):
        raise RuntimeError("The body armature modifier is not correctly targeting the generated rig")
    weighted_vertices = sum(1 for vertex in body.data.vertices if len(vertex.groups) > 0)
    weight_coverage = weighted_vertices / max(1, len(body.data.vertices))
    if weight_coverage < 0.98:
        raise RuntimeError(f"Automatic weights left too many vertices unweighted: {weight_coverage:.3%}")
    bilateral_arm_weights = inspect_bilateral_arm_weights(body)

    deform_bones = [bone for bone in rig.data.bones if bone.use_deform]
    spine_deform_bones = [
        bone for bone in deform_bones
        if bone.name.startswith("DEF-spine")
    ]
    if spine_deform_bones:
        head_bone = max(
            spine_deform_bones,
            key=lambda bone: max(bone.head_local.z, bone.tail_local.z),
        ).name
    else:
        exact_head_candidates = [
            bone for bone in deform_bones
            if bone.name.lower() in {"def-head", "def-head.001", "head"}
        ]
        if not exact_head_candidates:
            raise RuntimeError(
                "Generated rig has no central head deform bone. Deform bones: "
                + ", ".join(bone.name for bone in deform_bones)
            )
        head_bone = exact_head_candidates[0].name
    for eye in (left_eye, right_eye):
        world = eye.matrix_world.copy()
        eye.parent = rig
        eye.parent_type = "BONE"
        eye.parent_bone = head_bone
        eye.matrix_world = world

    controls = [
        pose_bone.name for pose_bone in rig.pose.bones
        if not pose_bone.name.startswith(("DEF-", "ORG-", "MCH-"))
    ]
    scene = bpy.context.scene
    pose_test, pose_test_trials, pose_tests_by_side = probe_arm_controls(scene, body, rig, controls)
    control, original_control_mode = set_pose_test_keyframes(scene, rig, pose_test)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    neutral_vertices = evaluated_world_vertices(body)
    scene.frame_set(12)
    bpy.context.view_layer.update()
    posed_vertices = evaluated_world_vertices(body)
    pose_deformation = deformation_delta(neutral_vertices, posed_vertices)
    if pose_deformation["max_displacement_m"] < 0.005 or pose_deformation["moved_vertex_count"] < 50:
        raise RuntimeError(f"Keyframed Rigify action did not deform the mesh: {pose_deformation}")
    scene.frame_set(1)
    bpy.context.view_layer.update()

    rig.hide_render = True
    metarig.hide_render = True
    character_objects = {body.as_pointer(), left_eye.as_pointer(), right_eye.as_pointer()}
    for obj in bpy.data.objects:
        if obj.as_pointer() not in character_objects:
            obj.hide_render = True

    bpy.ops.wm.save_as_mainfile(filepath=str(output_dir / "stylized-male-rigify-base.blend"))

    neutral_png = output_dir / "stylized-male-rigify-neutral.png"
    posed_png = output_dir / "stylized-male-rigify-posed.png"
    scene.frame_set(1)
    bpy.context.view_layer.update()
    camera_minimum, camera_maximum = world_bounds(body)
    camera_center = (camera_minimum + camera_maximum) * 0.5
    camera_extent = max(camera_maximum - camera_minimum)
    render_pose(scene, body, [left_eye, right_eye], rig, neutral_png, 1, camera_center, camera_extent)
    render_pose(scene, body, [left_eye, right_eye], rig, posed_png, 12, camera_center, camera_extent)
    render_difference = {
        "neutral_sha256": hashlib.sha256(neutral_png.read_bytes()).hexdigest(),
        "posed_sha256": hashlib.sha256(posed_png.read_bytes()).hexdigest(),
    }
    render_difference["images_differ"] = render_difference["neutral_sha256"] != render_difference["posed_sha256"]
    if not render_difference["images_differ"]:
        raise RuntimeError("Neutral and posed renders are identical despite the deformation test")

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    left_eye.select_set(True)
    right_eye.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig

    glb_path = output_dir / "stylized-male-rigify-base.glb"
    operator = bpy.ops.export_scene.gltf
    available = {prop.identifier for prop in operator.get_rna_type().properties}
    required = {"filepath", "export_format", "use_selection", "export_animations", "export_skins"}
    missing = sorted(required - available)
    if missing:
        raise RuntimeError(f"glTF exporter missing required options: {missing}")
    export_args = {
        "filepath": str(glb_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_animations": True,
        "export_skins": True,
        "export_def_bones": True,
        "export_force_sampling": True,
        "export_frame_range": True,
        "export_nla_strips": False,
    }
    operator(**{key: value for key, value in export_args.items() if key in available})
    glb_summary = parse_glb(glb_path)

    report = {
        "status": "PASS",
        "purpose": "Rigify rigging/weighting/animation/export proof using CC0 base mesh; not a Gojo/Sukuna character",
        "blender_version": bpy.app.version_string,
        "rigify_module": rigify_module,
        "source_asset": {
            "name": "Human Base Meshes v1.4.1",
            "license": "CC0-1.0",
            "url": "https://mirror.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip",
        },
        "source_stale_drivers_removed": stale_driver_count,
        "body_mesh": {
            "name": body.name,
            "vertices": len(body.data.vertices),
            "vertex_groups": len(body.vertex_groups),
            "weighted_vertices": weighted_vertices,
            "weight_coverage": round(weight_coverage, 6),
            "bilateral_arm_weights": bilateral_arm_weights,
            "parent": body.parent.name if body.parent else None,
            "armature_modifiers": [
                {
                    "name": modifier.name,
                    "target": modifier.object.name if modifier.object else None,
                    "use_vertex_groups": bool(modifier.use_vertex_groups),
                    "show_viewport": bool(modifier.show_viewport),
                    "show_render": bool(modifier.show_render),
                }
                for modifier in armature_modifiers
            ],
            "armature_weight_groups": {
                group.name: {
                    "weighted_vertex_count": sum(
                        1 for vertex in body.data.vertices
                        if any(item.group == group.index and item.weight > 0.0001 for item in vertex.groups)
                    ),
                }
                for group in body.vertex_groups
                if any(token in group.name.lower() for token in ("upper_arm", "forearm", "hand"))
            },
        },
        "metarig": {
            "name": metarig.name,
            "bone_count": len(metarig.data.bones),
            "scaled_to_body_height": round(scale_factor, 6),
        },
        "rig": {
            "name": rig.name,
            "bone_count": len(rig.data.bones),
            "deform_bone_count": len(deform_bones),
            "deform_bones": [
                {
                    "name": bone.name,
                    "parent": bone.parent.name if bone.parent else None,
                    "head": [round(float(value), 5) for value in bone.head_local],
                    "tail": [round(float(value), 5) for value in bone.tail_local],
                }
                for bone in deform_bones
            ],
            "control_bone_count": len(controls),
            "control_bone_sample": controls[:40],
            "head_deform_bone": head_bone,
            "eye_parent_bones": [eye.parent_bone for eye in (left_eye, right_eye)],
            "test_control_bone": pose_test["control"],
            "head_bone_candidates": [bone.name for bone in spine_deform_bones],
            "world_translation": [round(float(value), 6) for value in rig.matrix_world.translation],
            "body_world_center": [round(float(value), 6) for value in body_center],
            "pose_test": pose_test,
            "pose_tests_by_side": pose_tests_by_side,
            "pose_test_trials": pose_test_trials,
            "pose_deformation": pose_deformation,
        },
        "glb": glb_summary,
        "render_difference": render_difference,
        "files": {
            path.name: path.stat().st_size
            for path in [output_dir / "stylized-male-rigify-base.blend", glb_path, neutral_png, posed_png]
        },
    }
    (output_dir / "rigify-stylized-male-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output_dir / "stylized-male-base-notice.txt").write_text(
        "Base geometry: Blender Studio Human Base Meshes v1.4.1, CC0-1.0.\n"
        "Rig: generated with Blender Rigify.\n"
        "This is a generic rigged base, not a Gojo/Sukuna model.\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
