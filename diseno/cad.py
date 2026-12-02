"""Construye el rover G11 en FreeCAD y exporta las mallas exactas para Blender."""

import itertools
import json
import math
import sys
import tomllib
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

V = App.Vector
Z = V(0, 0, 1)
Y = V(0, 1, 0)
RAIZ = Path(__file__).resolve().parents[1]
COLORES = {
    "grafito": (0.18, 0.21, 0.24),
    "naranja": (0.89, 0.30, 0.08),
    "aluminio": (0.66, 0.70, 0.73),
    "acero": (0.38, 0.42, 0.45),
    "goma": (0.095, 0.10, 0.11),
    "verde": (0.10, 0.38, 0.26),
    "morado": (0.22, 0.15, 0.39),
    "azul": (0.12, 0.21, 0.38),
    "negro": (0.08, 0.09, 0.10),
    "lente": (0.11, 0.24, 0.25),
    "laton": (0.69, 0.54, 0.24),
    "rojo": (0.60, 0.055, 0.025),
    "blanco": (0.82, 0.84, 0.80),
}
MATERIALES = {"ASA": 0.00107, "PETG": 0.00127, "TPU": 0.00120, "Aluminio 5052": 0.00268}
PILARES = [(x, y) for x in (-77, 77) for y in (-49, 49)]
PI = [(x, y) for x in (4, 62) for y in (-34.5, 14.5)]
LIDAR = [(28, y) for y in (-28, 28)] + [(-42, y) for y in (-20, 20)]
RODILLO = [(-77 + 7 * math.cos(i * math.tau / 3), 7 * math.sin(i * math.tau / 3)) for i in range(3)]


def caja(largo: float, ancho: float, alto: float, x: float, y: float, z: float) -> Part.Shape:
    """Caja centrada en XY y apoyada en Z, en milímetros."""
    return Part.makeBox(largo, ancho, alto, V(x - largo / 2, y - ancho / 2, z))


def redondeada(largo: float, ancho: float, alto: float, radio: float, x: float, y: float, z: float) -> Part.Shape:
    """Redondea solo los cantos verticales de una caja."""
    forma = caja(largo, ancho, alto, x, y, z)
    verticales = [e for e in forma.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > alto * 0.99]
    return forma.makeFillet(radio, verticales)


def cilindro(radio: float, alto: float, x: float, y: float, z: float, eje: App.Vector = Z) -> Part.Shape:
    """Cilindro definido por el centro de su cara inicial y su eje."""
    return Part.makeCylinder(radio, alto, V(x, y, z), eje)


def agujeros(puntos: list[tuple[float, float]], radio: float, z: float, altura: float) -> list[Part.Shape]:
    """Herramientas de taladrado verticales."""
    return [cilindro(radio, altura, x, y, z) for x, y in puntos]


def cortar(base: Part.Shape, herramientas: list[Part.Shape]) -> Part.Shape:
    """Aplica todos los cortes en una sola operación de OpenCascade."""
    return base.cut(herramientas).removeSplitter()


def intervalo(forma: Part.Shape) -> list[float]:
    """Devuelve los límites cartesianos en milímetros."""
    b = forma.BoundBox
    return [b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax]


