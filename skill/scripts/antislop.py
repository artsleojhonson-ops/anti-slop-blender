"""Scene helpers for Blender 5.x. Import from a script run with `blender -b -P`."""
import math
import os

import bpy
from mathutils import Vector


# ---------------------------------------------------------------- scene

def reset_scene(seed=7, samples=128, width=1920, height=1080, fps=24):
    """Start from an empty scene with Cycles, AgX and denoising configured."""
    if not bpy.app.background:
        raise RuntimeError("reset_scene() discards the open file. Run it with `blender -b`.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.seed = seed
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.fps = fps
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return scene


def srgb(hex_color):
    """Convert '#RRGGBB' to the linear RGBA that Blender sockets expect."""
    h = hex_color.lstrip("#")
    channels = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                 for c in channels) + (1.0,)


# ---------------------------------------------------------------- geometry and rig

def bevel(obj, width=0.004, segments=3, angle=30):
    """Round every edge sharper than `angle` degrees."""
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.harden_normals = True
    return mod


def smooth(obj, angle=35):
    """Smooth-shade a mesh, keeping edges sharper than `angle` degrees crisp."""
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(angle))
    return obj


def empty(name, location=(0, 0, 0), parent=None):
    """Create an empty for a root or pivot. `location` is in world space."""
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_size = 0.1
    obj.location = location
    if parent:
        attach(obj, parent)
    return obj


def attach(child, parent):
    """Parent `child` without moving it."""
    bpy.context.view_layer.update()
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = world
    bpy.context.view_layer.update()


