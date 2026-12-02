"""Compone un vídeo 1080p con el CAD y la telemetría registrada de G11."""

import argparse
import bisect
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ANCHO, ALTO, FPS = 1920, 1080, 30
FONDO = "#111c1e"
TINTA, SUAVE, VERDE, NARANJA = "#f4f4ed", "#b3c2bf", "#53ead0", "#ffc078"
CUADRANTE = (80, 182, 944, 830)
FUENTES = Path("/usr/share/fonts/truetype/dejavu")


def fuente(tamano: int, negrita: bool = False) -> ImageFont.FreeTypeFont:
    """Usa DejaVu Sans para conservar acentos y legibilidad."""
    nombre = "DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FUENTES / nombre), tamano)


def rgb(color: tuple[int, int, int] | str, foto: Image.Image) -> Image.Image:
    """Coloca una imagen de portada al tamaño exacto de salida."""
    fondo = Image.new("RGB", (ANCHO, ALTO), color)
    foto = foto.copy()
    foto.thumbnail((1105, 800))
    fondo.paste(foto, (735, (ALTO - foto.height) // 2))
    return fondo


class Segmento:
    """Crea el fondo fijo y superpone la trayectoria según el reloj de la misión."""

    def __init__(self, archivo: Path, etiqueta: str) -> None:
        """Lee la misión y construye su mapa final con cotas y objetivos."""
        self.datos = json.loads(archivo.read_text(encoding="utf-8"))
        self.traza = self.datos["traza"]
        self.instantes = [p["t_s"] for p in self.traza]
        self.fondo = Image.new("RGB", (ANCHO, ALTO), FONDO)
        d = ImageDraw.Draw(self.fondo)
        d.text((80, 57), "BRAVO ROVER  /  G11", font=fuente(25, True), fill=VERDE)
        d.text((75, 96), etiqueta, font=fuente(59, True), fill=TINTA)
        d.text((82, 1026), "ROS 2 JAZZY · SIMULACIÓN CINEMÁTICA 2D · MAPA FINAL", font=fuente(22), fill=SUAVE)
        x0, y0, x1, y1 = CUADRANTE
        self.dx, self.dy = (x1 - x0) / 8, (y1 - y0) / 6
        mapa = self.datos["mapa"]
        ancho = self.dx * 8 / len(mapa[0])
        alto = self.dy * 6 / len(mapa)
        for i, fila in enumerate(mapa):
            for j, valor in enumerate(fila):
                color = "#cdd9d0" if valor >= 65 else "#1a302f" if valor == 0 else "#233d3a"
                x, y = x0 + j * ancho, y1 - (i + 1) * alto
                d.rectangle((x, y, x + ancho, y + alto), fill=color)
        for x in range(9):
            u, _ = self.proyectar((x, 0))
            d.line((u, y0, u, y1), fill="#46605c")
            d.text((u, y1 + 16), str(x), font=fuente(16), fill=SUAVE, anchor="mt")
        for y in range(7):
            _, v = self.proyectar((0, y))
            d.line((x0, v, x1, v), fill="#46605c")
            d.text((x0 - 20, v), str(y), font=fuente(16), fill=SUAVE, anchor="mm")
        for i, obj in enumerate(self.datos["resultados"], 1):
            u, v = self.proyectar(obj["objetivo"])
            d.ellipse((u - 13, v - 13, u + 13, v + 13), "#153631", outline="#e6d9ac", width=2)
            d.text((u, v), str(i), font=fuente(15, True), fill=TINTA, anchor="mm")
        x = 1080
        d.text((x, 191), f"Semilla {self.datos['semilla']}", font=fuente(25), fill=SUAVE)
        objetivos = sum(r["exito"] for r in self.datos["resultados"])
        d.text((x, 245), f"{objetivos}/{len(self.datos['resultados'])}", font=fuente(96, True), fill=TINTA)
        d.text((x, 356), "Objetivos alcanzados", font=fuente(28), fill=SUAVE)
        d.text((x, 435), str(self.datos["contactos"]), font=fuente(78, True), fill=VERDE)
        d.text((x, 527), "Contactos", font=fuente(28), fill=SUAVE)
        valor = self.datos["metricas_mapa"]["f1"]
        d.text((x, 615), f"{valor:.2f}".replace(".", ","), font=fuente(76, True), fill=TINTA)
        d.text((x, 705), "F1 de paredes", font=fuente(28), fill=SUAVE)
        for xx, texto, color in ((84, "SLAM", VERDE), (251, "Simulador", NARANJA)):
            d.line((xx, 900, xx + 38, 900), fill=color, width=4)
            d.text((xx + 50, 900), texto, font=fuente(22), fill=SUAVE, anchor="lm")

    def proyectar(self, pose: tuple) -> tuple[float, float]:
        """Transforma una posición del simulador a coordenadas de imagen."""
        return CUADRANTE[0] + pose[0] * self.dx, CUADRANTE[3] - pose[1] * self.dy

    def cuadro(self, progreso: float) -> Image.Image:
        """Dibuja trayectoria real, estimación SLAM y reloj actual."""
        imagen = self.fondo.copy()
        d = ImageDraw.Draw(imagen)
        actual = self.instantes[0] + progreso * (self.instantes[-1] - self.instantes[0])
        i = max(0, bisect.bisect_right(self.instantes, actual) - 1)
        for clave, color in (("real", NARANJA), ("slam", VERDE)):
            trazo = [self.proyectar(p[clave]) for p in self.traza[: i + 1]]
            if len(trazo) > 1:
                d.line(trazo, fill=color, width=4, joint="curve")
            x, y = trazo[-1]
            d.ellipse((x - 6, y - 6, x + 6, y + 6), color)
        d.rectangle((80, 962, 1840, 967), fill="#354a48")
        d.rectangle((80, 962, 80 + 1760 * progreso, 967), fill=VERDE)
        fase = self.traza[i]["fase"]
        etiqueta = "Levantamiento guiado" if fase == "levantamiento" else f"Nav2 · objetivo {fase.split('_')[1]}"
        d.text((1080, 813), etiqueta, font=fuente(27, True), fill=TINTA)
        segundos = str(round(actual - self.instantes[0]))
        d.text((1080, 856), f"{segundos} s simulados", font=fuente(25), fill=SUAVE)
        return imagen


def titulo(portada: Path) -> Image.Image:
    """Compone la introducción con un render de producto."""
    imagen = rgb(FONDO, Image.open(portada).convert("RGB"))
    d = ImageDraw.Draw(imagen)
    d.text((80, 277), "BRAVO ROVER  /  G11", font=fuente(31, True), fill=VERDE)
    d.text((77, 345), "Mapeo y\nnavegación", font=fuente(87, True), fill=TINTA, spacing=4)
    d.text((84, 591), "SLAM Toolbox · Nav2", font=fuente(38), fill=SUAVE)
    d.text((84, 668), "CAD y recorridos registrados", font=fuente(27), fill=SUAVE)
    d.text((1597, 796), "Render del CAD", font=fuente(20), fill=SUAVE)
    return imagen


def main() -> None:
    """Graba la portada y dos recorridos a 30 fps en un MP4 independiente."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portada", type=Path)
    parser.add_argument("taller", type=Path)
    parser.add_argument("pasillos", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    segmentos = [
        (Segmento(args.taller, "Taller"), 13),
        (Segmento(args.pasillos, "Pasillos"), 21),
    ]
    codificador = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{ANCHO}x{ALTO}",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(args.salida),
    ]
    with subprocess.Popen(codificador, stdin=subprocess.PIPE) as proceso:
        assert proceso.stdin is not None
        with proceso.stdin as video:
            apertura = titulo(args.portada).tobytes()
            for _ in range(4 * FPS):
                video.write(apertura)
            for segmento, segundos in segmentos:
                cuadros = segundos * FPS
                for cuadro in range(cuadros):
                    video.write(segmento.cuadro(cuadro / (cuadros - 1)).tobytes())
        if proceso.wait():
            raise SystemExit("FFmpeg no pudo codificar el vídeo")


if __name__ == "__main__":
    main()
