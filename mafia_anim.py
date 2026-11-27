"""Mafia (party game) explainer scene -- run: blender -b -P mafia_scene.py"""
import bpy, math, sys

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, color, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit > 0:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m

def assign(o, m):
    o.data.materials.append(m)
    return o

def text(body, loc, size, m, rot=(math.pi/2, 0, 0), extrude=0.03):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = 'CENTER'
    o.data.extrude = extrude
    assign(o, m)
    return o

# materials
table_m = mat("table", (0.05, 0.12, 0.07), 0.8)
card_m  = mat("card", (0.12, 0.12, 0.15), 0.4)
white   = mat("white", (0.95, 0.95, 0.95), 0.4)
red     = mat("red", (0.9, 0.08, 0.08), 0.3, 1.5)
green   = mat("green", (0.1, 0.8, 0.3), 0.3, 1.5)
blue    = mat("blue", (0.15, 0.45, 1.0), 0.3, 1.5)
gray    = mat("gray", (0.7, 0.7, 0.75), 0.4, 0.6)
gold    = mat("gold", (1.0, 0.75, 0.2), 0.3, 1.5)
moon_m  = mat("moon", (1.0, 0.97, 0.85), 0.5, 6.0)

# table
bpy.ops.mesh.primitive_cylinder_add(radius=12, depth=0.4, location=(0, 0, -0.2))
assign(bpy.context.object, table_m)

# title
title = text("MAFIA", (0, 3, 6.6), 2.0, red, extrude=0.15)
sub = text("A social deduction party game", (0, 3, 5.4), 0.55, white)

# role cards
roles = [
    (-5.4, "MAFIA",     "Secretly kills\none player\nevery night",   red),
    (-1.8, "DOCTOR",    "Saves one\nplayer from\nthe Mafia",         green),
    ( 1.8, "DETECTIVE", "Investigates\none player\nevery night",     blue),
    ( 5.4, "CITIZEN",   "No power:\nfind the Mafia\nby voting",      gray),
]
card_roots = {}
for x, name, desc, m in roles:
    _before = set(bpy.data.objects)
    bpy.ops.mesh.primitive_cube_add(location=(x, 0, 1.9))
    c = bpy.context.object
    c.scale = (1.5, 0.1, 1.9)
    c.rotation_euler = (0, 0, math.radians(-x * 1.2))
    assign(c, card_m)
    # bevel frame glow
    bpy.ops.mesh.primitive_cube_add(location=(x, 0.12, 1.9))
    fr = bpy.context.object
    fr.scale = (1.58, 0.03, 1.98)
    fr.rotation_euler = c.rotation_euler
    assign(fr, m)
    iy = -0.25
    iz = 2.95
    if name == "MAFIA":      # dagger
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.28, radius2=0.0, depth=1.3,
                                        location=(x, iy, iz + 0.2))
        assign(bpy.context.object, white)
        bpy.ops.mesh.primitive_cube_add(location=(x, iy, iz - 0.55)); g = bpy.context.object
        g.scale = (0.4, 0.07, 0.07); assign(g, m)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.45, location=(x, iy, iz - 0.85))
        assign(bpy.context.object, m)
    elif name == "DOCTOR":   # cross
        for s in [(0.9, 0.2, 0.28), (0.28, 0.2, 0.9)]:
            bpy.ops.mesh.primitive_cube_add(location=(x, iy, iz)); o = bpy.context.object
            o.scale = (s[0] / 2, s[1] / 2, s[2] / 2); assign(o, m)
    elif name == "DETECTIVE":  # magnifier
        bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.09,
                                         location=(x, iy, iz + 0.2), rotation=(math.pi/2, 0, 0))
        assign(bpy.context.object, m)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.7,
                                            location=(x + 0.45, iy, iz - 0.4),
                                            rotation=(0, math.radians(-45), 0))
        assign(bpy.context.object, white)
    else:                    # citizen figure
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x, iy, iz + 0.45)); assign(bpy.context.object, m)
        bpy.ops.mesh.primitive_cone_add(radius1=0.5, radius2=0.2, depth=0.9, location=(x, iy, iz - 0.2)); assign(bpy.context.object, m)
    text(name, (x, -0.2, 1.25), 0.42, m)
    text(desc, (x, -0.2, 0.75), 0.2, white)
    root = bpy.data.objects.new('root_' + name, None); scene.collection.objects.link(root); root.location = (x, 0, 0)
    bpy.context.view_layer.update()
    for _o in set(bpy.data.objects) - _before - {root}:
        _o.parent = root; _o.matrix_parent_inverse = root.matrix_world.inverted()
    card_roots[name] = (root, x)

# flat rules text on the table
night_t = text("NIGHT: everyone sleeps. The Mafia secretly picks a victim.", (0, -3.7, 0.02), 0.42, mat("night", (0.4, 0.6, 1.0), 0.3, 1.0), rot=(0, 0, 0))
day_t = text("DAY: everyone wakes, discusses, and votes one player out.", (0, -4.6, 0.02), 0.42, gold, rot=(0, 0, 0))
goal_t = text("GOAL: Citizens win when all Mafia are out.\nMafia win when they equal the Citizens.", (0, -5.9, 0.02), 0.38, white, rot=(0, 0, 0))

# moon
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6, location=(9, 14, 10)); moon = bpy.context.object; assign(moon, moon_m)