class Montaje:
    """Mantiene el documento nativo, los grupos de ensamblaje y el registro de piezas."""

    def __init__(self) -> None:
        """Crea el documento y sus grupos de piezas."""
        self.doc = App.newDocument("Bravo_Rover_G11")
        self.doc.Label = "Bravo Rover G11 · revisión mecánica A"
        self.grupos = {}
        for codigo, etiqueta in (
            ("base", "01 · Plataforma inferior"),
            ("motores", "02 · Tracción diferencial"),
            ("ruedas", "03 · Ruedas y apoyo pasivo"),
            ("electronica", "04 · Electrónica y alimentación"),
            ("carcasa", "05 · Carcasa ventilada"),
            ("tapa", "06 · Tapa de servicio"),
            ("sensor", "07 · RPLIDAR A1M8"),
            ("fijacion", "08 · Tornillería"),
        ):
            grupo = self.doc.addObject("App::DocumentObjectGroup", codigo)
            grupo.Label = etiqueta
            self.grupos[codigo] = grupo
        self.piezas = []
        self.cotas = self.doc.addObject("Spreadsheet::Sheet", "Cotas")
        self.cotas.Label = "Cotas de tapas · mm"
        self.cotas.setColumnWidth("A", 220)
        self.cotas.setColumnWidth("B", 85)
        for i, (alias, etiqueta, valor) in enumerate(
            (
                ("ChasisL", "Largo de la base", 190),
                ("ChasisA", "Ancho de la base", 128),
                ("BaseE", "Espesor de la base", 5),
                ("BaseZ", "Cota inferior de base", 48),
                ("TapaL", "Largo de la tapa", 189),
                ("TapaA", "Ancho de la tapa", 127),
                ("TapaE", "Espesor de la tapa", 4),
                ("TapaZ", "Cota inferior de tapa", 84),
            ),
            start=1,
        ):
            self.cotas.set(f"A{i}", etiqueta)
            self.cotas.set(f"B{i}", str(valor))
            self.cotas.setAlias(f"B{i}", alias)

    def pieza(
        self,
        clave: str,
        titulo: str,
        grupo: str,
        color: str,
        forma: Part.Shape | None = None,
        *,
        material: str = "",
        masa: float | None = None,
        imprimir: bool = False,
        objeto: App.DocumentObject | None = None,
        detalle: bool = False,
    ) -> App.DocumentObject:
        """Registra una pieza manufacturada, comercial o de representación."""
        if objeto is None:
            objeto = self.doc.addObject("Part::Feature", clave)
            objeto.Shape = forma
        objeto.Label = titulo
        objeto.addProperty("App::PropertyString", "Material", "G11").Material = material
        if objeto.ViewObject is not None:
            objeto.ViewObject.ShapeColor = COLORES[color]
            objeto.ViewObject.DisplayMode = "Flat Lines"
            objeto.ViewObject.LineWidth = 1.0
        self.grupos[grupo].addObject(objeto)
        self.piezas.append(
            {
                "obj": objeto,
                "grupo": grupo,
                "color": color,
                "material": material,
                "masa": masa,
                "imprimir": imprimir,
                "detalle": detalle,
            }
        )
        return objeto

    def placa(self, clave: str, titulo: str, grupo: str, prefijo: str, color: str, utiles: list[Part.Shape]) -> None:
        """Crea cubo, redondeo y corte nativos con cotas editables."""
        plantilla = self.doc.addObject("Part::Box", clave + "Bruto")
        largo, ancho = ("ChasisL", "ChasisA") if prefijo == "Base" else ("TapaL", "TapaA")
        for propiedad, expresion in {
            "Length": f"Cotas.{largo}",
            "Width": f"Cotas.{ancho}",
            "Height": f"Cotas.{prefijo}E",
            "Placement.Base.x": f"-Cotas.{largo} / 2",
            "Placement.Base.y": f"-Cotas.{ancho} / 2",
            "Placement.Base.z": f"Cotas.{prefijo}Z",
        }.items():
            plantilla.setExpression(propiedad, expresion)
        redondeo = self.doc.addObject("Part::Fillet", clave + "Redondeo")
        redondeo.Base = plantilla
        redondeo.Edges = [(i, 14.0, 14.0) for i in (1, 3, 5, 7)]
        brocas = self.doc.addObject("Part::Feature", clave + "Taladros")
        brocas.Label = f"{titulo} · patrón de corte"
        brocas.Shape = Part.makeCompound(utiles)
        parte = self.doc.addObject("Part::Cut", clave)
        parte.Base, parte.Tool, parte.Refine = redondeo, brocas, True
        self.doc.recompute()
        for oculto in (plantilla, redondeo, brocas):
            if oculto.ViewObject is not None:
                oculto.ViewObject.Visibility = False
        self.pieza(clave, titulo, grupo, color, material="ASA", imprimir=True, objeto=parte)

    def exportar(self, directorio: Path) -> None:
        """Verifica el ensamblaje y exporta sólidos, datos de inspección y malla."""
        self.doc.recompute()
        formas = {p["obj"].Name: p["obj"].Shape for p in self.piezas}
        for nombre, forma in formas.items():
            if forma.isNull() or not forma.isValid() or not forma.Solids:
                raise ValueError(f"Sólido no válido: {nombre}")
        for p in self.piezas:
            forma = p["obj"].Shape
            masa = p["masa"]
            if masa is None:
                masa = forma.Volume * MATERIALES.get(p["material"], 0)
            p["obj"].addProperty("App::PropertyFloat", "MasaEstimadaG", "G11").MasaEstimadaG = masa
            p["masa"] = masa

        calibracion = verificar(formas, self.piezas)
        mallas = []
        for p in self.piezas:
            objeto = p["obj"]
            puntos, caras = objeto.Shape.tessellate(0.13)
            mallas.append(
                {
                    "id": objeto.Name,
                    "nombre": objeto.Label,
                    "grupo": p["grupo"],
                    "color": p["color"],
                    "vertices": [[round(v, 5) for v in punto] for punto in puntos],
                    "caras": caras,
                }
            )
        imp = directorio / "STL"
        imp.mkdir(exist_ok=True)
        for p in self.piezas:
            if p["imprimir"]:
                forma = p["obj"].Shape.copy()
                if p["obj"].Name.startswith(("Llanta", "Neumatico")):
                    forma.rotate(V(0, 0, 0), V(1, 0, 0), 90)
                forma.translate(V(-forma.BoundBox.Center.x, -forma.BoundBox.Center.y, -forma.BoundBox.ZMin))
                malla = MeshPart.meshFromShape(
                    Shape=forma, LinearDeflection=0.08, AngularDeflection=0.15, Relative=False
                )
                if not malla.isSolid():
                    raise ValueError(f"STL abierto: {p['obj'].Name}")
                malla.write(str(imp / f"{p['obj'].Name}.stl"))
        self.doc.recompute()
        if App.GuiUp:
            import FreeCADGui as Gui

            vista = Gui.activeDocument().activeView()
            vista.viewAxonometric()
            vista.fitAll()
            Gui.updateGui()
        self.doc.saveAs(str(directorio / "Bravo_Rover_G11.FCStd"))
        Part.export([p["obj"] for p in self.piezas], str(directorio / "Bravo_Rover_G11.step"))
        importado = Part.read(str(directorio / "Bravo_Rover_G11.step"))
        assert importado.isValid() and len(importado.Solids) == sum(len(f.Solids) for f in formas.values())
        (directorio / "inspeccion.json").write_text(
            json.dumps(calibracion, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (directorio / "mallas.json").write_text(
            json.dumps(mallas, separators=(",", ":"), ensure_ascii=False), encoding="utf-8"
        )
        print(json.dumps(calibracion, ensure_ascii=True))


def chasis(m: Montaje) -> None:
    """Modela placas ventiladas y envolvente de protección con accesos."""
    sujeciones_motor = [(x, y) for x in (-15, 15) for y in (-58, 58)]
    base_huecos = agujeros(PILARES + RODILLO + sujeciones_motor, 1.65, 46, 9)
    base_huecos += agujeros(PI, 1.35, 46, 9)
    base_huecos += [redondeada(16, 8, 8, 2, 20, 0, 46), redondeada(18, 9, 8, 2, -17, 0, 46)]
    base_huecos += [caja(11.5, 2.2, 8, -56, y, 46) for y in (-18.4, 18.4)]
    m.placa("PlacaInferior", "Placa inferior ventilada", "base", "Base", "grafito", base_huecos)

    for i, (x, y) in enumerate(PILARES, start=1):
        pilar = cilindro(3.1, 31, x, y, 53).cut(cilindro(1.48, 31, x, y, 53))
        m.pieza(f"Columna{i}", "Separador roscado M3 × 31", "base", "laton", pilar, masa=5)

    cuerpo = redondeada(188, 126, 31, 14, 0, 0, 53)
    interior = redondeada(182, 120, 33, 11, 0, 0, 52)
    aperturas = [interior, redondeada(8, 53, 15, 2, 94, -10.5, 61)]
    for lado in (-1, 1):
        for x in range(-65, 76, 8):
            ranura = redondeada(3, 10, 18, 1.1, x, lado * 62, 60)
            aperturas.append(ranura)
    aperturas += [
        redondeada(8, 42, 18, 2, -94, 0, 61),
        redondeada(8, 16, 10, 1.5, 94, 30, 62),
        redondeada(8, 14, 4, 1.25, 94, 30, 76),
    ]
    m.pieza(
        "Carcasa",
        "Marco superior ventilado",
        "carcasa",
        "naranja",
        cortar(cuerpo, aperturas),
        material="ASA",
        imprimir=True,
    )

    arriba = agujeros(PILARES, 1.65, 83, 7) + agujeros(PILARES, 3.05, 86.5, 2.5)
    arriba += agujeros(LIDAR, 1.65, 83, 7)
    arriba += [redondeada(10, 20, 6, 2, -24, 0, 83)]
    arriba += [redondeada(7, 2.8, 6, 1.0, x, y, 83) for x in (48, 58, 68) for y in range(-34, 20, 6)]
    m.placa("TapaSuperior", "Tapa superior de servicio", "tapa", "Tapa", "grafito", arriba)

    for i, (x, y) in enumerate(PILARES, start=1):
        hexagono = poligono(1.35, 6, x, y, 87.6)
        cabeza = cilindro(2.85, 1.3, x, y, 86.5).cut(hexagono.extrude(V(0, 0, 0.4)))
        m.pieza(f"CabezaTapa{i}", "Cabeza M3 empotrada", "fijacion", "acero", cabeza, masa=1, detalle=True)


def poligono(radio: float, lados: int, x: float, y: float, z: float) -> Part.Face:
    """Perfil regular horizontal, por ejemplo el interior de una cabeza Allen."""
    puntos = [
        V(x + radio * math.cos(i * math.tau / lados), y + radio * math.sin(i * math.tau / lados), z)
        for i in range(lados)
    ]
    return Part.Face(Part.makePolygon(puntos + puntos[:1]))


def traccion(m: Montaje) -> None:
    """Reproduce la envolvente del motor, el soporte, el cubo y la rueda personalizada."""
    contacto = 80
    for lado, nombre in ((1, "Izquierda"), (-1, "Derecha")):
        eje = Y * lado
        frontal = 69 * lado
        soporte = caja(38, 1.6, 29, 0, 69.8 * lado, 19).fuse(caja(42, 21.6, 1.6, 0, 59.8 * lado, 46.4))
        taladros = [cilindro(3.7, 3.5, 0, 68.5 * lado, 33, eje)]
        taladros += [cilindro(1.65, 3.5, 0, 68.5 * lado, z, eje) for z in (24.5, 41.5)]
        taladros += agujeros([(x, 58 * lado) for x in (-15, 15)], 1.65, 45, 4)
        m.pieza(
            "Soporte" + nombre,
            "Soporte doblado · " + nombre,
            "motores",
            "aluminio",
            cortar(soporte, taladros),
            material="Aluminio 5052",
        )
        caja_reductora = cilindro(12.5, 19, 0, frontal - 19 * lado, 33, eje)
        caja_reductora = cortar(caja_reductora, [cilindro(1.25, 6, 0, frontal, z, eje * -1) for z in (24.5, 41.5)])
        m.pieza("Reductora" + nombre, "Reductora 20,4:1 · " + nombre, "motores", "aluminio", caja_reductora, masa=41)
        m.pieza(
            "Motor" + nombre,
            "Motor DC 12 V · " + nombre,
            "motores",
            "acero",
            cilindro(12.2, 30.8, 0, frontal - 49.8 * lado, 33, eje),
            masa=47,
        )
        m.pieza(
            "Encoder" + nombre,
            "Tapón y encoder Hall · " + nombre,
            "motores",
            "negro",
            cilindro(12.5, 14.7, 0, frontal - 64.5 * lado, 33, eje),
            masa=8,
        )
        m.pieza(
            "Casquillo" + nombre,
            "Casquillo del eje · " + nombre,
            "motores",
            "laton",
            cilindro(3.5, 2.5, 0, frontal, 33, eje).cut(cilindro(2, 2.5, 0, frontal, 33, eje)),
            masa=1,
        )
        m.pieza(
            "Eje" + nombre,
            "Eje de salida Ø4 · " + nombre,
            "motores",
            "acero",
            cilindro(2, 12.5, 0, frontal, 33, eje),
            masa=1,
        )
        cubo_inicio = 73 * lado
        cubo = cilindro(9.5, 5, 0, cubo_inicio, 33, eje)
        taladros = [cilindro(2.05, 5, 0, cubo_inicio, 33, eje)]
        taladros += [
            cilindro(1.25, 5, x, cubo_inicio, z, eje) for x, z in ((6.35, 33), (-6.35, 33), (0, 26.65), (0, 39.35))
        ]
        m.pieza(
            "Cubo" + nombre, "Cubo de aluminio #1997 · " + nombre, "ruedas", "aluminio", cortar(cubo, taladros), masa=4
        )

        inicio = 71 * lado
        asiento = cilindro(26.65, 18, 0, inicio, 33, eje).cut(cilindro(22, 18, 0, inicio, 33, eje))
        rebordes = [
            cilindro(27.15, 1.5, 0, borde * lado, 33, eje).cut(cilindro(26.0, 1.5, 0, borde * lado, 33, eje))
            for borde in (71, 87.5)
        ]
        asiento = asiento.fuse(rebordes)
        disco = cilindro(22.5, 4.5, 0, 78 * lado, 33, eje)
        herramientas = [cilindro(2.4, 4.5, 0, 78 * lado, 33, eje)]
        herramientas += [
            cilindro(1.65, 4.5, x, 78 * lado, z, eje) for x, z in ((6.35, 33), (-6.35, 33), (0, 26.65), (0, 39.35))
        ]
        for i in range(6):
            a = (i + 0.5) * math.tau / 6
            herramientas.append(cilindro(5.15, 4.5, 15.4 * math.cos(a), 78 * lado, 33 + 15.4 * math.sin(a), eje))
        llanta = cortar(asiento.fuse(disco), herramientas)
        m.pieza(
            "Llanta" + nombre, "Llanta Ø53,3 · " + nombre, "ruedas", "grafito", llanta, material="PETG", imprimir=True
        )
        tornillos = [
            cilindro(2.6, 1.9, x, 82.5 * lado, z, eje) for x, z in ((6.35, 33), (-6.35, 33), (0, 26.65), (0, 39.35))
        ]
        m.pieza(
            "TornillosLlanta" + nombre,
            "Cabezas M3 de rueda · " + nombre,
            "ruedas",
            "acero",
            Part.makeCompound(tornillos),
            masa=4,
            detalle=True,
        )
        # Los rebordes capturan el TPU axialmente. El juego es radial y se prueba con una muestra impresa.
        goma = cilindro(33, 18, 0, (contacto - 9) * lado, 33, eje).cut(cilindro(26.8, 18, 0, inicio, 33, eje))
        goma = cortar(goma, [cilindro(27.30, 1.55, 0, borde * lado, 33, eje) for borde in (71, 87.45)])
        surcos = []
        for i in range(28):
            for banda in (-1, 1):
                surco = caja(2.8, 8.4, 2.3, 0, (contacto + banda * 4.9) * lado, 64.8)
                surco.rotate(V(0, contacto * lado, 65.7), Z, banda * lado * 26)
                surco.rotate(V(0, 0, 33), Y, (i + 0.15 * banda) * 360 / 28)
                surcos.append(surco)
        m.pieza(
            "Neumatico" + nombre,
            "Neumático TPU 66 × 18 · " + nombre,
            "ruedas",
            "goma",
            cortar(goma, surcos),
            material="TPU",
            imprimir=True,
        )


def rodillo(m: Montaje) -> None:
    """Coloca el contacto pasivo trasero a ras de las dos ruedas motrices."""
    separador = cilindro(16.9, 19, -77, 0, 29)
    separador = cortar(separador, agujeros(RODILLO, 1.65, 29, 19))
    m.pieza(
        "SeparadorRodillo",
        "Adaptador de altura del rodillo",
        "base",
        "grafito",
        separador,
        material="ASA",
        imprimir=True,
    )
    bola = Part.makeSphere(12.7, V(-77, 0, 12.7))
    cuerpo = cilindro(15, 6.2, -77, 0, 14).fuse(cilindro(17, 8.8, -77, 0, 20.2))
    cuerpo = cortar(cuerpo, [Part.makeSphere(12.95, V(-77, 0, 12.7)), *agujeros(RODILLO, 1.6, 24.7, 4.3)])
    # El adaptador repite los tres apoyos del plano del conjunto comercial.
    m.pieza("CopaRodillo", "Copa del apoyo pasivo Ø25,4", "ruedas", "negro", cuerpo, masa=13)
    m.pieza("BolaRodillo", "Bola de apoyo Ø25,4", "ruedas", "blanco", bola, masa=12)


def electronica(m: Montaje) -> None:
    """Coloca placas y conectores respetando los volúmenes de montaje."""
    guia_bateria = redondeada(76, 42, 7, 3, -50, 0, 53)
    hueco = redondeada(70, 34, 7, 2, -50, 0, 55)
    guia_bateria = cortar(guia_bateria, [hueco, *[caja(11.5, 2.2, 8, -56, y, 52.5) for y in (-18.4, 18.4)]])
    m.pieza(
        "BandejaBateria",
        "Bandeja y alojamiento de LiPo",
        "electronica",
        "grafito",
        guia_bateria,
        material="ASA",
        imprimir=True,
    )
    m.pieza(
        "Bateria",
        "LiPo 3S · envolvente 58 × 30 × 22",
        "electronica",
        "azul",
        redondeada(58, 30, 22, 3, -50, 0, 55),
        masa=74,
    )
    almohadillas = [caja(53, 1, 6, -50, y, 55) for y in (-15.85, 15.85)]
    almohadillas += [caja(4.5, 27, 6, x, 0, 55) for x in (-82, -18)]
    m.pieza(
        "AlmohadillasBateria",
        "Calces de espuma de la bandeja",
        "electronica",
        "goma",
        Part.makeCompound(almohadillas),
        masa=2,
    )
    cinta = caja(10, 38, 1, -56, 0, 77).fuse(caja(10, 1.2, 25, -56, 18.4, 52))
    cinta = cinta.fuse(caja(10, 1.2, 25, -56, -18.4, 52))
    m.pieza("CintaBateria", "Correa de retención", "electronica", "negro", cinta, masa=4)
    for i, (x, y) in enumerate(PI, start=1):
        separador = cilindro(2.8, 7, x, y, 53).cut(cilindro(1.23, 7, x, y, 53))
        m.pieza(f"SoportePi{i}", "Separador M2.5 × 7", "electronica", "laton", separador, masa=1)
    placa = redondeada(85, 56, 1.6, 3, 43, -10, 60)
    placa = cortar(placa, agujeros(PI, 1.4, 60, 1.6))
    m.pieza("RaspberryPi", "Raspberry Pi 5 · PCB con patrón 58 × 49", "electronica", "verde", placa, masa=33)
    for i, (y, ancho) in enumerate(((-27.5, 15.5), (-9.8, 14), (7.5, 14)), start=1):
        blindaje = redondeada(18, ancho, 13, 0.7, 75.5, y, 61.6)
        boca = caja(4, ancho - 2, 10, 84.5, y, 63.0)
        m.pieza(
            f"PuertoPi{i}",
            "Conector blindado orientado al frontal",
            "electronica",
            "aluminio",
            blindaje.cut(boca),
            detalle=True,
        )
    m.pieza("GPIO", "GPIO y cabecera de expansión", "electronica", "negro", caja(50, 5, 7, 32, 13, 61.6), detalle=True)
    frio = caja(28, 24, 2, 40, -10, 61.6)
    for x in range(28, 53, 3):
        frio = frio.fuse(caja(1.1, 24, 8, x, -10, 63.6))
    m.pieza("Disipador", "Disipador de perfil bajo", "electronica", "aluminio", frio, masa=16)
    base_esp = redondeada(52, 31, 4, 2, -45, 39, 53)
    base_esp = base_esp.cut(caja(39, 23, 4, -45, 39, 54))
    m.pieza("CunaESP32", "Cuna aislante para ESP32", "electronica", "grafito", base_esp, material="ASA", imprimir=True)
    esp = redondeada(48.26, 27.94, 1.6, 1.0, -45, 39, 57)
    m.pieza("ESP32", "ESP32-DevKitC V4 · PCB de referencia", "electronica", "negro", esp, masa=12)
    m.pieza("BlindajeESP32", "Blindaje RF", "electronica", "aluminio", caja(19, 18, 2.8, -51, 39, 58.6), detalle=True)
    for y in (28, 50):
        numero = "A" if y == 28 else "B"
        m.pieza(
            "PinesESP" + numero,
            "Cabecera ESP32",
            "electronica",
            "laton",
            Part.makeCompound([cilindro(0.44, 5, -67.5 + i * 2.54, y, 58.6) for i in range(18)]),
            detalle=True,
        )
    base_drv = redondeada(64, 21, 5, 2, -34, -34, 53)
    base_drv = cortar(base_drv, [caja(16, 13, 4, x, -34, 55) for x in (-53, -15)])
    m.pieza("CunaDriver", "Cuna doble para drivers", "electronica", "grafito", base_drv, material="ASA", imprimir=True)
    for i, x in enumerate((-53, -15), start=1):
        m.pieza(f"Driver{i}", "Portadora DRV8876", "electronica", "morado", caja(18, 16, 1.6, x, -34, 58), masa=3)
        m.pieza(f"ChipDriver{i}", "Puente H", "electronica", "negro", caja(5, 5, 1.8, x, -34, 59.6), detalle=True)
        for k in (-1, 1):
            m.pieza(
                f"Bornera{i}{'A' if k < 0 else 'B'}",
                "Terminal del driver",
                "electronica",
                "azul",
                caja(4, 13, 6, x + k * 6.5, -34, 59.6),
                detalle=True,
            )
    base_regulador = redondeada(24, 21, 4, 2, -5, 38, 53)
    m.pieza(
        "CunaRegulador",
        "Cuna aislante para el regulador",
        "electronica",
        "grafito",
        base_regulador,
        material="ASA",
        imprimir=True,
    )
    m.pieza(
        "Regulador",
        "Regulador DC/DC · volumen reservado",
        "electronica",
        "verde",
        redondeada(22, 18, 1.6, 1, -5, 38, 57),
        masa=7,
    )
    m.pieza("Bobina", "Inductor del regulador", "electronica", "negro", cilindro(4.5, 4.5, -7, 38, 58.6), detalle=True)
    m.pieza(
        "ConectorPotencia", "Pasamuros de alimentación", "carcasa", "negro", redondeada(5, 14, 8, 1, 93, 30, 63), masa=3
    )
    m.pieza("Estado", "Indicador de estado", "carcasa", "lente", redondeada(3.2, 12.5, 3.2, 1.3, 93, 30, 76.4), masa=2)


def lidar(m: Montaje) -> None:
    """Construye la carcasa A1M8 con el eje en el origen y plano óptico a 130 mm."""
    for i, (x, y) in enumerate(LIDAR, start=1):
        separador = cilindro(3.7, 21, x, y, 88).cut(cilindro(1.6, 21, x, y, 88))
        m.pieza(f"ElevadorLidar{i}", "Separador LiDAR M3 × 21", "sensor", "acero", separador, masa=4)
    esquinas = [
        (28, -34),
        (32, -31),
        (33, 31),
        (28, 34),
        (-41, 28),
        (-54, 18),
        (-61.6, 7),
        (-61.6, -7),
        (-54, -18),
        (-41, -28),
    ]
    perfil = Part.Face(Part.makePolygon([V(x, y, 109) for x, y in esquinas + esquinas[:1]]))
    soporte = perfil.extrude(V(0, 0, 5.5)).fuse(cilindro(35.02, 5.5, 0, 0, 109))
    m.pieza(
        "BaseLidar",
        "Placa A1M8 · patrón 56 / 40 × 70",
        "sensor",
        "negro",
        cortar(soporte, agujeros(LIDAR, 1.6, 109, 5.5)),
        masa=26,
    )
    bajo = redondeada(53, 56, 15, 6, -2, 0, 94)
    # Los cuatro postes rodean la electrónica. Esquinas se alivian para sus arandelas.
    bajo = cortar(bajo, agujeros(LIDAR, 4.0, 94, 15))
    m.pieza("ElectronicaLidar", "Carcasa inferior del escáner", "sensor", "negro", bajo, masa=48)
    m.pieza("MotorLidar", "Motor del anillo escáner Ø32", "sensor", "acero", cilindro(16, 21, -45.6, 0, 88), masa=28)
    m.pieza("AnilloBajo", "Anillo de rodadura inferior", "sensor", "acero", cilindro(34.85, 10.5, 0, 0, 114.5), masa=17)
    banda = cilindro(34.75, 10, 0, 0, 125)
    for i, (y, radio) in enumerate(((-7.0, 2.5), (7.0, 3.2)), 1):
        eje = V(1, 0, 0)
        banda = banda.cut(cilindro(radio, 7, 29, y, 130, eje))
        m.pieza(
            f"VentanaOptica{i}",
            "Ventana óptica del cabezal",
            "sensor",
            "lente",
            cilindro(radio - 0.1, 3.8, 29, y, 130, eje),
            masa=0.4,
            detalle=True,
        )
    m.pieza("BandaOptica", "Banda de barrido 360° · z130", "sensor", "negro", banda, masa=9)
    m.pieza("Corona", "Corona del cabezal giratorio", "sensor", "negro", cilindro(35.02, 4, 0, 0, 135), masa=17)
    m.pieza(
        "Medallon", "Tapa central del escáner", "sensor", "grafito", cilindro(15, 0.7, 0, 0, 139), masa=2, detalle=True
    )
    for i, (x, y) in enumerate(LIDAR, start=1):
        # Los conectores del conjunto quedan por debajo de la banda de barrido.
        m.pieza(
            f"ArandelaLidar{i}",
            "Arandela de cara LiDAR",
            "sensor",
            "aluminio",
            cilindro(2.8, 0.65, x, y, 114.5).cut(cilindro(1.6, 0.65, x, y, 114.5)),
            masa=0.6,
            detalle=True,
        )


def verificar(formas: dict, piezas: list[dict]) -> dict:
    """Mide límites, masa, centro de gravedad y cruces de sólidos críticos."""
    robot = tomllib.loads((RAIZ / "config" / "rover.toml").read_text(encoding="utf-8"))["robot"]
    assert abs(robot["radio_rueda"] * 1000 - 33) < 1e-8
    assert abs(robot["via"] * 1000 - 160) < 1e-8
    ancho = max(f.BoundBox.YMax for f in formas.values()) - min(f.BoundBox.YMin for f in formas.values())
    envolvente = max(math.hypot(v.Point.x, v.Point.y) for f in formas.values() for v in f.Vertexes)
    # También se cubren los máximos entre vértices en superficies cilíndricas.
    envolvente = max(envolvente, math.hypot(33, 89), math.hypot(95 - 14, 64 - 14) + 14)
    assert envolvente <= robot["radio_cuerpo"] * 1000
    terceros = [f for p in piezas if p["grupo"] != "sensor" for f in [p["obj"].Shape]]
    holgura = 130 - max(f.BoundBox.ZMax for f in terceros)
    assert holgura >= 10
    masa = sum(p["masa"] for p in piezas)
    momentos = V()
    for p in piezas:
        forma = p["obj"].Shape
        centro = sum((s.CenterOfMass * s.Volume for s in forma.Solids), start=V()) / forma.Volume
        momentos += centro * p["masa"]
    cog = momentos / masa
    assert -77 < cog.x < 0 and abs(cog.y) < (cog.x + 77) * 80 / 77, f"CG fuera del triángulo: {cog}"
    total_pares = 0
    candidatos = 0
    cruces = {}
    for (a, forma_a), (b, forma_b) in itertools.combinations(formas.items(), 2):
        total_pares += 1
        if not forma_a.BoundBox.intersect(forma_b.BoundBox):
            continue
        candidatos += 1
        volumen = forma_a.common(forma_b).Volume
        if volumen > 0.05:
            cruces[f"{a} / {b}"] = round(volumen, 6)
    assert not cruces, cruces
    return {
        "sistema": "mm · X hacia delante, Y a la izquierda, Z arriba",
        "solidos": sum(len(f.Solids) for f in formas.values()),
        "piezas": len(piezas),
        "ancho_total_mm": round(ancho, 3),
        "envolvente_radial_max_mm": round(envolvente, 3),
        "radio_rueda_mm": 33,
        "via_mm": 160,
        "plano_lidar_mm": 130,
        "holgura_vertical_al_barrido_mm": round(holgura, 3),
        "holgura_rueda_carcasa_mm": 71 - 63,
        "holgura_axial_soporte_llanta_mm": round(71 - 70.6, 2),
        "ajuste_radial_llanta_tpu_mm": round(26.8 - 26.65, 2),
        "masa_estimada_g": round(masa, 1),
        "centro_de_gravedad_mm": [round(c, 2) for c in cog],
        "pares_revisados": total_pares,
        "pares_interseccion_caja": candidatos,
        "interferencias_mayores_005_mm3": cruces,
        "geometria_mm": {n: [round(v, 3) for v in intervalo(f)] for n, f in formas.items()},
    }


def main() -> None:
    """Regenera artefactos en el directorio indicado."""
    destino = Path(sys.argv[-1]).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    if "--gui" in sys.argv:
        import FreeCADGui as Gui

        Gui.showMainWindow()
    montaje = Montaje()
    for construir in (chasis, traccion, rodillo, electronica, lidar):
        construir(montaje)
    montaje.exportar(destino)
    if not App.GuiUp:
        App.closeDocument(montaje.doc.Name)


if __name__ == "__main__":
    main()
