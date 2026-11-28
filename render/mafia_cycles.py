"""MAFIA explainer - cinematic CYCLES version (PBR textures + HDRIs from Poly Haven, CC0).
Run: ASSETS=assets blender -b -P mafia_cycles.py -- range 1 360   |   -- frame 200"""
import bpy, math, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
HDRI = bpy.utils.system_resource("DATAFILES") + "/studiolights/world/"
OUT = os.environ.get("OUT", os.getcwd())
RES = (int(os.environ.get("RX", 1920)), int(os.environ.get("RY", 1080)))
SAMPLES = int(os.environ.get("SAMPLES", 96))
ASSETS = os.environ.get("ASSETS", "")

# ---------------- materials ----------------
def pm(name, color, metal=0.0, rough=0.4, emit=None, estr=0.0, trans=0.0, coat=0.0,
       bump=None, bump_strength=0.15, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bump
        n.inputs["Detail"].default_value = 10
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_strength
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (*color, 1)
    return m

def put(o, m):
    o.data.materials.append(m); return o

def box(loc, dims, m, bevel=0.06, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = dims
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = rot
    md = o.modifiers.new("bev", 'BEVEL'); md.width = bevel; md.segments = 4; md.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth()
    return put(o, m)

def text(body, loc, size, m, rot=(math.pi / 2, 0, 0), extrude=0.04, bevel=0.012):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body; o.data.size = size; o.data.align_x = 'CENTER'
    o.data.extrude = extrude; o.data.bevel_depth = bevel; o.data.bevel_resolution = 3
    return put(o, m)

def tex_pbr(name, prefix, scale, tint, fallback):
    d, n, r = [f"{ASSETS}/{prefix}_{k}.jpg" for k in ("diff", "nor", "rough")]
    if not (ASSETS and os.path.exists(d)):
        print("fallback procedural material for", name); return fallback
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def img(path, cs):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path); t.image.colorspace_settings.name = cs
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.0
    nt.links.new(img(d, "sRGB").outputs["Color"], hs.inputs["Color"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    mx.inputs[7].default_value = (*tint, 1)
    nt.links.new(hs.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if os.path.exists(r): nt.links.new(img(r, "Non-Color").outputs["Color"], b.inputs["Roughness"])
    if os.path.exists(n):
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2
        nt.links.new(img(n, "Non-Color").outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = 0.4 if prefix == "leather" else 0.0
    return m

felt_fb    = pm("felt_fb", (0.02, 0.16, 0.07), rough=0.95, bump=900, bump_strength=0.35)
leather_fb = pm("leather_fb", (0.10, 0.025, 0.02), rough=0.35, coat=0.6, bump=60, bump_strength=0.25)
felt    = tex_pbr("felt", "felt", 8, (0.12, 0.75, 0.30), felt_fb)
leather = tex_pbr("leather", "leather", 24, (1.0, 0.16, 0.10), leather_fb)
floor_m= pm("floor", (0.01, 0.01, 0.015), metal=0.2, rough=0.12)
cardbody=pm("cardbody", (0.015, 0.015, 0.02), metal=0.7, rough=0.22, coat=1.0)
silver = pm("silver", (0.9, 0.9, 0.95), metal=1.0, rough=0.12)
gold   = pm("gold", (1.0, 0.72, 0.25), metal=1.0, rough=0.2, emit=(1.0, 0.6, 0.1), estr=0.4)
glass  = pm("glass", (0.8, 0.95, 1.0), rough=0.03, trans=1.0, ior=1.5)
def neon(name, c, s=9.0): return pm(name, c, rough=0.3, emit=c, estr=s)
red, green, blue, grey = neon("nred", (1, 0.05, 0.04)), neon("ngreen", (0.05, 1, 0.3)), neon("nblue", (0.1, 0.4, 1)), neon("ngrey", (0.8, 0.8, 0.9), 4)
white_t = pm("white_t", (1, 1, 1), rough=0.4, emit=(1, 1, 1), estr=1.2)
night_t_m = neon("nightt", (0.35, 0.55, 1.0), 6)
day_t_m = neon("dayt", (1.0, 0.7, 0.15), 6)

# ---------------- environment: table + floor ----------------
bpy.ops.mesh.primitive_cylinder_add(radius=12, depth=0.4, location=(0, 0, -0.2), vertices=128)
t = bpy.context.object; put(t, felt); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_torus_add(major_radius=12.05, minor_radius=0.45, location=(0, 0, 0.0),
                                 major_segments=128, minor_segments=24)
put(bpy.context.object, leather); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.42)); put(bpy.context.object, floor_m)

# ---------------- title ----------------
title = text("MAFIA", (0, 3, 6.6), 2.2, red, extrude=0.25, bevel=0.03)
sub = text("A social deduction party game", (0, 3, 5.35), 0.55, white_t)

# ---------------- role cards ----------------
roles = [(-5.4, "MAFIA", "Secretly kills\none player\nevery night", red),
         (-1.8, "DOCTOR", "Saves one\nplayer from\nthe Mafia", green),
         (1.8, "DETECTIVE", "Investigates\none player\nevery night", blue),
         (5.4, "CITIZEN", "No power:\nfind the Mafia\nby voting", grey)]
card_roots = {}
for x, name, desc, m in roles:
    before = set(bpy.data.objects)
    rz = (0, 0, 0)   # tilt is applied to the whole card root (below) so the content tilts with it
    box((x, 0, 1.95), (3.0, 0.2, 3.8), cardbody, 0.09, rz)
    box((x, 0.16, 1.95), (3.2, 0.1, 4.0), m, 0.1, rz)        # neon edge glow
    iy, iz = -0.28, 3.05
    if name == "MAFIA":
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.26, radius2=0.0, depth=1.4, location=(x, iy, iz + 0.25))
        bpy.context.object.scale = (1, 0.3, 1); put(bpy.context.object, silver)
        box((x, iy, iz - 0.5), (0.85, 0.12, 0.12), m, 0.03); box((x, iy, iz - 0.85), (0.14, 0.14, 0.5), gold, 0.03)
    elif name == "DOCTOR":
        box((x, iy, iz), (0.95, 0.22, 0.3), m, 0.06); box((x, iy, iz), (0.3, 0.22, 0.95), m, 0.06)
    elif name == "DETECTIVE":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.08, location=(x, iy, iz + 0.2),
                                         rotation=(math.pi / 2, 0, 0), major_segments=48); put(bpy.context.object, gold)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.04, location=(x, iy, iz + 0.2), rotation=(math.pi / 2, 0, 0))
        put(bpy.context.object, glass)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.7, location=(x + 0.45, iy, iz - 0.4), rotation=(0, math.radians(-45), 0))
        put(bpy.context.object, silver)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.3, location=(x, iy, iz + 0.45), segments=48, ring_count=24)
        put(bpy.context.object, silver); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cone_add(radius1=0.5, radius2=0.2, depth=0.9, location=(x, iy, iz - 0.2), vertices=64)
        put(bpy.context.object, silver); bpy.ops.object.shade_smooth()
    text(name, (x, -0.16, 1.2), 0.42, m)
    text(desc, (x, -0.16, 0.65), 0.2, white_t)
    root = bpy.data.objects.new("root_" + name, None); scene.collection.objects.link(root); root.location = (x, 0, 0)
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before - {root}:
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    card_roots[name] = (root, x)

