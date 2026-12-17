"""Escena 3D estática del caso base primario (tesis v3, §5.1.0) a partir de layout_caso_base.json.

Misma fuente que el plano 2D (plano_caso_base.py): cada zona, equipo y tanque sale del JSON,
así que plano y escena no pueden divergir. No modela la operación (la simulación SimPy v4
corresponde a otro diseño); es una maqueta de distribución en planta.

Uso:  python3 blender_planta_caso_base.py layout_caso_base.json out/  [--samples 32]
Salidas: render_caso_base_planta.png (vista superior ortográfica, a escala),
         render_caso_base_3_4.png (vista general 3/4), escena_caso_base.blend
Convención: x del plano = X de Blender (este), y del plano (sur, hacia abajo) = -Y.
"""
import json
import math
import os
import sys

import bpy

ZONE_COL = {
    "fruit": ("#FEF3C7", "#B45309"), "pulp": ("#FFEDD5", "#C2410C"), "wine": ("#EDE9FE", "#6D28D9"),
    "vinegar": ("#FDE8D8", "#9A3412"), "crown": ("#DCFCE7", "#15803D"), "flour": ("#FEF9C3", "#A16207"),
    "enzyme": ("#E0F2FE", "#0369A1"), "util": ("#E2E8F0", "#334155"), "store": ("#F1F5F9", "#475569"),
    "compost": ("#ECFCCB", "#4D7C0F"), "neutral": ("#F8FAFC", "#64748B"), "lpg": ("#FEE2E2", "#B91C1C"),
    "water": ("#CFFAFE", "#0E7490"),
}
# zonas bajo cubierta (nave); el resto es patio abierto
COVERED = {"Z1", "Z2", "Z3", "Z4", "Z6", "Z7", "Z8", "Z9", "Z11"}


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (a,)          # sRGB → lineal


_mats = {}


def mat(name, color, metal=0.0, rough=0.5, alpha=1.0):
    key = (name, color, metal, rough, alpha)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hex_rgba(color) if isinstance(color, str) else color
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = hex_rgba(color, alpha) if isinstance(color, str) else color
    _mats[key] = m
    return m


