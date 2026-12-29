"""Models and renders Mitra, the ScamTrace elephant. An original character made for this project.

pip install bpy        (Blender as a Python package)
python art/mitra.py out hello stop ...        add --fast for a quick look
"""
import math
import sys

import bpy
from mathutils import Vector

FAST = "--fast" in sys.argv
OUT, *POSES = [a for a in sys.argv[1:] if not a.startswith("--")]


def material(name, color, rough=.6, sheen=0., sss=0., bump=0., scale=60, metal=0., coat=0., glass=False, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Sheen Roughness"].default_value = .4
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (.12, .07, .06)
        b.inputs["Subsurface Scale"].default_value = .6
    if glass:
        b.inputs["Transmission Weight"].default_value = 1
        b.inputs["IOR"].default_value = 1.12
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 1
    if bump:
        tex, coord, node = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeBump")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = scale, 6
        node.inputs["Strength"].default_value, node.inputs["Distance"].default_value = bump, .02
        links.new(coord.outputs["Object"], tex.inputs["Vector"])
        links.new(tex.outputs[0], node.inputs["Height"])
        links.new(node.outputs[0], b.inputs["Normal"])
    return m


def srgb(code):
    return tuple(((int(code[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4))


def ball(at, size, mat=None, turn=(0, 0, 0), detail=5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1, location=at, rotation=turn)
    o = bpy.context.object
    o.scale = size if hasattr(size, "__len__") else (size,) * 3
    if mat:
        o.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
    return o


def curve_points(points, n=40):
    """A smooth line through the given points (Catmull-Rom)."""
    p = [Vector(v) for v in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    result, parts = [], len(p) - 3
    for i in range(n + 1):
        t = i / n * parts
        k = min(int(t), parts - 1)
        t -= k
        a, b, c, d = p[k:k + 4]
        result.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return result


def tube(points, radii, mat=None, n=40):
    """Balls along a curve; merged later so limbs flow into the body like clay."""
    made = []
    for i, at in enumerate(curve_points(points, n)):
        t = i / n * (len(radii) - 1)
        k = min(int(t), len(radii) - 2)
        made.append(ball(at, radii[k] + (radii[k + 1] - radii[k]) * (t - k), mat, detail=3))
    return made


def merge(parts, mat, voxel=.022, smooth=10):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(mat)
    r = o.modifiers.new("remesh", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel * (1.6 if FAST else 1), True
    s = o.modifiers.new("smooth", "SMOOTH")
    s.factor, s.iterations = .5, smooth
    return o


def line(points, radius, mat, n=24):
    return merge(tube(points, [radius, radius], None, n), mat, voxel=radius * .35, smooth=3)


HOLD = {   # arm paths from shoulder to hand, for the left and right of the picture
    "down": lambda s: [(s * .58, -.12, 1.3), (s * .84, -.26, 1.0), (s * .86, -.34, .74)],
    "wave": lambda s: [(s * .56, -.12, 1.3), (s * 1.0, -.3, 1.32), (s * 1.3, -.42, 1.72)],
    "stop": lambda s: [(s * .54, -.2, 1.28), (s * .9, -.62, 1.22), (s * 1.0, -.98, 1.52)],
    "chin": lambda s: [(s * .58, -.14, 1.26), (s * .82, -.62, 1.08), (s * .5, -.96, 1.36)],
    "chest": lambda s: [(s * .58, -.14, 1.26), (s * .76, -.62, 1.02), (s * .36, -.9, 1.02)],
    "up": lambda s: [(s * .54, -.1, 1.32), (s * 1.0, -.2, 1.6), (s * 1.2, -.28, 2.0)],
}
TRUNK = {
    "curl": [(0, -.62, 2.0), (0, -1.02, 1.82), (.03, -1.16, 1.5), (.16, -1.26, 1.3), (.36, -1.36, 1.34), (.42, -1.4, 1.52)],
    "up": [(0, -.62, 1.98), (0, -1.04, 1.78), (.14, -1.24, 1.56), (.42, -1.36, 1.5), (.66, -1.4, 1.68), (.7, -1.36, 1.92)],
    "down": [(0, -.62, 2.0), (0, -1.0, 1.82), (0, -1.12, 1.48), (.02, -1.16, 1.2), (.1, -1.26, 1.06)],
}
#        left arm, right arm, trunk, eyes, brows, prop, head tilt
LOOK = {
    "hello": ("wave", "down", "curl", "open", "soft", None, .1),
    "look": ("chest", "stop", "down", "open", "up", "lens", -.08),
    "stop": ("chest", "stop", "down", "open", "firm", None, 0),
    "careful": ("chin", "chest", "curl", "open", "worry", None, .13),
    "calm": ("chest", "chest", "curl", "open", "soft", None, -.09),
    "cheer": ("up", "up", "up", "happy", "soft", None, .06),
}


def build(pose):
    left, right, trunk, eyes, brows, prop, tilt = LOOK[pose]
    skin = material("skin", srgb("86AEB6"), .62, sheen=.35, sss=.25, bump=.16, scale=45)
    blush = material("blush", srgb("EE9A8C"), .7, sheen=.3, sss=.3)
    nail = material("nail", srgb("F6E9DC"), .35, sss=.2, coat=.3)
    black = material("black", (.008, .01, .012), .06, coat=1)
    white = material("white", (1, 1, 1), .3, emit=(1, 1, 1))
    brow = material("brow", srgb("3E6169"), .7)
    wool = material("wool", srgb("F6A81C"), .85, sheen=.8, bump=.9, scale=38)

    # Body, legs and arms: one soft shape
    body = [ball((0, 0, .98), (.74, .64, .82)), ball((0, -.05, .72), (.78, .68, .6))]
    for s in (-1, 1):
        body += tube([(s * .37, -.04, .6), (s * .4, -.12, .34), (s * .41, -.18, .2)], [.35, .34, .33], n=10)
        body.append(ball((s * .41, -.24, .1), (.33, .37, .12)))
    body += tube(HOLD[left](-1), [.27, .235, .235], n=24) + tube(HOLD[right](1), [.27, .235, .235], n=24)
    merge(body, skin, smooth=14)
    for s, name in ((-1, left), (1, right)):
        hand, before = Vector(HOLD[name](s)[-1]), Vector(HOLD[name](s)[-2])
        if name in ("wave", "up", "stop"):     # open palm: a soft pad facing us
            ball(hand + Vector((0, -.2, .03)), (.135, .05, .135), blush)
        for k in (-1, 0, 1):
            along = (hand - before).normalized()
            side = along.cross(Vector((0, 1, 0))).normalized()
            ball(hand + along * .165 + side * k * .125 + Vector((0, -.08, 0)), (.05, .04, .05), nail)
        for k in (-1, 0, 1):
            ball((s * .41 + k * .17, -.56 + abs(k) * .05, .1), (.075, .05, .075), nail)

    # Head: everything here tilts together
    head = [ball((0, -.1, 2.12), (.86, .76, .75)), ball((0, -.16, 1.92), (.76, .66, .56)), ball((0, -.16, 2.5), (.56, .5, .38))]
    head += tube(TRUNK[trunk], [.36, .275, .225, .19, .165, .16], n=46)
    parts = [merge(head, skin, smooth=12)]
    for s in (-1, 1):
        ear = [ball((s * 1.14, .1, 2.26), (.6, .12, .62), turn=(0, 0, s * -.32)), ball((s * 1.08, .1, 1.86), (.42, .12, .4), turn=(0, 0, s * -.32)), ball((s * .74, .06, 2.16), (.3, .16, .38))]
        parts.append(merge(ear, skin, smooth=16))
        parts.append(merge([ball((s * 1.16, .0, 2.24), (.42, .07, .44), turn=(0, 0, s * -.32)), ball((s * 1.1, .0, 1.92), (.28, .07, .28), turn=(0, 0, s * -.32))], blush, smooth=14))
        x, y, z = s * .37, -.775, 2.2
        if eyes == "happy":
            parts.append(line([(x - .15, y - .02, z - .05), (x, y - .07, z + .1), (x + .15, y - .02 + .02, z - .05)], .042, black))
        else:
            big = 1.32 if prop == "lens" and s == 1 else 1      # what the magnifying glass does to an eye
            parts += [ball((x, y, z), (.132 * big, .1, .155 * big), black), ball((x - .045 * big, y - .097, z + .062 * big), .037 * big, white), ball((x + .048 * big, y - .09, z - .058 * big), .017 * big, white)]
        parts.append(ball((s * .56, -.66, 1.94), (.14, .05, .1), blush, turn=(0, 0, s * .55)))
        lift = {"soft": (.34, .27), "up": (.39, .34), "firm": (.21, .32), "worry": (.4, .23)}[brows]
        parts.append(line([(x - s * .13, y + .0, z + lift[0]), (x + s * .02, y + .02, z + (lift[0] + lift[1]) / 2 + .03), (x + s * .15, y + .08, z + lift[1])], .034, brow))
    if pose not in ("stop", "careful"):       # a smile beside the trunk
        parts.append(line([(-.2, -.86, 1.7), (-.34, -.82, 1.67), (-.47, -.75, 1.76)], .026, brow))
    for dx, h in ((-.09, .2), (0, .27), (.1, .19)):
        parts.append(line([(dx * .5, -.14, 2.84), (dx, -.16, 2.84 + h * .7), (dx * 2, -.24, 2.84 + h)], .03, brow))
    pivot = bpy.data.objects.new("pivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = (0, 0, 1.6)
    bpy.context.view_layer.update()
    for o in parts:
        o.parent, o.matrix_parent_inverse = pivot, pivot.matrix_world.inverted()
    pivot.rotation_euler = (.03, tilt, 0)

    # Scarf
    ring = [(.66 * math.cos(a), -.06 + .6 * math.sin(a), 1.5 + .035 * math.sin(a * 3)) for a in [i / 16 * math.tau for i in range(17)]]
    merge(tube(ring, [.15, .15], n=70), wool, smooth=6)
    merge(tube([(-.2, -.72, 1.46), (-.32, -.86, 1.2), (-.36, -.86, .9)], [.12, .15, .17], n=16), wool, smooth=6)
    merge([ball((-.2, -.7, 1.48), (.17, .13, .15)), ball((-.17, -.72, 1.45), (.13, .13, .13))], wool, smooth=5)

    if prop == "lens":
        rim, glass = material("rim", srgb("E9A21B"), .25, metal=.9), material("glass", (.93, 1, 1), .02, glass=True)
        handle = material("handle", srgb("06454A"), .35, coat=.6)
        at = Vector((.41, -1.3, 2.2))
        bpy.ops.mesh.primitive_torus_add(major_radius=.37, minor_radius=.05, major_segments=80, minor_segments=20, location=at, rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(rim)
        bpy.ops.object.shade_smooth()
        ball(at, (.35, .03, .35), glass)
        line([at + Vector((.2, .02, -.36)), Vector((.82, -1.22, 1.62)), Vector((1.0, -1.16, 1.36))], .062, handle)


def light(at, size, power, color, shadow=True):
    data = bpy.data.lights.new("light", "AREA")
    data.size, data.energy, data.color, data.use_shadow = size, power, color, shadow
    o = bpy.data.objects.new("light", data)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector((0, 0, 1.5)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def render(pose):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build(pose)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    bpy.context.object.is_shadow_catcher = True
    light((-3, -5, 7), 5, 640, (1, .93, .84))
    light((5, -4, 3), 5, 210, (.8, .93, 1))
    light((2.5, 4.5, 5), 3, 460, (1, .86, .6), shadow=False)
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.86, .94, .96, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .42
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(camera)
    camera.data.lens = 104
    camera.location = (0, -11.4, 2.5)
    camera.rotation_euler = (Vector((0, 0, 1.5)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.samples, c.use_denoising, c.max_bounces = (24 if FAST else 64), True, 6
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = (460, 460) if FAST else (900, 900)
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = f"{OUT}/{pose}.png"
    bpy.ops.render.render(write_still=True)


for name in POSES or LOOK:
    render(name)
