"""Referencia clásica de navegación: A* en rejilla y persecución pura."""

import heapq

import numpy as np

from .modelo import normalizar

VECINOS = [(f, c, float(np.hypot(f, c))) for f in (-1, 0, 1) for c in (-1, 0, 1) if f or c]
# Con el punto perseguido a más de este ángulo se gira sin avanzar: un arco amplio se sale del camino.
GIRO_EN_SITIO = np.pi / 4  # rad
VELOCIDAD_DE_GIRO = 1.5  # rad/s al girar en el sitio


def planificar(bloqueado: np.ndarray, inicio: tuple[int, int], meta: tuple[int, int]) -> list[tuple[int, int]] | None:
    """Camino más corto de ocho vecinos con A*.

    No permite cortar esquinas: una diagonal exige libres las dos celdas laterales.

    Args:
        bloqueado: rejilla ya inflada con el radio del robot.
        inicio: celda (fila, columna) de partida.
        meta: celda de llegada.

    Returns:
        Celdas desde el inicio hasta la meta, o ``None`` si no hay camino.
    """
    filas, columnas = bloqueado.shape
    for f, c in (inicio, meta):
        if not (0 <= f < filas and 0 <= c < columnas) or bloqueado[f, c]:
            return None
    cola = [(0.0, 0.0, inicio)]
    coste = {inicio: 0.0}
    previo: dict[tuple[int, int], tuple[int, int]] = {}
    while cola:
        _, acumulado, actual = heapq.heappop(cola)
        if actual == meta:
            camino = [actual]
            while camino[-1] != inicio:
                camino.append(previo[camino[-1]])
            return camino[::-1]
        if acumulado > coste[actual]:
            continue
        for df, dc, paso in VECINOS:
            f, c = actual[0] + df, actual[1] + dc
            if not (0 <= f < filas and 0 <= c < columnas) or bloqueado[f, c]:
                continue
            if df and dc and (bloqueado[actual[0], c] or bloqueado[f, actual[1]]):
                continue
            nuevo = acumulado + paso
            if nuevo < coste.get((f, c), np.inf):
                coste[f, c] = nuevo
                previo[f, c] = actual
                dx, dy = abs(c - meta[1]), abs(f - meta[0])
                heuristica = max(dx, dy) + (np.sqrt(2) - 1) * min(dx, dy)
                heapq.heappush(cola, (nuevo + heuristica, nuevo, (f, c)))
    return None


def distancia_a_camino(punto: np.ndarray, camino: np.ndarray) -> float:
    """Distancia de un punto a una polilínea (n, 2)."""
    if len(camino) == 1:
        return float(np.linalg.norm(punto - camino[0]))
    origen, tramo = camino[:-1], np.diff(camino, axis=0)
    largo = np.maximum((tramo**2).sum(axis=1), 1e-12)
    u = np.clip(((punto - origen) * tramo).sum(axis=1) / largo, 0.0, 1.0)
    return float(np.linalg.norm(origen + u[:, None] * tramo - punto, axis=1).min())


class PersecucionPura:
    """Sigue una polilínea apuntando a un punto situado por delante."""

    def __init__(self, camino: np.ndarray, velocidad: float, anticipacion: float) -> None:
        """Prepara el seguimiento.

        Args:
            camino: puntos (n, 2) en metros.
            velocidad: avance deseado, m/s.
            anticipacion: distancia al punto perseguido, m.
        """
        self._camino = np.asarray(camino, float)
        self._velocidad = velocidad
        self._anticipacion = anticipacion
        self._indice = 0

    def orden(self, pose: np.ndarray) -> tuple[float, float]:
        """Avance (m/s) y giro (rad/s) para la pose estimada."""
        resto = self._camino[self._indice :]
        # El índice solo avanza: así no vuelve atrás cuando el camino pasa cerca de sí mismo.
        ventana = resto[: max(2, int(len(resto) * 0.25) + 1)]
        self._indice += int(np.argmin(np.linalg.norm(ventana - pose[:2], axis=1)))
        resto = self._camino[self._indice :]
        lejos = np.flatnonzero(np.linalg.norm(resto - pose[:2], axis=1) >= self._anticipacion)
        objetivo = resto[lejos[0]] if lejos.size else resto[-1]
        delta = objetivo - pose[:2]
        distancia = float(np.linalg.norm(delta))
        if distancia < 1e-6:
            return 0.0, 0.0
        alfa = normalizar(np.arctan2(delta[1], delta[0]) - pose[2])
        if abs(alfa) > GIRO_EN_SITIO:
            return 0.0, float(np.sign(alfa)) * VELOCIDAD_DE_GIRO
        return self._velocidad, 2 * self._velocidad * float(np.sin(alfa)) / distancia
