"""The desert camp of the demo video and the pitch deck, made with Blender (bpy).

The scene is an illustration. The height of the water in the tank is not: it comes from outage.json,
which make_outage.py writes from the real weather of Liwa and the model of this project.

Run one still:  python scene.py still <name> <file.png>
Run a shot:     python scene.py shot <name> <folder> [first] [last]
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TANK_R, TANK_H, STAND = 0.62, 1.25, 0.75
TANK_AT = Vector((0.0, 0.0, 0.0))


# ---------------------------------------------------------------- helpers
def mat(name, color, rough=0.5, metal=0.0, **extra):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for key, value in extra.items():
        b.inputs[key.replace("_", " ")].default_value = value
    return m


def put(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


def box(name, at, size, material, bevel=0.0, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=(0, 0, rot))
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 4
        bpy.ops.object.shade_smooth_by_angle(angle=0.6)
    return put(o, material)


def cyl(name, at, r, h, material, rot=(0, 0, 0), verts=64, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=at, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    bpy.ops.object.shade_smooth_by_angle(angle=0.6)
    return put(o, material)


def pipe(name, points, r, material):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", r, 4
    s = curve.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    o = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(o)
    return put(o, material)


def front_only(nodes, links, fresnel):
    """Reflection on the outer side only. Inside reflections make noise and black bars."""
    geo, flip, mul = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
    flip.operation, mul.operation = "SUBTRACT", "MULTIPLY"
    flip.inputs[0].default_value = 1
    links.new(geo.outputs["Backfacing"], flip.inputs[1])
    links.new(flip.outputs[0], mul.inputs[0])
    links.new(fresnel.outputs[0], mul.inputs[1])
    return mul.outputs[0]


# ---------------------------------------------------------------- desert
def noise2(x, y, seed):
    """Smooth value noise."""
    rng = np.random.default_rng(seed)
    g = rng.random((256, 256))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b = g[xi % 256, yi % 256], g[(xi + 1) % 256, yi % 256]
    c, d = g[xi % 256, (yi + 1) % 256], g[(xi + 1) % 256, (yi + 1) % 256]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def dune_height(x, y):
    """Dunes with sharp, curved crests, like the real dunes of Liwa. The camp stands on flat ground."""
    wx = x + 30 * (noise2(x / 60 + 9, y / 60 + 4, 1) - 0.5) + 9 * (noise2(x / 21 + 2, y / 21 + 5, 6) - 0.5)
    wy = y + 30 * (noise2(x / 60 + 3, y / 60 + 8, 7) - 0.5) + 9 * (noise2(x / 21 + 7, y / 21 + 1, 12) - 0.5)

    def ridge(size, seed, power, stretch=1.9):
        n = noise2(wx / size / stretch + 5.3, wy / size + 2.1, seed)
        return (1 - np.abs(2 * n - 1)) ** power

    far = np.sqrt((x / 1.2) ** 2 + (y - 4) ** 2)
    ramp = np.clip((far - 17) / 60, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    distance = np.clip(far / 170, 0, 1)
    total = 15 * ridge(62, 21, 1.5) * (0.45 + 0.9 * distance) + 5.5 * ridge(27, 33, 1.4) + 1.3 * ridge(11, 44, 1.3)
    front = np.clip((y + 14) / 30, 0, 1)  # low ground behind the camera
    return total * ramp * (0.10 + 0.90 * front) + 0.10 * (noise2(x / 3.1, y / 3.1, 8) - 0.5) + 0.22 * (noise2(x / 9, y / 9, 9) - 0.5)


def desert():
    def grid(name, half, n, hole):
        axis = np.linspace(-1, 1, n)
        axis = np.sign(axis) * np.abs(axis) ** 1.55 * half  # more detail near the camp
        x, y = np.meshgrid(axis, axis, indexing="ij")
        z = dune_height(x, y + 0.0)
        verts = np.stack([x, y, z], -1).reshape(-1, 3)
        i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
        faces = np.stack([i, i + n, i + n + 1, i + 1], -1)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(len(verts))
        mesh.vertices.foreach_set("co", verts.ravel().astype(np.float32))
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
        mesh.update(calc_edges=True)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        o = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(o)
        return o
    ground = grid("desert", 420, 1300, 0)
    m = mat("sand", (0.64, 0.33, 0.125), 0.95)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.12
    geo = n.new("ShaderNodeNewGeometry")
    # colour: slow changes between red and pale sand
    big = n.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 0.05, 4
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.68
    ramp.color_ramp.elements[0].color = (0.56, 0.215, 0.055, 1)
    ramp.color_ramp.elements[1].color = (0.74, 0.40, 0.15, 1)
    l.new(geo.outputs["Position"], big.inputs["Vector"])
    l.new(big.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    # ripples of the wind, and grain
    wave = n.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction, wave.wave_profile = "BANDS", "X", "SIN"
    wave.inputs["Scale"].default_value = 2.9
    wave.inputs["Distortion"].default_value = 9.0
    wave.inputs["Detail"].default_value = 2.5
    wave.inputs["Detail Scale"].default_value = 0.55
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 90, 3
    patch = n.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 0.22
    for t in (wave, grain, patch):
        l.new(geo.outputs["Position"], t.inputs["Vector"])
    mask = n.new("ShaderNodeMapRange")
    mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = 0.38, 0.62
    l.new(patch.outputs["Fac"], mask.inputs["Value"])
    b1, b2 = n.new("ShaderNodeBump"), n.new("ShaderNodeBump")
    b1.inputs["Distance"].default_value = 0.011
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.35, 0.006
    l.new(mask.outputs["Result"], b1.inputs["Strength"])
    l.new(wave.outputs["Fac"], b1.inputs["Height"])
    l.new(grain.outputs["Fac"], b2.inputs["Height"])
    l.new(b1.outputs["Normal"], b2.inputs["Normal"])
    l.new(b2.outputs["Normal"], b.inputs["Normal"])
    put(ground, m)


def ground_z(x, y):
    return float(dune_height(np.array([x], float), np.array([y], float))[0])


# ---------------------------------------------------------------- palm tree
def palm(x, y, height, seed):
    rng = random.Random(seed)
    trunk = mat("trunk", (0.16, 0.10, 0.06), 0.95)
    leaf = bpy.data.materials.get("leaf") or mat("leaf", (0.085, 0.13, 0.035), 0.6)
    z0, lean, turn = ground_z(x, y), rng.uniform(0.02, 0.09), rng.uniform(0, 6.28)
    top = None
    steps = int(height / 0.17)
    for i in range(steps):
        t = i / steps
        at = (x + lean * height * t * t * math.cos(turn), y + lean * height * t * t * math.sin(turn), z0 + height * t)
        r = 0.21 - 0.05 * t + (0.08 if t < 0.05 else 0)
        bpy.ops.mesh.primitive_cone_add(radius1=r * 0.86, radius2=r * 1.12, depth=0.19, location=at, vertices=14)
        put(bpy.context.object, trunk)
        top = Vector(at)
    verts, faces = [], []
    for f in range(46):
        a = f * 2.399 + rng.uniform(-0.2, 0.2)
        up = 1.25 - 1.75 * (f / 46) + rng.uniform(-0.1, 0.1)
        length = rng.uniform(2.1, 2.9)
        p, d, pts = Vector(top), up, []
        for k in range(17):
            pts.append(p.copy())
            p += Vector((math.cos(a) * math.cos(d), math.sin(a) * math.cos(d), math.sin(d))) * length / 16
            d -= 0.085 + 0.05 * k / 16
        side = Vector((-math.sin(a), math.cos(a), 0))
        for k in range(1, 16):
            along = (pts[k + 1] - pts[k]).normalized()
            size = 0.50 * math.sin(math.pi * (0.12 + 0.82 * k / 16)) + 0.07
            for s in (-1, 1):
                for q in (0.0, 0.33, 0.66):
                    base = pts[k].lerp(pts[k + 1], q)
                    tip = base + (side * s * 0.80 + along * 0.62 + Vector((0, 0, 0.18 - rng.uniform(0.05, 0.4)))) * size
                    w = along * 0.018
                    i = len(verts)
                    verts += [base - w, base + w, tip]
                    faces.append((i, i + 1, i + 2))
            i = len(verts)
            w = side * 0.013
            verts += [pts[k] - w, pts[k] + w, pts[k + 1] + w, pts[k + 1] - w]
            faces.append((i, i + 1, i + 2, i + 3))
    mesh = bpy.data.meshes.new("fronds")
    mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("fronds", mesh)
    bpy.context.collection.objects.link(o)
    put(o, leaf)


# ---------------------------------------------------------------- camp
def cabin(x, y, rot, long=6.0, lights=False):
    wall, dark = mat("wall", (0.80, 0.77, 0.70), 0.6), mat("window", (0.03, 0.045, 0.06), 0.08)
    if lights:
        dark = mat("window", (0.9, 0.6, 0.3), 0.3, Emission_Color=(1.0, 0.62, 0.28, 1), Emission_Strength=1.1)
    trim, grey = mat("trim", (0.28, 0.33, 0.36), 0.5), mat("ac", (0.62, 0.62, 0.60), 0.5)
    z = ground_z(x, y)
    parent = bpy.data.objects.new("cabin", None)
    bpy.context.collection.objects.link(parent)
    parts = [box("body", (0, 0, 1.55), (long, 2.6, 2.5), wall, 0.03), box("roof", (0, 0, 2.86), (long + 0.25, 2.9, 0.12), trim, 0.02),
             box("base", (0, 0, 0.2), (long - 0.2, 2.4, 0.4), trim)]
    for i in range(int(long * 5)):  # ribs of the metal wall
        parts.append(box("rib", (-long / 2 + 0.1 + i * 0.2, -1.31, 1.55), (0.03, 0.025, 2.4), wall))
    for wx in (-long * 0.30, long * 0.30):
        parts += [box("frame", (wx, -1.33, 1.85), (1.12, 0.05, 0.92), trim, 0.01), box("glass", (wx, -1.36, 1.85), (1.0, 0.03, 0.8), dark)]
    parts += [box("door", (0, -1.34, 1.35), (0.92, 0.05, 2.05), trim, 0.01), box("step", (0, -1.75, 0.16), (1.2, 0.6, 0.32), trim, 0.01),
              box("ac", (long * 0.30, -1.55, 2.60), (0.8, 0.36, 0.34), grey, 0.03)]
    for p in parts:
        p.parent = parent
    parent.location, parent.rotation_euler = (x, y, z - 0.05), (0, 0, rot)


def machine(x, y, rot, number):
    """A water-from-air machine: a metal cabinet with a fan, an air grille and a light."""
    shell = bpy.data.materials.get("shell") or mat("shell", (0.83, 0.85, 0.86), 0.32, 0.1)
    dark = bpy.data.materials.get("grille") or mat("grille", (0.035, 0.04, 0.045), 0.5)
    blue = bpy.data.materials.get("accent") or mat("accent", (0.02, 0.22, 0.62), 0.35)
    light = bpy.data.materials.get("led") or mat("led", (0.1, 0.6, 1.0), 0.4, Emission_Color=(0.15, 0.65, 1.0, 1), Emission_Strength=6.0)
    z = ground_z(x, y)
    parent = bpy.data.objects.new(f"machine{number}", None)
    bpy.context.collection.objects.link(parent)
    parts = [box("cab", (0, 0, 0.86), (0.82, 0.72, 1.5), shell, 0.045), box("foot", (0, 0, 0.07), (0.74, 0.64, 0.14), dark),
             box("band", (0, -0.363, 1.49), (0.822, 0.01, 0.10), blue), box("led", (0.30, -0.371, 1.49), (0.09, 0.012, 0.025), light),
             box("inset", (0, -0.355, 0.92), (0.66, 0.03, 0.86), dark, 0.01)]
    for i in range(15):
        o = box("slat", (0, -0.377, 0.53 + i * 0.056), (0.64, 0.045, 0.012), shell)
        o.rotation_euler = (0.55, 0, 0)
        parts.append(o)
    parts.append(cyl("cowl", (0, 0, 1.64), 0.30, 0.07, dark, bevel=0.01))
    for r in (0.10, 0.17, 0.24, 0.30):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.006, location=(0, 0, 1.69), major_segments=48, minor_segments=6)
        parts.append(put(bpy.context.object, shell))
    for p in parts:
        p.parent = parent
    parent.location, parent.rotation_euler = (x, y, z), (0, 0, rot)
    return parent


def tank():
    steel, cap = mat("steel", (0.50, 0.52, 0.53), 0.35, 0.9), mat("cap", (0.05, 0.16, 0.33), 0.4)
    z = ground_z(0, 0)
    for a in range(4):
        x, y = 0.50 * math.cos(a * math.pi / 2 + 0.785), 0.50 * math.sin(a * math.pi / 2 + 0.785)
        cyl("leg", (x, y, z + STAND / 2), 0.032, STAND, steel, verts=20)
        b = (a + 1) * math.pi / 2 + 0.785
        pipe("brace", [(x, y, z + 0.18), (0.50 * math.cos(b), 0.50 * math.sin(b), z + 0.18)], 0.014, steel)
        pipe("brace", [(x, y, z + 0.18), (0.50 * math.cos(b), 0.50 * math.sin(b), z + STAND - 0.05)], 0.010, steel)
    floor = z + STAND + 0.05
    cyl("plate", (0, 0, z + STAND + 0.015), TANK_R + 0.06, 0.07, steel, bevel=0.01)
    cyl("lid", (0, 0, floor + TANK_H + 0.05), TANK_R + 0.04, 0.10, cap, bevel=0.02)
    cyl("hatch", (0, 0, floor + TANK_H + 0.13), 0.20, 0.08, steel, bevel=0.01)
    for a in range(6):  # thin rods that hold the lid
        pipe("rod", [((TANK_R + 0.03) * math.cos(a * 1.0472 + 0.52), (TANK_R + 0.03) * math.sin(a * 1.0472 + 0.52), q) for q in (floor, floor + TANK_H)], 0.008, steel)
    # glass: reflection only, so that the water stays clear
    glass = bpy.data.materials.new("glass")
    glass.use_nodes = True
    n, l = glass.node_tree.nodes, glass.node_tree.links
    n.clear()
    out, mix, see, shine, fres = (n.new("ShaderNode" + k) for k in ("OutputMaterial", "MixShader", "BsdfTransparent", "BsdfGlossy", "Fresnel"))
    see.inputs["Color"].default_value = (0.93, 0.97, 0.98, 1)
    shine.inputs["Roughness"].default_value = 0.02
    fres.inputs["IOR"].default_value = 1.38
    for a, b in ((front_only(n, l, fres), mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (shine.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        l.new(a, b)
    bpy.ops.mesh.primitive_cylinder_add(radius=TANK_R, depth=TANK_H, location=(0, 0, floor + TANK_H / 2), vertices=128, end_fill_type="NOTHING")
    bpy.ops.object.shade_smooth()
    put(bpy.context.object, glass)
    # water
    # water: a clear blue tint, with no refraction, so that a viewer can read the level
    water = bpy.data.materials.new("water")
    water.use_nodes = True
    n, l = water.node_tree.nodes, water.node_tree.links
    n.clear()
    out, mix, see, shine, fres, tex, bump = (n.new("ShaderNode" + k) for k in (
        "OutputMaterial", "MixShader", "BsdfTransparent", "BsdfPrincipled", "Fresnel", "TexNoise", "Bump"))
    see.inputs["Color"].default_value = (0.16, 0.52, 0.90, 1)
    body = n.new("ShaderNodeMath")  # a part of the water is solid blue, so that a full tank looks full
    body.operation, body.inputs[1].default_value = "MAXIMUM", 0.34
    shine.inputs["Base Color"].default_value = (0.02, 0.30, 0.78, 1)
    shine.inputs["Roughness"].default_value = 0.08
    fres.inputs["IOR"].default_value = 1.9
    tex.noise_dimensions = "4D"
    tex.inputs["Scale"].default_value = 4
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.3, 0.03
    for a, b in ((tex.outputs["Fac"], bump.inputs["Height"]), (bump.outputs["Normal"], shine.inputs["Normal"]), (front_only(n, l, fres), body.inputs[0]), (body.outputs[0], mix.inputs[0]),
                 (see.outputs[0], mix.inputs[1]), (shine.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs["Surface"])):
        l.new(a, b)
    w = cyl("water", (0, 0, 0), TANK_R - 0.012, 1.0, water, verts=128)
    for v in w.data.vertices:  # the bottom of the water stays at the floor of the tank
        v.co.z += 0.5
    w.location = (0, 0, floor + 0.004)
    return w, tex


def set_level(water, level):
    water.scale.z = max(0.004, level) * (TANK_H - 0.05)


def jerrycans():
    blue = mat("can", (0.03, 0.20, 0.50), 0.45)
    for i, (x, y, r) in enumerate(((0.95, -0.95, 0.4), (1.28, -0.75, 1.1), (-0.98, -0.85, -0.5))):
        z = ground_z(x, y)
        box("can", (x, y, z + 0.17), (0.28, 0.18, 0.36), blue, 0.035, r)
        box("grip", (x, y, z + 0.385), (0.16, 0.035, 0.05), blue, 0.012, r)


def place_machines(count):
    """One machine stands beside the tank. Nine machines stand in a curve behind it."""
    steel = bpy.data.materials.get("steel")
    z = ground_z(0, 0)
    if count == 1:
        spots = [(1.62, 0.35, -0.22)]
    else:
        spots = []
        for i in range(count):
            a = math.radians(158 - 136 * i / (count - 1))
            spots.append((3.25 * math.cos(a) * 1.18, 0.35 + 2.15 * math.sin(a), a - math.pi / 2))
    for i, (x, y, rot) in enumerate(spots):
        machine(x, y, rot, i)
        zm = ground_z(x, y)
        top = z + STAND + TANK_H + 0.17
        back = (x - 0.28 * math.sin(-rot), y + 0.30 * math.cos(rot), zm + 0.06)
        pipe("hose", [back, (x * 0.6, y * 0.6 + 0.55, zm + 0.05), (0.10, 0.80, z + 0.05), (0.06, 0.76, top), (0.04, 0.18, top)], 0.016, steel)


# ---------------------------------------------------------------- light and camera
def sky(elevation, turn, strength):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    s = n.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"):
        try:
            s.sky_type = kind
            break
        except TypeError:
            continue
    s.sun_elevation, s.sun_rotation, s.sun_size = math.radians(elevation), math.radians(turn), math.radians(1.1)
    s.altitude = 100
    for key, value in (("air_density", 1.0), ("dust_density", 2.6), ("aerosol_density", 2.6), ("ozone_density", 1.4)):
        if hasattr(s, key):
            setattr(s, key, value)
    l.new(s.outputs[0], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = strength
    return s


def camera(at, look, lens, fstop=None):
    data = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", data)
    bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o
    aim(o, at, look)
    data.lens, data.clip_end = lens, 2000
    if fstop:
        data.dof.use_dof, data.dof.aperture_fstop = True, fstop
        data.dof.focus_distance = (Vector(look) - Vector(at)).length
    return o


def aim(o, at, look):
    o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def mixv(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# ---------------------------------------------------------------- shots
with open(os.path.join(HERE, "outage.json"), encoding="utf-8") as handle:
    OUTAGE = json.load(handle)


def level_at(machines, day):
    """Share of the tank that is full, at a time in days (1.0 = the first morning)."""
    series = OUTAGE["morning_litres"][str(machines)]
    k = min(max(day - 1, 0), len(series) - 1.001)
    i = int(k)
    return (series[i] * (1 - (k - i)) + series[i + 1] * (k - i)) / OUTAGE["tank_litres"]


def people():
    """50 simple figures. The 15 that stand nearest to the machine come first in the list."""
    m = bpy.data.materials.new("person")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    info = n.new("ShaderNodeObjectInfo")
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55
    l.new(info.outputs["Color"], b.inputs["Base Color"])
    rng, spots = random.Random(4), []
    for row in range(5):
        for col in range(10):
            spots.append((3.0 + col * 0.74 + rng.uniform(-0.09, 0.09) + (row % 2) * 0.3, -1.75 + row * 0.86 + rng.uniform(-0.09, 0.09)))
    spots.sort(key=lambda p: p[0])
    figures = []
    for x, y in spots:
        z, tall = ground_z(x, y), rng.uniform(0.93, 1.07)
        bpy.ops.mesh.primitive_cone_add(radius1=0.235, radius2=0.115, depth=1.22, location=(x, y, z + 0.61 * tall), vertices=40)
        body = bpy.context.object
        mod = body.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = 0.05, 4
        bpy.ops.object.shade_smooth_by_angle(angle=0.9)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.165, location=(x, y, z + 1.40 * tall), segments=32, ring_count=20)
        head = bpy.context.object
        bpy.ops.object.shade_smooth()
        for o in (body, head):
            o.scale.z = tall
            o.data.materials.append(m)
        figures.append((body, head))
    return figures


WITH_WATER, NO_WATER = (0.02, 0.27, 0.72), (0.30, 0.20, 0.13)

# machines, frames, sun (elevation, turn) and camera (position, look) at the start and at the end.
# days: (share of the shot, day of the outage). turn_off: the part of the shot where 35 people lose their water.
SHOTS = {
    "arrive": dict(machines=1, frames=110, sun=((20, 57), (20, 57)), cam=(((-6.6, -13.5, 2.9), (0.7, 2.2, 2.1)), ((-5.0, -10.6, 2.5), (0.7, 2.0, 1.95))), lens=33, days=((0, 1), (1, 1))),
    "buy": dict(machines=1, frames=230, sun=((23, 60), (23, 60)), cam=(((3.3, -4.6, 1.25), (0.75, 0.2, 1.22)), ((1.5, -5.0, 1.45), (0.55, 0.2, 1.26))), lens=38, days=((0, 1), (1, 1))),
    "drain": dict(machines=1, frames=290, sun=((30, 28), (14, 84)), cam=(((-0.9, -4.7, 1.55), (-0.10, 0.1, 1.30)), ((-0.3, -4.1, 1.50), (-0.02, 0.1, 1.30))), lens=36,
                  days=((0, 1), (0.36, 1), (0.50, 5), (0.66, 5.6), (0.84, 10), (1, 10))),
    "empty": dict(machines=1, frames=130, sun=((13, 84), (12.4, 85)), cam=(((-0.5, -2.9, 1.5), (0.1, 0.1, 1.38)), ((-0.2, -2.5, 1.46), (0.08, 0.1, 1.36))), lens=36, days=((0, 10), (1, 10))),
    "crowd": dict(machines=1, frames=260, sun=((27, 46), (25, 50)), cam=(((3.4, -10.6, 4.6), (5.0, 0.2, 0.95)), ((4.8, -10.2, 4.2), (5.15, 0.2, 0.98))), lens=34, days=((0, 1), (1, 1)), people=True, turn_off=(0.52, 0.90)),
    "nine": dict(machines=9, frames=290, sun=((36, 22), (17, 70)), cam=(((-3.4, -8.2, 3.5), (0.1, 0.9, 1.15)), ((1.4, -7.1, 2.6), (0.0, 0.8, 1.2))), lens=35, days=((0, 1), (0.20, 1), (0.72, 60), (1, 60))),
    "dusk": dict(machines=1, frames=400, sun=((6.6, 32), (5.0, 33)), exposure=0.55, lights=True, cam=(((-4.6, -9.8, 2.2), (0.4, 2.0, 2.1)), ((-6.6, -14.0, 3.0), (0.7, 2.0, 2.7))), lens=32, days=((0, 1), (1, 1))),
    # pictures for the deck, with free space for the title
    "deck_cover": dict(machines=9, frames=2, sun=((25, 48), (25, 48)), cam=(((-2.9, -12.6, 3.0), (0.1, 1.5, 4.0)),) * 2, lens=31, days=((0, 1), (1, 1))),
    "deck_crowd": dict(machines=1, frames=2, sun=((25, 50), (25, 50)), cam=(((4.3, -13.2, 4.2), (4.9, 0.2, 3.2)),) * 2, lens=33, days=((0, 1), (1, 1)), people=True, turn_off=(0.0, 0.5)),
    "deck_days": dict(machines=1, frames=10, sun=((24, 52), (24, 52)), cam=(((-0.42, -4.7, 1.62), (0.0, 0.1, 1.66)),) * 2, lens=36, days=((0, 1), (1, 10))),
    "deck_dusk": dict(machines=1, frames=2, sun=((6.0, 34), (6.0, 34)), exposure=0.55, lights=True, cam=(((-5.2, -13.0, 2.6), (-4.0, 2.0, 3.4)),) * 2, lens=32, days=((0, 1), (1, 1))),
}


def day_at(keys, t):
    for (t0, d0), (t1, d1) in zip(keys, keys[1:]):
        if t <= t1:
            return d0 + (d1 - d0) * smooth((t - t0) / (t1 - t0)) if t1 - t0 < 0.5 else d0 + (d1 - d0) * (t - t0) / (t1 - t0)
    return keys[-1][1]


def build(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    desert()
    water, ripple = tank()
    jerrycans()
    place_machines(shot["machines"])
    lights = shot.get("lights", False)
    cabin(-7.4, 8.6, 0.16, lights=lights)
    cabin(0.4, 10.4, -0.03, lights=lights)
    cabin(8.4, 9.0, -0.22, lights=lights)
    palm(-11.6, 6.4, 5.4, 3)
    palm(4.7, 7.4, 4.5, 5)
    palm(13.4, 7.0, 6.0, 8)
    figures = people() if shot.get("people") else []
    s = bpy.context.scene
    (at, look) = shot["cam"][0]
    cam = camera(at, look, shot["lens"], 5.6)
    sky_node = sky(*shot["sun"][0], float(os.environ.get("SKY", "0.16")))
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", int(os.environ.get("SAMPLES", "64")), True, 0.02
    c.use_denoising, c.denoiser = True, "OPTIX"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 10, 8, 16, 0
    c.caustics_refractive = c.caustics_reflective = False
    c.sample_clamp_indirect = 6
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = os.environ.get("LOOK", "AgX - Punchy")
    s.view_settings.exposure = shot.get("exposure", -0.15)
    s.render.resolution_x, s.render.resolution_y = int(os.environ.get("WIDTH", "1920")), int(os.environ.get("HEIGHT", "1080"))
    s.render.image_settings.file_format = "PNG"
    return dict(scene=s, cam=cam, sky=sky_node, water=water, ripple=ripple, figures=figures)


def pose(parts, shot, t):
    """t goes from 0 to 1 over the shot."""
    (a0, l0), (a1, l1) = shot["cam"]
    aim(parts["cam"], mixv(a0, a1, smooth(t)), mixv(l0, l1, smooth(t)))
    parts["cam"].data.dof.focus_distance = (Vector(parts["cam"].location) - Vector((0, 0, 1.4))).length
    e, r = mixv(shot["sun"][0], shot["sun"][1], t)
    r = float(os.environ.get("TURN", r))
    parts["sky"].sun_elevation, parts["sky"].sun_rotation = math.radians(e), math.radians(r)
    set_level(parts["water"], level_at(shot["machines"], day_at(shot["days"], t)))
    for i, figure in enumerate(parts["figures"]):
        first, last = shot["turn_off"]
        off = 0 if i < 15 else smooth((t - first - (last - first) * 0.8 * (49 - i) / 35) / 0.07)
        for o in figure:
            o.color = (*mixv(WITH_WATER, NO_WATER, off), 1)
    parts["ripple"].inputs["W"].default_value = t * shot["frames"] / 30 * 0.8


def main():
    mode, name, out = sys.argv[1:4]
    shot = SHOTS[name]
    parts = build(shot)
    if mode == "still":
        pose(parts, shot, float(sys.argv[4]) if len(sys.argv) > 4 else 0.5)
        parts["scene"].render.filepath = os.path.abspath(out)
        bpy.ops.render.render(write_still=True)
        return
    first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    last = int(sys.argv[5]) if len(sys.argv) > 5 else shot["frames"] - 1
    os.makedirs(out, exist_ok=True)
    for f in range(first, last + 1):
        path = os.path.abspath(os.path.join(out, f"{f:04d}.png"))
        if os.path.exists(path):
            continue
        pose(parts, shot, f / (shot["frames"] - 1))
        parts["scene"].render.filepath = path
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
