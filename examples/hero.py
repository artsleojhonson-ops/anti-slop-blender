"""ANTI SLOP lettering on a plain white background, built entirely from code.

blender -b --factory-startup --python-exit-code 1 -P examples/hero.py -- --out renders/hero.png
Add --previews renders/previews to render the seven review stills instead.
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skill", "scripts"))
import antislop as a  # noqa: E402

CAP_HEIGHT = 0.30
GAP = 0.034
WORD_GAP = 0.27


def options():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="renders/hero.png")
    parser.add_argument("--previews")
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--samples", type=int, default=256)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def mesh_object(name, bm, material, angle=35):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)
    a.smooth(obj, angle)
    return obj


def letter(char, material):
    """A solid character with rounded edges, standing on the ground."""
    curve = bpy.data.curves.new(f"Letter_{char}", "FONT")
    curve.body = char
    curve.size = CAP_HEIGHT / 0.70
    curve.extrude = 0.050
    curve.offset = 0.010
    curve.bevel_depth = 0.006
    curve.bevel_resolution = 4
    curve.resolution_u = 32
    curve.materials.append(material)
    obj = bpy.data.objects.new(curve.name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler.x = math.pi / 2
    return obj


def ring(material, outer=0.166, inner=0.092, depth=0.112, segments=256):
    """A machined ring that stands in for the letter O."""
    bm = bmesh.new()
    half = depth / 2
    profile = [(inner, -half), (outer, -half), (outer, half), (inner, half)]
    loops = [[bm.verts.new((r * math.cos(math.tau * s / segments), r * math.sin(math.tau * s / segments), z))
              for r, z in profile] for s in range(segments)]
    for s in range(segments):
        here, there = loops[s], loops[(s + 1) % segments]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((here[i], here[j], there[j], there[i]))
    obj = mesh_object("Ring_O", bm, material)
    a.bevel(obj, width=0.007, segments=4)
    obj.rotation_euler.x = math.pi / 2
    return obj


def place(obj, left, y=0.0):
    """Ground an object and put its left edge at `left`. Returns its right edge."""
    a.ground(obj)
    low, high = a.world_bounds(obj)
    obj.location.x += left - low.x
    obj.location.y += y - (low.y + high.y) / 2
    return left + high.x - low.x


def build():
    ink = a.car_paint("CharcoalPaint", a.srgb("#1D1E22"))
    steel = a.brushed_metal("BrushedSteel", (0.40, 0.41, 0.43), axis="Z", low=0.20, high=0.34, anisotropy=0.85)
    red = a.car_paint("RedPaint", (0.55, 0.012, 0.014))
    rubber = a.rubber("Rubber", a.srgb("#2A2B2F"))

    root = a.empty("ROOT_Title")
    parts = []
    cursor = 0.0
    for word in ("ANTI", "SLOP"):
        for char in word:
            part = ring(steel) if char == "O" else letter(char, ink)
            cursor = place(part, cursor) + GAP
            parts.append(part)
        end = cursor - GAP
        cursor = end + WORD_GAP
        if word == "ANTI":
            gap_centre = end + WORD_GAP / 2
    width = end

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=0.075)
    ball = mesh_object("Ball", bm, red, angle=180)
    place(ball, gap_centre - 0.075, y=-0.06)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.105)
    cube = mesh_object("Cube", bm, rubber)
    a.bevel(cube, width=0.008, segments=4)
    cube.rotation_euler.z = math.radians(28)
    place(cube, width + 0.05, y=-0.10)
    parts += [ball, cube]

    for part in parts:
        a.attach(part, root)
    root.location.x = -(width + 0.19) / 2
    a.ground(root)
    return root


def studio(scene):
    """Soft daylight studio. The floor only receives shadows."""
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    backdrop = world.node_tree.nodes["Background"]
    backdrop.inputs[0].default_value = (1, 1, 1, 1)
    backdrop.inputs[1].default_value = 0.32
    scene.render.film_transparent = True

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=20)
    white = bpy.data.materials.new("Paper")
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = a.srgb("#EBEBEB")
    mesh_object("Floor", bm, white).is_shadow_catcher = True

    centre = (0, 0, 0.15)
    a.area_light("Key_Window", (-2.4, -2.2, 2.6), centre, 170, (1.3, 1.3), 5600)
    a.area_light("Rim_Strip", (2.2, 1.8, 1.6), centre, 60, (0.4, 2.0), 4500)

    shot = a.camera("ShotCamera", (-0.92, -7.75, 1.28), (0, -0.05, 0.13), lens=85, fstop=8, focus=(0, -0.06, 0.15))
    scene.camera = shot


def on_white(path):
    """Flatten a transparent render onto pure white."""
    image = bpy.data.images.load(path)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)
    alpha = pixels[:, 3:4]
    pixels[:, :3] = pixels[:, :3] * alpha + (1 - alpha)
    pixels[:, 3] = 1
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = "PNG"
    image.save(filepath=path)


def main():
    opts = options()
    scene = a.reset_scene(samples=opts.samples, width=1600, height=800)
    root = build()
    studio(scene)
    low, high = a.world_bounds(root)
    print("Title size (m):", tuple(round(v, 3) for v in high - low), "lowest point:", round(low.z, 6))
    if opts.previews:
        paths = a.render_previews(opts.previews, (0, 0, 0.15), radius=4.6, closeup=(0.45, -0.05, 0.17))
    else:
        paths = [a.render_still(opts.out, opts.scale)]
    for path in paths:
        on_white(path)


main()
