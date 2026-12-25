import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ==============================================================================
# 1. CONFIGURATION & COLOR PALETTE (FROM SPEC: phaocuu.md)
# ==============================================================================

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUTPUT_DIR, "cabaymau.blend")
GLB_PATH = os.path.join(OUTPUT_DIR, "cabaymau.glb")
PREVIEW_PATH = os.path.join(OUTPUT_DIR, "cabaymau_preview.png")

COLORS_SRGB = {
    "Mat_Head_Yellow":      (245, 180, 26,  0.58),  # #F5B41A
    "Mat_Body_DarkTeal":    (16,  77,  91,  0.58),  # #104D5B
    "Mat_Body_CyanBlue":    (29,  194, 235, 0.58),  # #1DC2EB
    "Mat_Tail_Orange":      (249, 94,  5,   0.58),  # #F95E05
    "Mat_Fin_White":        (255, 255, 255, 0.58),  # #FFFFFF
    "Mat_Eye_Pupil_Black":  (24,  25,  27,  0.30),  # #18191B
}


def srgb_to_linear(c: float) -> float:
    """Convert a single sRGB channel [0..1] to linear RGB [0..1]."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def create_material(name: str, rgb_255: tuple, roughness: float) -> bpy.types.Material:
    """Create a Principled BSDF soft-matte toy plastic material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    r, g, b = (srgb_to_linear(v / 255.0) for v in rgb_255)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    return mat


