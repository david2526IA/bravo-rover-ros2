"""Compone y renderiza el rover y el taller a partir del CAD y de una trayectoria ROS."""

import json
import math
import sys
import tomllib
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

RAIZ = Path(__file__).resolve().parents[1]
MM = 0.001
COLORES = {
    "grafito": ((0.048, 0.059, 0.071), 0.0, 0.42),
    "naranja": ((0.65, 0.106, 0.020), 0.0, 0.37),
    "aluminio": ((0.54, 0.58, 0.61), 0.78, 0.30),
    "acero": ((0.26, 0.30, 0.33), 0.88, 0.28),
    "goma": ((0.023, 0.026, 0.029), 0.0, 0.61),
    "verde": ((0.027, 0.135, 0.087), 0.12, 0.38),
    "morado": ((0.126, 0.068, 0.194), 0.15, 0.44),
    "azul": ((0.038, 0.076, 0.20), 0.1, 0.37),
    "negro": ((0.024, 0.029, 0.034), 0.0, 0.36),
    "lente": ((0.023, 0.10, 0.12), 0.45, 0.17),
    "laton": ((0.55, 0.36, 0.135), 0.72, 0.29),
    "rojo": ((0.54, 0.021, 0.011), 0.03, 0.40),
    "blanco": ((0.83, 0.84, 0.79), 0.04, 0.47),
}
DESPIECE = {
    "base": (0, 0, 0),
    "motores": (0, 0, -0.018),
    "ruedas": (0, 0, -0.018),
    "electronica": (0.008, 0, 0.043),
    "carcasa": (0, 0, 0.102),
    "tapa": (0, 0, 0.135),
    "fijacion": (0, 0, 0.135),
    "sensor": (0, 0, 0.19),
}


def coleccion(escena: bpy.types.Scene, name: str) -> bpy.types.Collection:
    """Crea un grupo visible en el árbol de la escena."""
    grupo = bpy.data.collections.new(name)
    escena.collection.children.link(grupo)
    return grupo


def material(nombre: str, color: tuple, metal: float, rugosidad: float) -> bpy.types.Material:
    """Genera PBR con microtextura procedural a escala física."""
    mat = bpy.data.materials.new(nombre)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodos, enlaces = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodos.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rugosidad
    if nombre in ("grafito", "naranja", "goma", "aluminio", "Hormigón sellado", "Epoxi de taller", "Contrachapado"):
        coordenadas = nodos.new("ShaderNodeTexCoord")
        ruido = nodos.new("ShaderNodeTexNoise")
        ruido.inputs["Scale"].default_value = 3800 if nombre in COLORES else 320
        ruido.inputs["Detail"].default_value = 2.4
        enlaces.new(coordenadas.outputs["Object"], ruido.inputs["Vector"])
        relieve = nodos.new("ShaderNodeBump")
        relieve.inputs["Strength"].default_value = 0.17 if nombre in COLORES else 0.23
        relieve.inputs["Distance"].default_value = 0.00006 if nombre in COLORES else 0.0010
        if nombre in ("grafito", "naranja"):
            capas = nodos.new("ShaderNodeTexWave")
            capas.bands_direction = "Z"
            capas.inputs["Scale"].default_value = 3300
            mezcla = nodos.new("ShaderNodeMixRGB")
            mezcla.inputs[0].default_value = 0.24
            enlaces.new(coordenadas.outputs["Object"], capas.inputs["Vector"])
            enlaces.new(ruido.outputs["Fac"], mezcla.inputs[1])
            enlaces.new(capas.outputs["Fac"], mezcla.inputs[2])
            enlaces.new(mezcla.outputs[0], relieve.inputs["Height"])
        else:
            enlaces.new(ruido.outputs["Fac"], relieve.inputs["Height"])
        enlaces.new(relieve.outputs["Normal"], bsdf.inputs["Normal"])
    if nombre == "lente":
        bsdf.inputs["Coat Weight"].default_value = 0.4
    return mat