# ---------------- rules text on the table ----------------
night_t = text("NIGHT: everyone sleeps. The Mafia secretly picks a victim.", (0, -3.7, 0.03), 0.42, night_t_m, rot=(0, 0, 0))
day_t = text("DAY: everyone wakes, discusses, and votes one player out.", (0, -4.6, 0.03), 0.42, day_t_m, rot=(0, 0, 0))
goal_t = text("GOAL: Citizens win when all Mafia are out.\nMafia win when they equal the Citizens.", (0, -5.9, 0.03), 0.38, white_t, rot=(0, 0, 0))

# ---------------- moon / sun ----------------
moon_m = pm("moon", (0.9, 0.9, 0.85), rough=0.9, emit=(1, 0.97, 0.85), estr=3.0, bump=7, bump_strength=0.8)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.8, location=(9, 14, 10), segments=64, ring_count=32)
moon = bpy.context.object; put(moon, moon_m); bpy.ops.object.shade_smooth()

# ---------------- lights ----------------
bpy.ops.object.empty_add(location=(0, 0, 1.5)); aim = bpy.context.object
def light(kind, loc, energy, color, size=2.0, track=True, name="L"):
    bpy.ops.object.light_add(type=kind, location=loc)
    l = bpy.context.object; l.name = name
    l.data.energy = energy; l.data.color = color; l.data.use_shadow = True
    if kind in ('AREA',): l.data.size = size
    if kind in ('POINT', 'SPOT'): l.data.shadow_soft_size = size
    if track:
        c = l.constraints.new('TRACK_TO'); c.target = aim; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return l