def clear_scene():
    """Remove all existing objects, meshes, materials, cameras, and lights."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj: bpy.types.Object):
    """Enable smooth shading on all faces of a mesh object."""
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True


def apply_all_transforms(obj: bpy.types.Object):
    """Bake location/rotation/scale into mesh data if needed, keeping scale (1,1,1)."""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.select_set(False)


# ==============================================================================
# 2. GEOMETRY HELPERS
# ==============================================================================
# Coordinate convention in Blender:
#   X = Left / Right (symmetric across X = 0)
#   Y = Back (+Y) / Forward (-Y)  -> exports to glTF Z = -Y (Nose = +Z, Tail = -Z)
#   Z = Up (+Z) / Down (-Z)       -> exports to glTF Y = +Z (Up = +Y, Down = -Y)
#
# Target Bounding Box (Y-up): Z_len : Y_height : X_width ≈ 3.0 : 1.35 : 0.85
# Body spans Y in [-1.05, +1.00] (length = 2.05)
# Tail spans Y in [+0.88, +1.95] -> total length = 3.00 (-1.05 to +1.95)
# ==============================================================================

def body_profile(t: float):
    """
    Return (rx, rz_top, rz_bot) for normalized body coordinate t in [0, 1].
    t = 0.0 is nose (y = -1.05), t = 1.0 is caudal peduncle (y = +1.00).
    Body length = 2.05.
      - Yellow Head:     t in [0.00, 0.30]
      - Dark Teal Front: t in [0.30, 0.68]
      - Cyan Blue Rear:  t in [0.68, 1.00]
    """
    # Width (rx): plump rounded snout peaking around t=0.33, tapering to peduncle
    if t <= 0.0 or t >= 1.0:
        return (0.0, 0.0, 0.0)

    # Smooth rounded nose cap via sin^0.50 blended with taper
    front_round = math.sin(min(t / 0.35, 1.0) * (math.pi / 2.0)) ** 0.50
    rear_taper = 1.0 - 0.68 * (max(0.0, (t - 0.30) / 0.70) ** 1.35)
    rx = 0.365 * front_round * rear_taper

    # Dorsal height (rz_top) and Ventral depth (rz_bot)
    z_round_top = math.sin(min(t / 0.38, 1.0) * (math.pi / 2.0)) ** 0.50
    z_taper_top = 1.0 - 0.62 * (max(0.0, (t - 0.34) / 0.66) ** 1.30)
    rz_top = 0.425 * z_round_top * z_taper_top

    z_round_bot = math.sin(min(t / 0.35, 1.0) * (math.pi / 2.0)) ** 0.50
    z_taper_bot = 1.0 - 0.64 * (max(0.0, (t - 0.32) / 0.68) ** 1.25)
    rz_bot = 0.395 * z_round_bot * z_taper_bot

    # Slight upward lift of body centerline near tail
    return (rx, rz_top, rz_bot)


def create_body(materials: dict) -> bpy.types.Object:
    """Create the smooth stylized guppy main body with crisp 3-color material bands."""
    mesh = bpy.data.meshes.new("cabaymau_body_mesh")
    obj = bpy.data.objects.new("cabaymau_body", mesh)
    bpy.context.collection.objects.link(obj)

    for mat_key in ("Mat_Head_Yellow", "Mat_Body_DarkTeal", "Mat_Body_CyanBlue"):
        obj.data.materials.append(materials[mat_key])

    bm = bmesh.new()

    # Exact t values including exact boundary loops at 0.30 and 0.68
    t_vals = [
        0.00, 0.015, 0.04, 0.08, 0.13, 0.19, 0.25, 0.30,
        0.36, 0.43, 0.50, 0.57, 0.63, 0.68,
        0.74, 0.80, 0.86, 0.92, 0.965, 0.99, 1.00
    ]
    n_seg = 28  # Even number for exact X=0 symmetry
    y_start = -1.05
    y_len = 2.05

    rings = []
    nose_vert = None
    tail_vert = None

    for idx, t in enumerate(t_vals):
        y = y_start + t * y_len
        # Slight upward curve at tail peduncle
        z_center = 0.02 * math.sin(t * math.pi) + 0.025 * (t ** 2)
        if idx == 0:
            nose_vert = bm.verts.new((0.0, y, z_center))
            rings.append([nose_vert])
            continue
        if idx == len(t_vals) - 1:
            tail_vert = bm.verts.new((0.0, y, z_center))
            rings.append([tail_vert])
            continue

        rx, rz_top, rz_bot = body_profile(t)
        ring = []
        for s in range(n_seg):
            angle = (2.0 * math.pi * s) / n_seg
            # angle=0 at +Z (top), pi/2 at +X (left), pi at -Z (bottom), 3pi/2 at -X (right)
            sin_a = math.sin(angle)
            cos_a = math.cos(angle)
            x = rx * sin_a
            rz = rz_top if cos_a >= 0.0 else rz_bot
            z = z_center + rz * cos_a
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    # Create faces and assign material index by band
    for i in range(len(t_vals) - 1):
        t_mid = 0.5 * (t_vals[i] + t_vals[i + 1])
        if t_mid < 0.30:
            mat_idx = 0  # Yellow
        elif t_mid < 0.68:
            mat_idx = 1  # Dark Teal
        else:
            mat_idx = 2  # Cyan Blue

        r0 = rings[i]
        r1 = rings[i + 1]
        if len(r0) == 1:
            v0 = r0[0]
            for s in range(n_seg):
                v1 = r1[s]
                v2 = r1[(s + 1) % n_seg]
                f = bm.faces.new((v0, v2, v1))
                f.material_index = mat_idx
        elif len(r1) == 1:
            v_end = r1[0]
            for s in range(n_seg):
                v1 = r0[s]
                v2 = r0[(s + 1) % n_seg]
                f = bm.faces.new((v1, v2, v_end))
                f.material_index = mat_idx
        else:
            for s in range(n_seg):
                s_next = (s + 1) % n_seg
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = mat_idx

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    set_smooth(obj)
    return obj


def create_eye(side: str, materials: dict) -> bpy.types.Object:
    """
    Create symmetric stylized eye (white outer ring + protruding black pupil).
    side: 'L' (+X) or 'R' (-X).
    """
    sign = 1.0 if side == "L" else -1.0
    name = f"cabaymau_eye_{side}"
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    obj.data.materials.append(materials["Mat_Fin_White"])
    obj.data.materials.append(materials["Mat_Eye_Pupil_Black"])

    bm = bmesh.new()

    # 1. White outer scleral dome/disc (flattened ellipsoid)
    mat_white = Matrix.Translation((0.0, 0.0, 0.0)) @ Matrix.Scale(0.065, 4, (1, 0, 0)) @ Matrix.Scale(0.145, 4, (0, 1, 0)) @ Matrix.Scale(0.145, 4, (0, 0, 1))
    res_w = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0, matrix=mat_white)
    for v in res_w["verts"]:
        for f in v.link_faces:
            f.material_index = 0

    # 2. Black pupil dome (protruding outward in local +X * sign to prevent Z-fighting)
    pupil_offset_x = sign * 0.030
    mat_black = Matrix.Translation((pupil_offset_x, 0.0, 0.0)) @ Matrix.Scale(0.055, 4, (1, 0, 0)) @ Matrix.Scale(0.095, 4, (0, 1, 0)) @ Matrix.Scale(0.095, 4, (0, 0, 1))
    res_b = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0, matrix=mat_black)
    for v in res_b["verts"]:
        for f in v.link_faces:
            f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Position on the yellow head, hugging head curvature
    obj.location = (sign * 0.285, -0.665, 0.025)
    # Slight yaw to follow the forward taper of the head
    obj.rotation_euler = Euler((0.0, 0.0, sign * math.radians(-19.0)), "XYZ")

    set_smooth(obj)
    return obj


def build_rounded_fin_from_profile(
    name: str,
    profile_yz: list,
    thickness_fn,
    material: bpy.types.Material,
    n_depth: int = 4
) -> bpy.types.Object:
    """
    Build a smooth, watertight, non-zero-thickness fin with rounded capsule edges
    from a 2D closed outline in the YZ plane (centered at X=0).
    Uses a multi-ring dome/capsule lofting approach for clean quad/tri topology.
    """
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)

    bm = bmesh.new()

    # Compute centroid of profile
    cy = sum(p[0] for p in profile_yz) / len(profile_yz)
    cz = sum(p[1] for p in profile_yz) / len(profile_yz)

    # Create concentric rings from center toward outer rim with rounded X-thickness
    # levels: s=0 (center) -> s=1 (outer rim, x=0)
    scales = [0.25, 0.62, 0.88, 1.0]
    x_factors = [1.0, 0.92, 0.60, 0.0]

    pos_rings = []
    neg_rings = []

    for lvl, (sc, xf) in enumerate(zip(scales, x_factors)):
        if lvl == len(scales) - 1:
            # Shared outer rim at X = 0
            rim = []
            for py, pz in profile_yz:
                rim.append(bm.verts.new((0.0, py, pz)))
            pos_rings.append(rim)
            neg_rings.append(rim)
        else:
            r_pos = []
            r_neg = []
            for py, pz in profile_yz:
                y = cy + sc * (py - cy)
                z = cz + sc * (pz - cz)
                half_t = 0.5 * thickness_fn(y, z) * xf
                r_pos.append(bm.verts.new((+half_t, y, z)))
                r_neg.append(bm.verts.new((-half_t, y, z)))
            pos_rings.append(r_pos)
            neg_rings.append(r_neg)

    n_pts = len(profile_yz)
    # Center caps on +X and -X
    c_pos = bm.verts.new((0.5 * thickness_fn(cy, cz) * 1.03, cy, cz))
    c_neg = bm.verts.new((-0.5 * thickness_fn(cy, cz) * 1.03, cy, cz))

    for i in range(n_pts):
        i_next = (i + 1) % n_pts
        bm.faces.new((c_pos, pos_rings[0][i], pos_rings[0][i_next]))
        bm.faces.new((c_neg, neg_rings[0][i_next], neg_rings[0][i]))

    # Connect concentric rings
    for lvl in range(len(scales) - 1):
        for i in range(n_pts):
            i_next = (i + 1) % n_pts
            bm.faces.new((
                pos_rings[lvl][i],
                pos_rings[lvl + 1][i],
                pos_rings[lvl + 1][i_next],
                pos_rings[lvl][i_next],
            ))
            bm.faces.new((
                neg_rings[lvl][i_next],
                neg_rings[lvl + 1][i_next],
                neg_rings[lvl + 1][i],
                neg_rings[lvl][i],
            ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    set_smooth(obj)
    return obj


def sample_bezier_loop(points_and_handles: list, steps_per_seg: int = 5) -> list:
    """Sample a smooth closed Catmull-Rom-like spline through control points [(y, z), ...]."""
    n = len(points_and_handles)
    out = []
    for i in range(n):
        p0 = points_and_handles[(i - 1) % n]
        p1 = points_and_handles[i]
        p2 = points_and_handles[(i + 1) % n]
        p3 = points_and_handles[(i + 2) % n]
        for s in range(steps_per_seg):
            t = s / float(steps_per_seg)
            t2 = t * t
            t3 = t2 * t
            y = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            z = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((y, z))
    return out


def create_dorsal_fin(materials: dict) -> bpy.types.Object:
    """Create the smooth arched dorsal fin along the top spine."""
    ctrl = [
        (-0.24, 0.30),  # Front root embedded inside body
        (-0.14, 0.44),  # Front rise
        (0.10,  0.62),  # Crest front
        (0.36,  0.67),  # Peak
        (0.55,  0.56),  # Rounded rear tip
        (0.50,  0.34),  # Rear lower curve
        (0.32,  0.22),  # Rear root embedded
        (0.04,  0.26),  # Mid root embedded
    ]
    prof = sample_bezier_loop(ctrl, steps_per_seg=3)
    return build_rounded_fin_from_profile(
        "cabaymau_fin_dorsal",
        prof,
        thickness_fn=lambda y, z: 0.068 - 0.020 * max(0.0, (z - 0.35) / 0.35),
        material=materials["Mat_Fin_White"],
    )


def create_tail_fin(materials: dict) -> bpy.types.Object:
    """Create the fan/heart-shaped rounded orange caudal fin."""
    ctrl = [
        (0.90,  0.08),   # Upper peduncle root (embeds into body)
        (1.18,  0.30),   # Upper fan slope
        (1.56,  0.53),   # Upper lobe crest
        (1.85,  0.56),   # Upper lobe outer-top (rounded)
        (1.94,  0.34),   # Upper lobe outer-mid
        (1.82,  0.02),   # Center rounded notch
        (1.91, -0.28),   # Lower lobe outer-mid
        (1.78, -0.49),   # Lower lobe outer-bottom (rounded)
        (1.48, -0.48),   # Lower lobe crest
        (1.14, -0.24),   # Lower fan slope
        (0.90, -0.04),   # Lower peduncle root
    ]
    prof = sample_bezier_loop(ctrl, steps_per_seg=3)
    return build_rounded_fin_from_profile(
        "cabaymau_tail",
        prof,
        thickness_fn=lambda y, z: 0.145 - 0.070 * min(1.0, max(0.0, (y - 0.90) / 1.05)),
        material=materials["Mat_Tail_Orange"],
    )


def create_anal_fin(materials: dict) -> bpy.types.Object:
    """Create the slender curved anal fin at the bottom DarkTeal/CyanBlue boundary."""
    ctrl = [
        (0.24, -0.24),  # Front root embedded
        (0.38, -0.38),  # Front curve down
        (0.62, -0.40),  # Rear sweep
        (0.74, -0.34),  # Rounded tip
        (0.58, -0.28),  # Inner arch
        (0.40, -0.22),  # Rear root embedded
    ]
    prof = sample_bezier_loop(ctrl, steps_per_seg=3)
    return build_rounded_fin_from_profile(
        "cabaymau_fin_anal",
        prof,
        thickness_fn=lambda y, z: 0.046,
        material=materials["Mat_Fin_White"],
    )


def create_pectoral_fin(side: str, materials: dict) -> bpy.types.Object:
    """Create symmetric teardrop pectoral fin on the front body."""
    sign = 1.0 if side == "L" else -1.0
    ctrl = [
        (-0.08,  0.03),
        (0.04,   0.065),
        (0.20,   0.045),
        (0.26,   0.00),
        (0.18,  -0.055),
        (0.02,  -0.055),
        (-0.08, -0.02),
    ]
    prof = sample_bezier_loop(ctrl, steps_per_seg=3)
    obj = build_rounded_fin_from_profile(
        f"cabaymau_fin_pectoral_{side}",
        prof,
        thickness_fn=lambda y, z: 0.050,
        material=materials["Mat_Fin_White"],
    )
    # Place on lower side of Dark Teal just behind Yellow boundary
    obj.location = (sign * 0.315, -0.36, -0.125)
    # Angle outward (negative Z rot for +X), backward, and slightly downward
    obj.rotation_euler = Euler((math.radians(-6.0), sign * math.radians(10.0), -sign * math.radians(24.0)), "XYZ")
    return obj


def create_pelvic_fin(side: str, materials: dict) -> bpy.types.Object:
    """Create symmetric elongated pelvic fin underneath the front body."""
    sign = 1.0 if side == "L" else -1.0
    ctrl = [
        (-0.04,  0.04),
        (0.08,  -0.08),
        (0.20,  -0.24),
        (0.27,  -0.31),
        (0.22,  -0.34),
        (0.08,  -0.24),
        (-0.04, -0.08),
    ]
    prof = sample_bezier_loop(ctrl, steps_per_seg=3)
    obj = build_rounded_fin_from_profile(
        f"cabaymau_fin_pelvic_{side}",
        prof,
        thickness_fn=lambda y, z: 0.044,
        material=materials["Mat_Fin_White"],
    )
    obj.location = (sign * 0.125, -0.14, -0.275)
    # Flare outward in X (inverted V in front view)
    obj.rotation_euler = Euler((0.0, sign * math.radians(-28.0), sign * math.radians(8.0)), "XYZ")
    return obj


# ==============================================================================
# 3. ASSEMBLY, LIGHTING, CAMERA & EXPORT
# ==============================================================================

def build_fish_model() -> tuple:
    """Build the complete cabaymau hierarchy and return (root, parts)."""
    materials = {
        name: create_material(name, (r, g, b), rough)
        for name, (r, g, b, rough) in COLORS_SRGB.items()
    }

    root = bpy.data.objects.new("cabaymau_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.35
    bpy.context.collection.objects.link(root)

    parts = [
        create_body(materials),
        create_eye("L", materials),
        create_eye("R", materials),
        create_dorsal_fin(materials),
        create_pectoral_fin("L", materials),
        create_pectoral_fin("R", materials),
        create_pelvic_fin("L", materials),
        create_pelvic_fin("R", materials),
        create_anal_fin(materials),
        create_tail_fin(materials),
    ]

    for part in parts:
        part.parent = root

    return root, parts


def setup_preview_studio():
    """Add clean soft studio lighting and camera for the preview PNG render."""
    # World background: soft light studio grey-white
    world = bpy.data.worlds.new("PreviewWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.92, 0.94, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Key light
    key_data = bpy.data.lights.new("KeyLight", type="AREA")
    key_data.energy = 160.0
    key_data.size = 3.0
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    key_obj.location = (-2.6, -2.8, 3.0)
    bpy.context.collection.objects.link(key_obj)

    # Fill light
    fill_data = bpy.data.lights.new("FillLight", type="AREA")
    fill_data.energy = 80.0
    fill_data.size = 4.0
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    fill_obj.location = (3.0, -1.5, 1.5)
    bpy.context.collection.objects.link(fill_obj)

    # Rim light
    rim_data = bpy.data.lights.new("RimLight", type="AREA")
    rim_data.energy = 95.0
    rim_data.size = 2.5
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    rim_obj.location = (1.5, 3.2, 2.2)
    bpy.context.collection.objects.link(rim_obj)

    # Aim lights at origin
    target = bpy.data.objects.new("LightTarget", None)
    target.location = (0.0, 0.35, 0.0)
    bpy.context.collection.objects.link(target)
    for l_obj in (key_obj, fill_obj, rim_obj):
        c = l_obj.constraints.new(type="TRACK_TO")
        c.target = target
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"

    # Camera (3/4 view matching reference)
    cam_data = bpy.data.cameras.new("PreviewCamera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("PreviewCamera", cam_data)
    cam_obj.location = (-3.05, -2.55, 0.85)
    bpy.context.collection.objects.link(cam_obj)
    c_cam = cam_obj.constraints.new(type="TRACK_TO")
    c_cam.target = target
    c_cam.track_axis = "TRACK_NEGATIVE_Z"
    c_cam.up_axis = "UP_Y"

    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = PREVIEW_PATH

    # Use EEVEE (Next) or Workbench/Cycles depending on Blender 5.3 availability
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except Exception:
            continue

    scene.view_settings.view_transform = "Standard"
    return [key_obj, fill_obj, rim_obj, target, cam_obj]


def compute_stats(parts: list):
    """Print triangle count and bounding box ratios in Y-up convention."""
    total_tris = 0
    min_x = min_y = min_z = 1e9
    max_x = max_y = max_z = -1e9

    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in parts:
        eval_obj = obj.evaluated_get(depsgraph)
        me = eval_obj.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        mw = obj.matrix_world
        for v in me.vertices:
            co = mw @ v.co
            min_x, max_x = min(min_x, co.x), max(max_x, co.x)
            min_y, max_y = min(min_y, co.y), max(max_y, co.y)
            min_z, max_z = min(min_z, co.z), max(max_z, co.z)
        eval_obj.to_mesh_clear()

    len_z_yup = max_y - min_y   # Blender Y -> glTF Z
    len_y_yup = max_z - min_z   # Blender Z -> glTF Y
    len_x_yup = max_x - min_x   # Blender X -> glTF X
    print(f"[STATS] Total triangles: {total_tris}")
    print(f"[STATS] Y-Up BBox (Z_len, Y_height, X_width): ({len_z_yup:.3f}, {len_y_yup:.3f}, {len_x_yup:.3f})")


def main():
    clear_scene()
    root, parts = build_fish_model()
    compute_stats(parts)

    # Export GLB (only the fish hierarchy, Y-Up)
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for p in parts:
        p.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )
    print(f"[EXPORT] Saved GLB: {GLB_PATH}")

    # Setup studio lighting & camera, render preview PNG, and save .blend
    setup_preview_studio()
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Saved Preview: {PREVIEW_PATH}")

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVE] Saved Blend: {BLEND_PATH}")


if __name__ == "__main__":
    main()