def mover_coleccion(obj: bpy.types.Object, grupo: bpy.types.Collection) -> None:
    """Pasa un objeto creado por un operador a su colección funcional."""
    for previa in list(obj.users_collection):
        previa.objects.unlink(obj)
    grupo.objects.link(obj)


def caja(
    grupo: bpy.types.Collection,
    nombre: str,
    xyz: tuple,
    escala: tuple,
    mat: bpy.types.Material,
    arista: float = 0.005,
) -> bpy.types.Object:
    """Añade una caja real a escala, con cantos para capturar reflejos."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    obj = bpy.context.object
    obj.name = nombre
    obj.dimensions = escala
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if arista:
        bisel = obj.modifiers.new("Aristas", "BEVEL")
        bisel.width = arista
        bisel.segments = 3
        obj.modifiers.new("Normales ponderadas", "WEIGHTED_NORMAL")
    mover_coleccion(obj, grupo)
    return obj


def texto(
    grupo: bpy.types.Collection,
    mensaje: str,
    posicion: tuple,
    medida: float,
    mat: bpy.types.Material,
    rotacion: tuple = (0, 0, 0),
    padre: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Coloca una serigrafía editable o una marca de suelo."""
    letra = bpy.data.curves.new(mensaje, "FONT")
    letra.body, letra.align_x, letra.align_y, letra.size = mensaje, "CENTER", "CENTER", medida
    objeto = bpy.data.objects.new(mensaje, letra)
    grupo.objects.link(objeto)
    objeto.parent, objeto.location, objeto.rotation_euler = padre, posicion, rotacion
    letra.materials.append(mat)
    return objeto


def vacio(grupo: bpy.types.Collection, nombre: str, xyz: tuple = (0, 0, 0)) -> bpy.types.Object:
    """Crea un pivote de montaje y animación."""
    pivote = bpy.data.objects.new(nombre, None)
    grupo.objects.link(pivote)
    pivote.location = xyz
    pivote.empty_display_type, pivote.empty_display_size = "PLAIN_AXES", 0.02
    return pivote


def malla_cad(pieza: dict, mat: bpy.types.Material) -> tuple[bpy.types.Mesh, Vector]:
    """Convierte una sola malla BREP, conserva escala y suelda costuras de teselado."""
    puntos = [Vector(v) * MM for v in pieza["vertices"]]
    centro = sum(puntos, start=Vector()) / len(puntos)
    mesh = bpy.data.meshes.new(pieza["id"])
    mesh.from_pydata([v - centro for v in puntos], [], pieza["caras"])
    mesh.validate()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0000005)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.35), verts=list(bm.verts), edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    for cara in mesh.polygons:
        # Las caras coplanares se renderizan con sus normales geométricas, sin interpolar a través de ranuras.
        cara.use_smooth = abs(cara.normal.z) < 0.995
    mesh.set_sharp_from_angle(angle=math.radians(36))
    return mesh, centro


def cable(
    grupo: bpy.types.Collection,
    nombre: str,
    puntos: list[tuple],
    mat: bpy.types.Material,
    padre: bpy.types.Object,
    radio: float = 0.001,
) -> None:
    """Representa un mazo de cable mediante una curva editable."""
    datos = bpy.data.curves.new(nombre, "CURVE")
    datos.dimensions, datos.bevel_depth, datos.bevel_resolution = "3D", radio, 3
    curva = datos.splines.new("BEZIER")
    curva.bezier_points.add(len(puntos) - 1)
    for control, punto in zip(curva.bezier_points, puntos, strict=True):
        control.co = punto
        control.handle_left_type = control.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(nombre, datos)
    grupo.objects.link(obj)
    obj.parent = padre
    datos.materials.append(mat)


