"""Proyecta el ensamblaje real en una lámina SVG con cotas de referencia."""

import re
import sys
from pathlib import Path

import FreeCAD as App
import Part
import TechDraw

V = App.Vector


def proyeccion(forma: Part.Shape, direccion: App.Vector, origen: tuple, giro: int, escala: float) -> str:
    """Proyecta la silueta y elimina identificadores que se repiten entre vistas."""
    lineas = TechDraw.projectToSVG(forma, direccion)
    lineas = re.sub(r' id=\s*"[^"]+"', "", lineas)
    lineas = lineas.replace('stroke-width="1.0"', 'stroke-width="0.32"')
    x, y = origen
    return f'<g transform="translate({x} {y}) rotate({giro}) scale({escala})">{lineas}</g>'


def cota(x1: float, y1: float, x2: float, y2: float, texto: str, tx: float, ty: float) -> str:
    """Dibuja una cota lineal y su texto en coordenadas de la lámina."""
    return (
        f'<path class="cota" d="M{x1} {y1}L{x2} {y2}"/>'
        f'<text class="medida" x="{tx}" y="{ty}" text-anchor="middle">{texto}</text>'
    )


def main() -> None:
    """Crea una hoja A3 con vistas de planta, frontal y lateral derecho."""
    modelo, salida = map(Path, sys.argv[-2:])
    doc = App.openDocument(str(modelo.resolve()))
    grupos = ("base", "motores", "ruedas", "electronica", "carcasa", "tapa", "sensor", "fijacion")
    objetos = [o for grupo in grupos for o in doc.getObject(grupo).Group]
    montaje = Part.makeCompound([o.Shape for o in objetos])
    planta = proyeccion(montaje, V(0, 0, 1), (112, 120), 0, 0.79)
    perfil = proyeccion(montaje, V(0, -1, 0), (111, 271), 90, 0.57)
    frente = proyeccion(montaje, V(1, 0, 0), (324, 173), -90, 0.76)
    dimensiones = "\n".join(
        (
            cota(37, 45, 187, 45, "190", 112, 42),
            cota(263.2, 185, 384.8, 185, "160", 324, 182),
            cota(256.4, 201, 391.6, 201, "178", 324, 198),
            cota(213, 74.2, 213, 173, "130", 215, 72),
            cota(92.19, 280, 129.81, 280, "Ø66", 111, 277),
        )
    )
    contenido = f"""<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">
  <title>Bravo Rover G11. Ensamblaje y cotas principales.</title>
  <defs>
    <marker id="flecha" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse">
      <path d="M0 0L6 3L0 6Z" fill="#227188"/>
    </marker>
    <style>
      text {{ font-family: "DejaVu Sans", sans-serif; fill: #142835 }}
      .leyenda {{ font-size: 4px; fill: #485d6b }}
      .seccion {{ font-size: 4px; font-weight: bold; letter-spacing: 0.6px }}
      .medida {{ font-size: 4.2px; font-weight: bold; fill: #227188 }}
      .cota {{ fill: none; stroke: #227188; stroke-width: .27; marker-start: url(#flecha); marker-end: url(#flecha) }}
      .guia {{ fill: none; stroke: #6ea3af; stroke-width: .20; stroke-dasharray: 2 1.1 }}
    </style>
  </defs>
  <rect x="0" y="0" width="420" height="297" fill="#fff"/>
  <rect x="8" y="8" width="404" height="281" fill="none" stroke="#bccbd1" stroke-width=".28"/>
  <rect x="19" y="18" width="2.5" height="16" fill="#df651d"/>
  <text x="27" y="25" font-size="8" font-weight="bold">Bravo Rover G11</text>
  <text x="27" y="33" class="leyenda">Ensamblaje diferencial · revisión mecánica A · cotas en mm</text>
  <text x="383" y="25" class="seccion" text-anchor="end">01 / 01</text>
  <text x="19" y="55" class="seccion">PLANTA</text>
  <text x="248" y="55" class="seccion">FRONTAL</text>
  <text x="19" y="201" class="seccion">LATERAL DERECHO</text>
  {planta}
  {frente}
  {perfil}
  <path class="guia" d="M37 45V98M187 45V98M263.2 157V185M384.8 157V185M256.4 155V201M391.6 155V201
    M213 74.2H397M213 173H397M92.19 252.2V280M129.81 252.2V280"/>
  <text class="leyenda" x="216" y="69">Plano óptico</text>
  {dimensiones}
  <path d="M247 221H400" stroke="#bccbd1" stroke-width=".3"/>
  <text class="seccion" x="248" y="232">REFERENCIAS DE MONTAJE</text>
  <text class="leyenda" x="248" y="244">Origen XY en el centro del eje motriz · Z = 0 en suelo</text>
  <text class="leyenda" x="248" y="253">Placa inferior 190 × 128 × 5 · tapa 189 × 127 × 4</text>
  <text class="leyenda" x="248" y="262">Eje motriz a 33 mm · neumático TPU 66 × 18</text>
  <text class="leyenda" x="248" y="271">Lámina de referencia · vistas escaladas por separado</text>
</svg>"""
    salida.write_text(contenido, encoding="utf-8")
    App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