def world_bounds(root):
    """World-space (min, max) of the evaluated meshes at and below `root`."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    low = Vector((math.inf,) * 3)
    high = Vector((-math.inf,) * 3)
    for obj in [root, *root.children_recursive]:
        if obj.type not in {"MESH", "CURVE", "SURFACE", "FONT"}:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        for vertex in mesh.vertices:
            point = evaluated.matrix_world @ vertex.co
            low = Vector(map(min, low, point))
            high = Vector(map(max, high, point))
        evaluated.to_mesh_clear()
    if math.isinf(low.z):
        raise ValueError(f"{root.name} has no geometry to measure")
    return low, high


def ground(root, z=0.0):
    """Move `root` so its lowest point sits at `z`. Returns the shift applied."""
    low, _ = world_bounds(root)
    shift = z - low.z
    matrix = root.matrix_world.copy()
    matrix.translation.z += shift
    root.matrix_world = matrix
    bpy.context.view_layer.update()
    return shift


def set_interpolation(obj, mode="LINEAR"):
    """Set the interpolation of every keyframe on `obj`."""
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = mode


def roll_wheel(pivot, radius, distance, start, end, axle="X", interpolation="LINEAR"):
    """Keyframe a wheel that rolls `distance` metres without slipping.

    Axle X rolls toward +Y, axle Y rolls toward +X. Use a negative distance to
    reverse. Give the root the same distance, frames and interpolation.
    """
    index = "XY".index(axle)
    turn = distance / radius * (-1 if axle == "X" else 1)
    pivot.rotation_mode = "XYZ"
    pivot.keyframe_insert("rotation_euler", index=index, frame=start)
    pivot.rotation_euler[index] += turn
    pivot.keyframe_insert("rotation_euler", index=index, frame=end)
    set_interpolation(pivot, interpolation)
    return turn


# ---------------------------------------------------------------- materials

def _material(name):
    material = bpy.data.materials.new(name)
    tree = material.node_tree
    return material, tree, tree.nodes["Principled BSDF"]


def _noise(tree, scale, detail=6.0, coords="Object"):
    position = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    tree.links.new(position.outputs[coords], noise.inputs["Vector"])
    return noise.outputs[0]


def _remap(tree, value, low, high, source=(0.3, 0.7)):
    node = tree.nodes.new("ShaderNodeMapRange")
    for socket, number in zip(("From Min", "From Max", "To Min", "To Max"), (*source, low, high)):
        node.inputs[socket].default_value = number
    tree.links.new(value, node.inputs["Value"])
    return node.outputs["Result"]


def _math(tree, operation, a, b):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    for socket, value in zip(node.inputs, (a, b)):
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            tree.links.new(value, socket)
    return node.outputs[0]


def _mix_color(tree, factor, a, b):
    node = tree.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    tree.links.new(factor, node.inputs[0])
    for index, value in ((6, a), (7, b)):
        if isinstance(value, tuple):
            node.inputs[index].default_value = value
        else:
            tree.links.new(value, node.inputs[index])
    return node.outputs[2]


def _bump(tree, height, shader, strength, distance):
    node = tree.nodes.new("ShaderNodeBump")
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = distance
    tree.links.new(height, node.inputs["Height"])
    tree.links.new(node.outputs["Normal"], shader.inputs["Normal"])
    return node


def vary_roughness(material, low, high, broad=6.0, fine=140.0):
    """Drive roughness from a broad and a fine noise, mapped to low..high."""
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    total = _math(tree, "ADD",
                  _math(tree, "MULTIPLY", _noise(tree, broad), 0.65),
                  _math(tree, "MULTIPLY", _noise(tree, fine), 0.35))
    tree.links.new(_remap(tree, total, low, high), shader.inputs["Roughness"])
    return material


def _rgba(color):
    return tuple(color) if len(color) == 4 else (*color, 1.0)


def car_paint(name, color, flake=900.0):
    """Metallic flake base under a clear coat."""
    material, tree, shader = _material(name)
    base = _rgba(color)
    bright = tuple(min(c * 1.8 + 0.01, 0.8) for c in base[:3]) + (1.0,)
    sparkle = _remap(tree, _noise(tree, flake, 2.0), 0.0, 1.0, (0.45, 0.7))
    tree.links.new(_mix_color(tree, sparkle, base, bright), shader.inputs["Base Color"])
    shader.inputs["Metallic"].default_value = 1.0
    shader.inputs["Coat Weight"].default_value = 1.0
    shader.inputs["Coat IOR"].default_value = 1.5
    tree.links.new(_remap(tree, _noise(tree, 9.0), 0.03, 0.06), shader.inputs["Coat Roughness"])
    return vary_roughness(material, 0.28, 0.45)


def rubber(name, color=None):
    """Matte charcoal rubber."""
    material, tree, shader = _material(name)
    base = _rgba(color) if color else srgb("#17181B")
    dusty = tuple(c * 1.9 for c in base[:3]) + (1.0,)
    tree.links.new(_mix_color(tree, _remap(tree, _noise(tree, 11.0), 0.0, 1.0), base, dusty),
                   shader.inputs["Base Color"])
    _bump(tree, _noise(tree, 700.0, 3.0), shader, 0.18, 0.0004)
    return vary_roughness(material, 0.72, 0.85)


def brushed_metal(name, color=(0.62, 0.63, 0.65), axis="X", low=0.18, high=0.40, anisotropy=0.75):
    """Metal with a circular grain around the object's `axis`."""
    material, tree, shader = _material(name)
    shader.inputs["Base Color"].default_value = _rgba(color)
    shader.inputs["Metallic"].default_value = 1.0
    shader.inputs["Anisotropic"].default_value = anisotropy
    tangent = tree.nodes.new("ShaderNodeTangent")
    tangent.direction_type = "RADIAL"
    tangent.axis = axis
    tree.links.new(tangent.outputs[0], shader.inputs["Tangent"])
    return vary_roughness(material, low, high, 8.0, 260.0)


def glass(name, color=(1, 1, 1), roughness=0.02):
    """Clear glass with faint handling marks. Model real wall thickness."""
    material, tree, shader = _material(name)
    shader.inputs["Base Color"].default_value = _rgba(color)
    shader.inputs["Transmission Weight"].default_value = 1.0
    shader.inputs["IOR"].default_value = 1.52
    tree.links.new(_remap(tree, _noise(tree, 7.0), 0.0, roughness), shader.inputs["Roughness"])
    return material