# lights
def light(kind, loc, energy, color=(1, 1, 1), size=4):
    bpy.ops.object.light_add(type=kind, location=loc)
    l = bpy.context.object
    l.data.energy = energy; l.data.color = color
    if kind == 'AREA': l.data.size = size
    return l
light('AREA', (0, -8, 12), 900, (0.8, 0.85, 1.0), 14)
light('POINT', (-5.4, -3, 4), 250, (1, 0.2, 0.2))
light('POINT', (-1.8, -3, 4), 200, (0.2, 1, 0.4))
light('POINT', (1.8, -3, 4), 250, (0.3, 0.5, 1))

# world
w = bpy.data.worlds.new("w"); scene.world = w
w.use_nodes = False; w.color = (0.01, 0.015, 0.05)

# camera
bpy.ops.object.camera_add(location=(0, -21, 9)); cam = bpy.context.object
cam.data.lens = 34
bpy.ops.object.empty_add(location=(0, 0, 2.6)); tgt = bpy.context.object
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt
tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
scene.camera = cam


# ================= ANIMATION =================
import sys
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F_END = 360
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, F_END

def pop(obj, f0, f1=None):
    """scale from 0 to 1 with a springy overshoot"""
    f1 = f1 or f0 + 14
    obj.scale = (0.001, 0.001, 0.001); obj.keyframe_insert('scale', frame=f0 - 1)
    obj.scale = (1, 1, 1); obj.keyframe_insert('scale', frame=f1)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BACK'; kp.easing = 'EASE_OUT'

def hidden_until(obj, f0):
    pop(obj, f0)

# title + subtitle
pop(title, 6, 30); pop(sub, 26, 42)

# cards emerge from under the table, spinning, then float gently
for i, (name, (root, x)) in enumerate(card_roots.items()):
    f0 = 52 + i * 18
    root.location = (x, 0, -6); root.rotation_euler = (0, 0, math.radians(540))
    root.keyframe_insert('location', frame=f0 - 1); root.keyframe_insert('rotation_euler', frame=f0 - 1)
    root.location = (x, 0, 0); root.rotation_euler = (0, 0, 0)
    root.keyframe_insert('location', frame=f0 + 26); root.keyframe_insert('rotation_euler', frame=f0 + 26)
    for fc in root.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BACK'; kp.easing = 'EASE_OUT'
    # idle float
    f = f0 + 26
    k = 0
    while f + 40 <= F_END:
        f += 40; k += 1
        root.location = (x, 0, 0.28 if k % 2 else 0); root.keyframe_insert('location', frame=f)
        fc = [c for c in root.animation_data.action.fcurves if c.data_path == 'location' and c.array_index == 2][0]
        fc.keyframe_points[-1].interpolation = 'SINE'

# camera journey
def cam_key(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f)
    tgt.location = tl; tgt.keyframe_insert('location', frame=f)
cam_key(1,   (0, -38, 18), (0, 0, 3))
cam_key(70,  (0, -24, 10), (0, 0, 3.4))
cam_key(140, (0, -21, 9),  (0, 0, 2.6))
for j, (name, (root, x)) in enumerate(card_roots.items()):
    cam_key(158 + j * 24, (x * 0.7, -11, 4.6), (x, 0, 2.3))
cam_key(262, (0, -14, 7.5), (0, -2.5, 1.2))
cam_key(300, (0, -15, 7.5), (0, -3.5, 1.2))
cam_key(360, (0, -21, 9), (0, 0, 2.6))
for ob in (cam, tgt):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'

# rules text reveal
pop(night_t, 266, 282); pop(day_t, 296, 312); pop(goal_t, 322, 338)

# night -> day transition
w.color = (0.01, 0.015, 0.05); w.keyframe_insert('color', frame=290)
w.color = (0.45, 0.65, 0.95); w.keyframe_insert('color', frame=315)
moon_m.diffuse_color = (1.0, 0.97, 0.85, 1); moon_m.keyframe_insert('diffuse_color', frame=290)
moon_m.diffuse_color = (1.0, 0.65, 0.1, 1);  moon_m.keyframe_insert('diffuse_color', frame=315)
moon.location = (9, 14, 10); moon.keyframe_insert('location', frame=290)
moon.location = (4, 14, 14); moon.keyframe_insert('location', frame=315)

# title pulse at the end
title.scale = (1, 1, 1); title.keyframe_insert('scale', frame=335)
title.scale = (1.12, 1.12, 1.12); title.keyframe_insert('scale', frame=348)
title.scale = (1, 1, 1); title.keyframe_insert('scale', frame=360)

# render settings (Workbench = fast on 1 CPU)
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False
scene.display.render_aa = '5'
scene.render.resolution_x = 1280; scene.render.resolution_y = 720
scene.render.image_settings.file_format = 'PNG'
import os; os.makedirs('/home/claude/mafia/frames', exist_ok=True)
scene.render.filepath = "/home/claude/mafia/frames/f_"
bpy.ops.wm.save_as_mainfile(filepath="/home/claude/mafia/mafia_animation.blend")

if len(args) == 1:                      # test a single frame
    scene.frame_set(int(args[0])); scene.render.filepath = f"/home/claude/mafia/test_{args[0]}.png"
    bpy.ops.render.render(write_still=True)
else:
    a, b = (int(args[0]), int(args[1])) if len(args) == 2 else (1, F_END)
    scene.frame_start, scene.frame_end = a, b
    bpy.ops.render.render(animation=True)
print("DONE")