key = light('SPOT', (0, -7, 15), 9000, (0.75, 0.82, 1.0), size=2.5, name="key")
key.data.spot_size = math.radians(75); key.data.spot_blend = 0.5
light('AREA', (-9, 7, 6), 2500, (1, 0.15, 0.1), 6, name="rim_red")
light('AREA', (9, 7, 6), 2500, (0.15, 0.4, 1), 6, name="rim_blue")
fl = light('AREA', (0, -12, 4), 900, (1, 1, 1), 10, name="fill"); fl.data.specular_factor = 0.0; fl.visible_glossy = False
bpy.ops.object.light_add(type='SUN', location=(0, 0, 20)); sun = bpy.context.object
sun.data.energy = 0.0; sun.data.color = (1, 0.85, 0.6); sun.rotation_euler = (math.radians(50), 0, math.radians(-30))

# ---------------- fog volume (god rays) ----------------
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 6)); fog = bpy.context.object; fog.scale = (45, 45, 14)
fm = bpy.data.materials.new("fog"); fm.use_nodes = True; nt = fm.node_tree
for n in list(nt.nodes):
    if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.012
vol.inputs["Anisotropy"].default_value = 0.35
nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)
fog.display_type = 'WIRE'
if os.environ.get('FOG','1')=='0': fog.hide_render = True

# ---------------- world (HDRI night -> day) ----------------
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True; wt = w.node_tree
for n in list(wt.nodes): wt.nodes.remove(n)
def env(file, strength, loc):
    custom = f"{ASSETS}/{file}" if ASSETS else ""
    path = custom if custom and os.path.exists(custom) else HDRI + ("night.exr" if "night" in file else "sunrise.exr")
    print("HDRI", file, "->", path)
    e = wt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(path); e.location = loc
    b = wt.nodes.new("ShaderNodeBackground"); b.inputs["Strength"].default_value = strength
    wt.links.new(e.outputs["Color"], b.inputs["Color"]); return b
bn, bd = env("hdri_night.hdr", 0.5, (-600, 200)), env("hdri_day.hdr", 1.0, (-600, -200))
mix = wt.nodes.new("ShaderNodeMixShader"); mix.inputs["Fac"].default_value = 0.0
out = wt.nodes.new("ShaderNodeOutputWorld")
wt.links.new(bn.outputs[0], mix.inputs[1]); wt.links.new(bd.outputs[0], mix.inputs[2]); wt.links.new(mix.outputs[0], out.inputs[0])

# ---------------- camera ----------------
bpy.ops.object.camera_add(location=(0, -21, 9)); cam = bpy.context.object
cam.data.lens = 40; scene.camera = cam
bpy.ops.object.empty_add(location=(0, 0, 2.6)); tgt = bpy.context.object
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 7.0

# ================= ANIMATION =================
F_END = 360
scene.render.fps = 24; scene.frame_start, scene.frame_end = 1, F_END

def ease_back(ob):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BACK'; kp.easing = 'EASE_OUT'

def pop(obj, f0, f1):
    obj.scale = (0.001,) * 3; obj.keyframe_insert('scale', frame=f0 - 1)
    obj.scale = (1, 1, 1); obj.keyframe_insert('scale', frame=f1); ease_back(obj)

pop(title, 6, 32); pop(sub, 26, 44)

for i, (name, (root, x)) in enumerate(card_roots.items()):
    f0 = 52 + i * 18
    root.location = (x, 0, -6); root.rotation_euler = (0, 0, math.radians(540))
    root.keyframe_insert('location', frame=f0 - 1); root.keyframe_insert('rotation_euler', frame=f0 - 1)
    root.location = (x, 0, 0); root.rotation_euler = (0, 0, math.radians(-x * 1.2))
    root.keyframe_insert('location', frame=f0 + 26); root.keyframe_insert('rotation_euler', frame=f0 + 26)
    ease_back(root)
    f, k = f0 + 26, 0
    while f + 40 <= F_END:
        f += 40; k += 1
        root.location = (x, 0, 0.28 if k % 2 else 0); root.keyframe_insert('location', frame=f)
        fc = [c for c in root.animation_data.action.fcurves if c.data_path == 'location' and c.array_index == 2][0]
        fc.keyframe_points[-1].interpolation = 'SINE'