def ensamblar(
    escena: bpy.types.Scene,
    piezas: list[dict],
    mallas: dict,
    mats: dict,
    explosion: bool = False,
) -> tuple[bpy.types.Object, dict]:
    """Instancia el mismo CAD agrupado por subsistemas y con pivotes de rueda."""
    grupos = {clave: coleccion(escena, clave.capitalize()) for clave in DESPIECE}
    base = vacio(grupos["base"], "Centro del eje · X delante · m")
    ruedas = {}
    for lado, y in (("Izquierda", 0.08), ("Derecha", -0.08)):
        ruedas[lado] = vacio(grupos["ruedas"], lado, (0, y, 0.033))
        ruedas[lado].parent = base
        if explosion:
            ruedas[lado].location.y += math.copysign(0.048, y)
            ruedas[lado].location.z -= 0.018
    for pieza in piezas:
        clave, grupo = pieza["id"], pieza["grupo"]
        malla, centro = mallas[clave]
        obj = bpy.data.objects.new(pieza["nombre"], malla)
        grupos[grupo].objects.link(obj)
        obj["FreeCAD"] = clave
        obj.parent, obj.location = base, centro
        for lado, rueda in ruedas.items():
            if (
                clave.endswith(lado)
                and (grupo == "ruedas" or clave.startswith("Eje"))
                and not (explosion and clave.startswith("Eje"))
            ):
                rueda_neutra = Vector((0, 0.08 if lado == "Izquierda" else -0.08, 0.033))
                obj.parent, obj.location = rueda, centro - rueda_neutra
                break
        else:
            if explosion:
                obj.location += Vector(DESPIECE[grupo])
    tapa = 0.135 if explosion else 0
    lidar = 0.19 if explosion else 0
    texto(
        grupos["tapa"], "BRAVO / G11", (0.065, 0.033, 0.08825 + tapa), 0.0105, mats["blanco"], (0, 0, math.pi / 2), base
    )
    texto(grupos["sensor"], "A1M8", (0, 0, 0.13975 + lidar), 0.010, mats["blanco"], (0, 0, math.pi / 2), base)
    for signo in (-1, 1):
        texto(
            grupos["carcasa"],
            "BRAVO ROVER",
            (0.039, signo * 0.06315, 0.081 + (0.102 if explosion else 0)),
            0.0038,
            mats["grafito"],
            (math.pi / 2, 0, math.pi if signo > 0 else 0),
            base,
        )
    if explosion:
        z = 0.043
        for lado, mat in ((-1, "negro"), (1, "rojo")):
            cable(
                grupos["electronica"],
                f"Alimentación {lado}",
                [
                    (-0.022, lado * 0.006, 0.075 + z),
                    (0.002, lado * 0.005, 0.075 + z),
                    (-0.002, -0.020 + lado * 0.003, 0.072 + z),
                    (-0.017, -0.032, 0.066 + z),
                ],
                mats[mat],
                base,
                0.0013,
            )
        cable(
            grupos["electronica"],
            "Mazo de señal",
            [
                (-0.024, 0.049, 0.065 + z),
                (0.013, 0.049, 0.067 + z),
                (0.027, 0.035, 0.066 + z),
                (0.042, 0.012, 0.068 + z),
            ],
            mats["negro"],
            base,
        )
        texto(grupos["electronica"], "3S  /  11.1 V", (-0.042, 0, 0.0771 + z), 0.0071, mats["blanco"], (0, 0, 0), base)
    return base, ruedas