def wet_asphalt(name, puddle_level=0.5, puddle_scale=1.1):
    """Dark aggregate with flat, reflective puddles. Raise the level for less water."""
    material, tree, shader = _material(name)
    pool = _noise(tree, puddle_scale, 4.0)
    dry = _remap(tree, pool, 0.0, 1.0, (puddle_level - 0.05, puddle_level + 0.05))
    grain = _noise(tree, 95.0, 6.0)
    stone = tree.nodes.new("ShaderNodeTexVoronoi")
    stone.inputs["Scale"].default_value = 85.0
    position = tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(position.outputs["Object"], stone.inputs["Vector"])

    speckle = _mix_color(tree, _remap(tree, grain, 0.0, 1.0), srgb("#131417"), srgb("#292B2F"))
    tree.links.new(_mix_color(tree, dry, srgb("#121316"), speckle), shader.inputs["Base Color"])
    damp = _remap(tree, grain, 0.42, 0.75)
    rough = tree.nodes.new("ShaderNodeMix")
    rough.inputs[2].default_value = 0.05
    tree.links.new(dry, rough.inputs[0])
    tree.links.new(damp, rough.inputs[3])
    tree.links.new(rough.outputs[0], shader.inputs["Roughness"])

    height = _math(tree, "ADD", _math(tree, "MULTIPLY", stone.outputs["Distance"], -0.7), grain)
    _bump(tree, _math(tree, "MULTIPLY", height, dry), shader, 0.8, 0.007)
    return material


# ---------------------------------------------------------------- light and camera

def kelvin(temperature):
    """Approximate linear RGB of a black body, normalised to its brightest channel."""
    t = temperature / 100
    red = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    green = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * (t - 60) ** -0.0755
    blue = 255 if t >= 66 else (0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04)
    linear = [(max(0, min(255, c)) / 255) ** 2.2 for c in (red, green, blue)]
    return tuple(c / max(linear) for c in linear)


def aim(obj, target):
    """Point the -Z axis of a light or camera at `target`."""
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def area_light(name, location, target, power, size=(1.0, 1.0), temperature=5500):
    """Rectangular soft light aimed at `target`."""
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = power
    data.color = kelvin(temperature)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


def camera(name, location, target, lens=50, fstop=2.8, focus=None):
    """Camera aimed at `target` and focused on `focus` (defaults to the target)."""
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.dof.use_dof = True
    data.dof.aperture_fstop = fstop
    data.dof.focus_distance = (Vector(focus or target) - Vector(location)).length
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


# ---------------------------------------------------------------- render

def render_still(path, scale=100, samples=None):
    """Render the current frame to a PNG."""
    scene = bpy.context.scene
    render = scene.render
    saved = render.resolution_percentage, scene.cycles.samples
    render.resolution_percentage = scale
    if samples:
        scene.cycles.samples = samples
    render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    render.resolution_percentage, scene.cycles.samples = saved
    return render.filepath


def render_previews(folder, target, radius, closeup=None, scale=25, samples=48):
    """Render the seven review stills. The scene must already have a shot camera.

    `radius` is the distance in metres of the wide view. `closeup` is the point
    the material view inspects; it defaults to the target.
    """
    scene = bpy.context.scene
    shot = scene.camera
    if shot is None:
        raise RuntimeError("Set scene.camera to the shot camera first")
    os.makedirs(folder, exist_ok=True)
    centre = Vector(target)
    detail = Vector(closeup or target)
    forward = shot.matrix_world.translation - centre
    heading = math.atan2(forward.y, forward.x)

    def around(point, distance, angle, height):
        return (point.x + distance * math.cos(heading + angle),
                point.y + distance * math.sin(heading + angle), height)

    views = {
        "wide": (around(centre, radius, 0, centre.z + radius * 0.35), centre, 35),
        "eye_level": (around(centre, radius * 0.7, 0, max(centre.z * 0.5, 0.05)), centre, 50),
        "orbit_45": (around(centre, radius * 0.7, math.pi / 4, centre.z + radius * 0.2), centre, 50),
        "closeup_material": (around(detail, radius * 0.3, 0.25, detail.z + radius * 0.04), detail, 85),
    }
    start, end, current = scene.frame_start, scene.frame_end, scene.frame_current
    paths = []
    scene.frame_set((start + end) // 2)
    for name, (location, look_at, lens) in views.items():
        temporary = camera(f"PREVIEW_{name}", location, look_at, lens=lens, fstop=8)
        scene.camera = temporary
        paths.append(render_still(os.path.join(folder, f"{name}.png"), scale, samples))
        data = temporary.data
        bpy.data.objects.remove(temporary)
        bpy.data.cameras.remove(data)
    scene.camera = shot
    for name, frame in (("frame_start", start), ("frame_mid", (start + end) // 2), ("frame_end", end)):
        scene.frame_set(frame)
        paths.append(render_still(os.path.join(folder, f"{name}.png"), scale, samples))
    scene.frame_set(current)
    return paths