def cam_key(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f)
    tgt.location = tl; tgt.keyframe_insert('location', frame=f)
cam_key(1, (0, -38, 18), (0, 0, 3)); cam_key(70, (0, -24, 10), (0, 0, 3.4)); cam_key(140, (0, -21, 9), (0, 0, 2.6))
for j, (name, (root, x)) in enumerate(card_roots.items()): cam_key(158 + j * 24, (x * 0.7, -12, 4.8), (x, 0, 2.3))
cam_key(262, (0, -14, 7.5), (0, -2.5, 1.2)); cam_key(300, (0, -15, 7.5), (0, -3.5, 1.2)); cam_key(360, (0, -21, 9), (0, 0, 2.6))
for fc in cam.animation_data.action.fcurves:                       # subtle handheld shake
    if fc.data_path == 'location':
        md = fc.modifiers.new('NOISE'); md.scale = 45; md.strength = 0.1; md.phase = fc.array_index * 17

pop(night_t, 266, 282); pop(day_t, 296, 312); pop(goal_t, 322, 338)

# night -> day: HDRI blend, sun light, moon -> sun
mix.inputs["Fac"].default_value = 0.0; mix.inputs["Fac"].keyframe_insert('default_value', frame=288)
mix.inputs["Fac"].default_value = 1.0; mix.inputs["Fac"].keyframe_insert('default_value', frame=318)
sun.data.energy = 0.0; sun.data.keyframe_insert('energy', frame=288)
sun.data.energy = 3.5; sun.data.keyframe_insert('energy', frame=318)
mb = moon_m.node_tree.nodes["Principled BSDF"]
mb.inputs["Emission Color"].default_value = (1, 0.97, 0.85, 1); mb.inputs["Emission Color"].keyframe_insert('default_value', frame=288)
mb.inputs["Emission Color"].default_value = (1, 0.55, 0.08, 1); mb.inputs["Emission Color"].keyframe_insert('default_value', frame=318)
moon.location = (9, 14, 10); moon.keyframe_insert('location', frame=288)
moon.location = (4, 14, 14); moon.keyframe_insert('location', frame=318)

title.scale = (1, 1, 1); title.keyframe_insert('scale', frame=335)
title.scale = (1.12,) * 3; title.keyframe_insert('scale', frame=348)
title.scale = (1, 1, 1); title.keyframe_insert('scale', frame=360)

# ---------------- render settings (Cycles) ----------------
r = scene.render; r.engine = 'CYCLES'
r.resolution_x, r.resolution_y = RES; r.resolution_percentage = 100
cy = scene.cycles; cy.device = 'CPU'; cy.samples = SAMPLES
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
cy.max_bounces = 8; cy.glossy_bounces = 6; cy.transmission_bounces = 8; cy.volume_bounces = 2
cy.volume_step_rate = 2.0; cy.volume_max_steps = 128
cy.use_denoising = os.environ.get("DENOISE", "1") == "1"
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception as e: print("denoiser:", e)
r.use_motion_blur = True; r.motion_blur_shutter = 0.3
for vt, lk in (('AgX', 'Punchy'), ('Filmic', 'Medium High Contrast'), ('AgX', 'None')):
    try:
        scene.view_settings.view_transform = vt; scene.view_settings.look = lk; break
    except Exception: continue
scene.use_nodes = True; ct = scene.node_tree
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new("CompositorNodeRLayers"); gl = ct.nodes.new("CompositorNodeGlare")
gl.glare_type = 'FOG_GLOW'; gl.quality = 'HIGH'; gl.threshold = 1.2; gl.size = 7; gl.mix = -0.5
co = ct.nodes.new("CompositorNodeComposite")
ct.links.new(rl.outputs["Image"], gl.inputs["Image"]); ct.links.new(gl.outputs["Image"], co.inputs["Image"])
r.image_settings.file_format = 'PNG'

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
os.makedirs(OUT + "/frames", exist_ok=True)
if args and args[0] == 'frame':
    scene.frame_set(int(args[1])); r.filepath = f"{OUT}/test_{args[1]}.png"; bpy.ops.render.render(write_still=True)
elif args and args[0] == 'range':
    scene.frame_start, scene.frame_end = int(args[1]), int(args[2]); r.filepath = OUT + "/frames/f_"
    bpy.ops.render.render(animation=True)
print("DONE")