def mirar(obj: bpy.types.Object, punto: tuple) -> None:
    """Orienta luz o cámara hacia un punto de la escena."""
    obj.rotation_euler = (Vector(punto) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camara(
    grupo: bpy.types.Collection,
    nombre: str,
    xyz: tuple,
    objetivo: tuple,
    focal: float,
    ortografica: float | None = None,
) -> bpy.types.Object:
    """Añade una cámara de producto, detalle o plano de planta."""
    datos = bpy.data.cameras.new(nombre)
    datos.lens, datos.clip_start, datos.clip_end = focal, 0.006, 70
    if ortografica:
        datos.type, datos.ortho_scale = "ORTHO", ortografica
    obj = bpy.data.objects.new(nombre, datos)
    grupo.objects.link(obj)
    obj.location = xyz
    mirar(obj, objetivo)
    return obj


def area(
    grupo: bpy.types.Collection,
    nombre: str,
    xyz: tuple,
    objetivo: tuple,
    potencia: float,
    size: float,
    color: tuple,
) -> None:
    """Añade una luz de área con una temperatura de color relativa."""
    datos = bpy.data.lights.new(nombre, "AREA")
    datos.energy, datos.size, datos.color = potencia, size, color
    obj = bpy.data.objects.new(nombre, datos)
    grupo.objects.link(obj)
    obj.location = xyz
    mirar(obj, objetivo)


def escena(nombre: str, fondo: tuple, muestras: int) -> bpy.types.Scene:
    """Crea una escena Cycles en metros y prepara la gestión de color."""
    actual = bpy.data.scenes.new(nombre)
    bpy.context.window.scene = actual
    actual.unit_settings.system = "METRIC"
    actual.render.engine, actual.cycles.samples = "CYCLES", muestras
    actual.cycles.use_denoising = True
    actual.cycles.adaptive_threshold = 0.014
    actual.render.resolution_x, actual.render.resolution_y, actual.render.resolution_percentage = 1920, 1080, 100
    actual.render.image_settings.file_format = "PNG"
    actual.view_settings.view_transform = "AgX"
    actual.view_settings.look = "AgX - Medium High Contrast"
    actual.world = bpy.data.worlds.new(nombre + " ambiente")
    actual.world.use_nodes = True
    bg = actual.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*fondo, 1)
    bg.inputs["Strength"].default_value = 0.32
    return actual


def estudio(actual: bpy.types.Scene, despejado: bool) -> None:
    """Ilumina el producto para lectura de material, detalle y mantenimiento."""
    fotografia = coleccion(actual, "Iluminación y cámaras")
    base = (0.11, 0.14, 0.175) if despejado else (0.045, 0.055, 0.076)
    suelo = material("Superficie del estudio", base, 0.12, 0.54)
    caja(fotografia, "Ciclorama", (0, 0, -0.023 if despejado else -0.005), (4.0, 4.0, 0.01), suelo, 0)
    objetivo = (0, 0, 0.157 if despejado else 0.066)
    xyz = (0.55, -0.66, 0.44) if despejado else (0.43, -0.50, 0.31)
    actual.camera = camara(
        fotografia, "Despiece" if despejado else "Portada", xyz, objetivo, 53, 0.78 if despejado else 0.37
    )
    actual.view_settings.exposure = -1.15
    camara(fotografia, "Lateral de servicio", (0.055, 0.61, 0.17), (0, 0, 0.067), 60, 0.32)
    area(fotografia, "Principal · cálida", (0.27, -0.3, 0.49), objetivo, 14, 0.38, (1.0, 0.90, 0.79))
    area(fotografia, "Relleno · neutro", (0.18, 0.47, 0.22), objetivo, 8, 0.31, (0.81, 0.92, 1.0))
    area(fotografia, "Recorte · frío", (-0.37, 0.17, 0.44), objetivo, 19, 0.30, (0.70, 0.83, 1.0))
    area(fotografia, "Suavizado frontal", (0.39, -0.16, 0.18), objetivo, 3, 0.20, (1.0, 0.94, 0.86))