def cube(name, x, y, w, h, z0, dz, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w / 2, -(y + h / 2), z0 + dz / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (w, h, dz)
    o.data.materials.append(m)
    return o


def cyl(name, cx, cy, d, z0, dz, m, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=d / 2, depth=dz, location=(cx, -cy, z0 + dz / 2))
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def cone(name, cx, cy, d, z0, dz, m):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=d / 2, radius2=d * 0.06, depth=dz, location=(cx, -cy, z0 + dz / 2))
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def build(spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L = spec["lot"]
    W, H = L["w"], L["h"]
    inox = mat("inox", "#C9CED6", metal=1.0, rough=0.28)
    concrete = mat("concreto", "#BDBDB5", rough=0.9)
    asphalt = mat("via", "#5B5F66", rough=0.95)
    grass = mat("pasto", "#7FA35B", rough=1.0)
    marking = mat("demarcacion", "#F5F5F0", rough=0.8)
    # terreno y losa
    cube("terreno", -12, -10, W + 24, H + 20, -0.06, 0.05, grass)
    cube("losa", 0, 0, W, H, -0.02, 0.02, concrete)
    for i, r in enumerate(L["roads"]):
        cube(f"via_{i}", -12, r["y"], W + 24, r["h"], 0.0, 0.03, asphalt)
        for k in range(int((W + 20) // 6)):
            cube(f"via_{i}_m{k}", -10 + 6 * k, r["y"] + r["h"] / 2 - 0.06, 3, 0.12, 0.03, 0.005, marking)
    zmap = {z["id"]: z for z in spec["zones"]}
    for z in spec["zones"]:
        fill, edge = ZONE_COL[z["color"]]
        cube(f"piso_{z['id']}", z["x"] + 0.1, z["y"] + 0.1, z["w"] - 0.2, z["h"] - 0.2, 0.0, 0.04, mat("piso_" + z["color"], fill, rough=0.8))
        wall_h = 1.2 if z["id"] in COVERED else 0.35
        wm = mat("muro_" + z["color"], edge, rough=0.7)
        t = 0.18
        for (x, y, w, h) in ((z["x"], z["y"], z["w"], t), (z["x"], z["y"] + z["h"] - t, z["w"], t),
                             (z["x"], z["y"], t, z["h"]), (z["x"] + z["w"] - t, z["y"], t, z["h"])):
            cube(f"muro_{z['id']}", x, y, w, h, 0.0, wall_h, wm)
        if z["id"] in COVERED:                       # columnas de la cubierta (cubierta omitida para ver dentro)
            for cx in (z["x"] + 0.2, z["x"] + z["w"] - 0.4):
                for cy in (z["y"] + 0.2, z["y"] + z["h"] - 0.4):
                    cube(f"col_{z['id']}", cx, cy, 0.2, 0.2, 0.0, 4.0, mat("acero", "#6B7280", metal=0.6, rough=0.5))
    liq = {"wine": "#7A1F3D", "vinegar": "#B7791F", "pulp": "#F2B33D", "peel": "#C9D96B", "must": "#E8C25A",
           "water": "#4FA3C7", "enzyme": "#9FD3E6", "lpg": "#E5E7EB"}
    for e in spec["equipment"]:
        fill, edge = ZONE_COL[zmap[e["zone"]]["color"]]
        k = e["kind"]
        if k == "tank":
            m = mat("tanque_glp", "#F3F4F6", rough=0.4) if e.get("liquid") == "lpg" else inox
            hc = e["H"]
            legs = 0.35 if e["V"] <= 20 else 0.0
            if e.get("tag") == "efluente" or e.get("liquid") == "water" and e["V"] >= 20:
                m = mat("concreto_tanque", "#9CA3AF", rough=0.8)
            cyl(e["id"], e["cx"], e["cy"], e["D"], legs, hc, m)
            cone(e["id"] + "_techo", e["cx"], e["cy"], e["D"], legs + hc, max(0.15, 0.18 * e["D"]), m)
            if legs:
                for a in range(3):
                    ang = a * 2 * math.pi / 3
                    lx, ly = e["cx"] + 0.38 * e["D"] * math.cos(ang), e["cy"] + 0.38 * e["D"] * math.sin(ang)
                    cyl(e["id"] + "_pata", lx, ly, 0.08, 0.0, legs, inox, verts=8)
            if e.get("liquid") in liq:              # banda de color del contenido
                cyl(e["id"] + "_banda", e["cx"], e["cy"], e["D"] * 1.01, legs + hc * 0.55, 0.12, mat("liq_" + e["liquid"], liq[e["liquid"]], rough=0.4))
        elif k == "pallet":
            cube(e["id"] + "_estiba", e["x"], e["y"], e["w"], e["h"], 0.0, 0.14, mat("madera", "#A47148", rough=0.9))
            cube(e["id"] + "_carga", e["x"] + 0.05, e["y"] + 0.05, e["w"] - 0.1, e["h"] - 0.1, 0.14, max(0.2, e.get("alto", 1.2) - 0.14),
                 mat("carga_" + e["zone"], edge, rough=0.7))
        elif k == "pile":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(e["x"] + e["w"] / 2, -(e["y"] + e["h"] / 2), 0))
            o = bpy.context.object
            o.name = e["id"]
            o.scale = (e["w"] / 2, e["h"] / 2, max(0.6, e.get("alto", 1.0)))
            o.data.materials.append(mat("pila_" + e["zone"], "#6B8E23" if e["zone"] != "Z5" else "#4F7A28", rough=1.0))
            bpy.ops.object.shade_smooth()
        elif k == "wetland":
            cube(e["id"], e["x"], e["y"], e["w"], e["h"], 0.0, 0.25, mat("humedal_borde", "#6B7280", rough=0.9))
            cube(e["id"] + "_agua", e["x"] + 0.3, e["y"] + 0.3, e["w"] - 0.6, e["h"] - 0.6, 0.0, 0.27, mat("humedal", "#3F7F5F", rough=0.6))
            for i in range(int(e["w"] // 1.2)):
                for j in range(int(e["h"] // 1.2)):
                    cyl(f"junco_{i}_{j}", e["x"] + 0.8 + 1.2 * i, e["y"] + 0.8 + 1.2 * j, 0.25, 0.27, 0.7, mat("junco", "#4D7C0F", rough=1.0), verts=6)
        elif k == "stall":                          # puestos de parqueo: solo demarcación
            for xx in (e["x"], e["x"] + e["w"] - 0.08):
                cube(e["id"] + "_linea", xx, e["y"], 0.08, e["h"], 0.04, 0.01, marking)
        elif k == "room":
            cube(e["id"], e["x"], e["y"], e["w"], e["h"], 0.0, e.get("alto", 2.8), mat("cuarto", "#F8FAFC", rough=0.7))
        else:                                       # box: equipo
            is_assumed = e["src"] == "S"
            m = inox if e.get("tag") not in ("bascula_piso", "bascula") and not is_assumed else mat("eq_" + e["zone"], edge, rough=0.6)
            if e.get("tag") in ("bascula_piso", "bascula"):
                m = mat("bascula", "#4B5563", metal=0.5, rough=0.5)
            cube(e["id"], e["x"], e["y"], e["w"], e["h"], 0.0, max(0.1, e.get("alto", 1.0)), m)
    return W, H


def lights_world():
    world = bpy.data.worlds.new("cielo")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1)
    bg.inputs["Strength"].default_value = 0.6
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
    sun = bpy.context.object
    sun.name = "sol"
    sun.data.energy = 2.6
    sun.data.angle = math.radians(12)
    sun.rotation_euler = (math.radians(38), math.radians(-18), math.radians(30))


def camera(name, loc, rot, ortho=None, lens=35):
    bpy.ops.object.camera_add(location=loc, rotation=rot)
    c = bpy.context.object
    c.name = name
    if ortho:
        c.data.type = "ORTHO"
        c.data.ortho_scale = ortho
    else:
        c.data.lens = lens
    c.data.clip_end = 500
    return c


def render(path, cam, res, samples):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError:                            # sin denoiser compilado
        sc.cycles.use_denoising = False
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[1:]
    src, outdir = args[0], args[1]
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 32
    spec = json.load(open(src, encoding="utf-8"))
    os.makedirs(outdir, exist_ok=True)
    W, H = build(spec)
    lights_world()
    top = camera("cam_planta", (W / 2, -H / 2, 80), (0, 0, 0), ortho=W * 1.04)
    iso = camera("cam_3_4", (W / 2 - 42, -H / 2 - 72, 58), (0, 0, 0), lens=35)
    bpy.ops.object.empty_add(location=(W / 2 + 2, -H / 2 + 2, 0))
    tgt = bpy.context.object
    tc = iso.constraints.new("TRACK_TO")
    tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    sun = bpy.data.objects["sol"]
    sun.rotation_euler = (math.radians(12), math.radians(-6), math.radians(30))   # casi cenital: sombras cortas en planta
    render(os.path.join(os.path.abspath(outdir), "render_caso_base_planta.png"), top, (2400, int(2400 * (H + 2) / (W * 1.04))), samples)
    sun.rotation_euler = (math.radians(38), math.radians(-18), math.radians(30))
    render(os.path.join(os.path.abspath(outdir), "render_caso_base_3_4.png"), iso, (2400, 1500), samples)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(outdir), "escena_caso_base.blend"))


if __name__ == "__main__":
    main()