def taller(actual: bpy.types.Scene, base: bpy.types.Object, ruedas: dict, resultado: dict) -> int:
    """Construye el escenario del ensayo y reproduce poses registradas."""
    mundo = coleccion(actual, "Taller 8 × 6 m · geometría del ensayo")
    config = tomllib.loads((RAIZ / "config" / "escenarios.toml").read_text(encoding="utf-8"))["taller"]
    epoxi = material("Epoxi de taller", (0.115, 0.13, 0.138), 0.08, 0.43)
    hormigon = material("Hormigón sellado", (0.43, 0.44, 0.41), 0.0, 0.75)
    madera = material("Contrachapado", (0.43, 0.267, 0.129), 0.01, 0.52)
    hierro = material("Acero de bancada", (0.084, 0.104, 0.121), 0.48, 0.41)
    cinta = material("Cinta de seguridad", (0.70, 0.39, 0.033), 0.03, 0.51)
    goma = material("Rodapié", (0.042, 0.051, 0.060), 0.05, 0.66)
    caja(mundo, "Solera 8 × 6", (4, 3, -0.05), (8, 6, 0.1), epoxi, 0)
    for x, y, largo, ancho in ((4, 0.025, 8, 0.05), (4, 5.975, 8, 0.05), (0.025, 3, 0.05, 5.9), (7.975, 3, 0.05, 5.9)):
        caja(mundo, "Muro del mapa", (x, y, 1.38), (largo, ancho, 2.76), hormigon, 0)
        caja(mundo, "Rodapié bajo", (x, y, 0.074), (largo, ancho, 0.148), goma, 0)
    for i, (x, y, largo, ancho) in enumerate(config["obstaculos"], start=1):
        cx, cy = x + largo / 2, y + ancho / 2
        alto = (0.83, 0.78, 0.89, 0.67)[i - 1]
        caja(mundo, f"Banco {i} · envolvente ocupada", (cx, cy, alto / 2), (largo, ancho, alto), hierro)
        caja(mundo, f"Tablero del banco {i}", (cx, cy, alto + 0.017), (largo, ancho, 0.034), madera)
        for dx in (-0.5, 0.5):
            for dy in (-0.5, 0.5):
                caja(
                    mundo,
                    f"Protección de esquina {i}",
                    (cx + dx * (largo - 0.08), cy + dy * (ancho - 0.08), 0.44),
                    (0.036, 0.04, 0.80),
                    goma,
                )
        for j in range(3 if largo > 1 else 2):
            bx = cx + (j - 0.5) * 0.19 - 0.12
            if abs(bx - cx) < largo / 2 - 0.075:
                caja(mundo, "Caja de consumibles", (bx, cy, alto + 0.109), (0.13, 0.18, 0.15), goma, 0.012)
        for dx in (-1, 1):
            caja(
                mundo,
                "Marca de seguridad",
                (cx + dx * (largo / 2 + 0.09), cy, 0.0011),
                (0.025, ancho + 0.19, 0.002),
                cinta,
                0,
            )
    for x in range(1, 8):
        caja(mundo, "Junta de pavimento", (float(x), 3, 0.0003), (0.003, 5.9, 0.0004), goma, 0)
    for i, (x, y, _) in enumerate(config["objetivos"], start=1):
        for dx in (-1, 1):
            caja(mundo, f"Límite de parada {i}", (x + dx * 0.16, y, 0.0015), (0.022, 0.31, 0.002), cinta, 0)
        texto(mundo, f"{i:02}", (x, y, 0.003), 0.091, cinta)
    foto = coleccion(actual, "Iluminación y cámaras")
    for x in (1.3, 3.9, 6.6):
        for y in (1.55, 4.41):
            area(foto, "Luminaria de taller", (x, y, 2.63), (x, y, 0), 165, 1.4, (0.93, 0.96, 1.0))
    actual.camera = camara(foto, "Seguimiento a escala", (0.35, -0.44, 0.158), (0.024, 0, 0.064), 49)
    actual.camera.parent = base
    camara(foto, "Planta del taller", (4.0, 3.0, 9.0), (4.0, 3.0, 0.0), 35, 10.8)
    actual.render.fps = 30
    traza = resultado["traza"]
    inicio = traza[0]["t_s"]
    anterior = traza[0]["real"]
    giro, recorrido = anterior[2], 0.0
    for muestra in traza:
        x, y, yaw = muestra["real"]
        delta = (yaw - anterior[2] + math.pi) % math.tau - math.pi
        giro += delta
        dx, dy = x - anterior[0], y - anterior[1]
        recorrido += dx * math.cos(yaw) + dy * math.sin(yaw)
        frame = round((muestra["t_s"] - inicio) * actual.render.fps) + 1
        base.location, base.rotation_euler.z = (x, y, 0), giro
        base.keyframe_insert("location", frame=frame)
        base.keyframe_insert("rotation_euler", frame=frame)
        for lado, signo in (("Izquierda", -1), ("Derecha", 1)):
            rueda = ruedas[lado]
            rueda.rotation_euler.y = (recorrido + signo * 0.08 * (giro - traza[0]["real"][2])) / 0.033
            rueda.keyframe_insert("rotation_euler", frame=frame)
        anterior = muestra["real"]
    for obj in (base, *ruedas.values()):
        accion = obj.animation_data.action
        for curva in accion.fcurves:
            for clave in curva.keyframe_points:
                clave.interpolation = "LINEAR"
    actual.frame_end = frame
    muestra_portada = min(
        (m for m in traza if m["fase"] == "objetivo_2"),
        key=lambda m: (m["real"][0] - 3.93) ** 2 + (m["real"][1] - 5.12) ** 2,
    )
    return round((muestra_portada["t_s"] - inicio) * actual.render.fps) + 1


def usar_gpu(escenas: list[bpy.types.Scene]) -> None:
    """Usa OptiX o CUDA si está disponible y conserva CPU como alternativa."""
    ajustes = bpy.context.preferences.addons["cycles"].preferences
    for tipo in ("OPTIX", "CUDA"):
        try:
            ajustes.compute_device_type = tipo
            ajustes.refresh_devices()
        except (RuntimeError, TypeError):
            continue
        if not any(d.type == tipo for d in ajustes.devices):
            continue
        for dispositivo in ajustes.devices:
            dispositivo.use = dispositivo.type == tipo
        for actual in escenas:
            actual.cycles.device = "GPU"
        return


def main() -> None:
    """Guarda el archivo editable con tres escenas y renderiza tres cámaras."""
    origen, traza, destino = map(Path, sys.argv[sys.argv.index("--") + 1 : sys.argv.index("--") + 4])
    destino.mkdir(parents=True, exist_ok=True)
    piezas = json.loads(origen.read_text(encoding="utf-8"))
    resultado = json.loads(traza.read_text(encoding="utf-8"))
    initial = bpy.context.scene
    mats = {n: material(n, *p) for n, p in COLORES.items()}
    mallas = {p["id"]: malla_cad(p, mats[p["color"]]) for p in piezas}
    portada = escena("01 · Rover montado", (0.36, 0.43, 0.52), 112)
    ensamblar(portada, piezas, mallas, mats)
    estudio(portada, False)
    despiece = escena("02 · Despiece de servicio", (0.49, 0.51, 0.54), 96)
    ensamblar(despiece, piezas, mallas, mats, explosion=True)
    estudio(despiece, True)
    mundo = escena("03 · Taller y trayectoria ROS 2", (0.39, 0.43, 0.47), 96)
    base, ruedas = ensamblar(mundo, piezas, mallas, mats)
    mundo.frame_set(taller(mundo, base, ruedas, resultado))
    mundo.view_settings.exposure = -0.45
    bpy.data.scenes.remove(initial)
    usar_gpu([portada, despiece, mundo])
    for actual in (portada, despiece, mundo):
        actual.render.filepath = "//"
    bpy.context.window.scene = portada
    for area_actual in bpy.context.screen.areas:
        if area_actual.type == "VIEW_3D":
            area_actual.spaces.active.region_3d.view_perspective = "CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str((destino / "Bravo_Rover_G11.blend").resolve()), compress=True)
    for actual, nombre in ((portada, "G11_Portada"), (despiece, "G11_Despiece"), (mundo, "G11_Taller")):
        bpy.context.window.scene = actual
        actual.render.filepath = str((destino / f"{nombre}.png").resolve())
        bpy.ops.render.render(write_still=True)
    mundo.camera = next(c for c in mundo.objects if c.name.startswith("Planta del taller"))
    mundo.render.filepath = str((destino / "G11_Planta.png").resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
