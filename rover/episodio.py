"""Un episodio de navegación por objetivos con mapeo simultáneo.

El planificador conoce el mapa real; lo que cambia entre métodos es la pose que usa el
controlador:

    ``verdad``     la pose real, cota superior
    ``odometria``  la estimada solo con encoders

En ambos casos se construyen dos mapas con los mismos barridos, uno integrado con la
pose real y otro con la de odometría.
"""

import numpy as np

from . import mundo
from .mapa import MapaOcupacion, comparar
from .modelo import Odometria, RobotSimulado, ruedas
from .navegacion import PersecucionPura, distancia_a_camino, planificar

FUENTES = ("verdad", "odometria")
DISTANCIA_ENTRE_OBJETIVOS = 1.5  # m en línea recta, como mínimo
INTENTOS = 2000


def preparar(semilla: int, config: dict) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    """Mundo, pose inicial y objetivos alcanzables de una semilla.

    Todos los métodos reciben exactamente lo mismo.

    Returns:
        (rejilla real, pose inicial, centros de las celdas objetivo).

    Raises:
        RuntimeError: si el mundo no admite los objetivos pedidos.
    """
    control, robot, celda = config["control"], config["robot"], config["mundo"]["celda"]
    rejilla = mundo.generar(semilla, config["mundo"])
    bloqueado = mundo.inflar(rejilla, int(np.ceil((robot["radio_cuerpo"] + control["margen"]) / celda)))
    libres = np.argwhere(~bloqueado)
    rng = np.random.default_rng([semilla, 2])
    puntos: list[tuple[int, int]] = [tuple(libres[rng.integers(len(libres))])]
    for _ in range(INTENTOS):
        if len(puntos) > config["diseno"]["objetivos_por_episodio"]:
            break
        candidato = tuple(libres[rng.integers(len(libres))])
        separacion = np.linalg.norm(np.subtract(candidato, puntos[-1])) * celda
        if separacion >= DISTANCIA_ENTRE_OBJETIVOS and planificar(bloqueado, puntos[-1], candidato):
            puntos.append(candidato)
    if len(puntos) <= config["diseno"]["objetivos_por_episodio"]:
        raise RuntimeError(f"La semilla {semilla} no admite los objetivos pedidos")
    inicio = mundo.centro_de(puntos[0], celda)
    pose = np.array([inicio[0], inicio[1], rng.uniform(-np.pi, np.pi)])
    return rejilla, pose, [mundo.centro_de(p, celda) for p in puntos[1:]]


def _camino(bloqueado: np.ndarray, desde: np.ndarray, hasta: np.ndarray, celda: float) -> np.ndarray | None:
    """Polilínea de la pose estimada al objetivo, o ``None`` si no hay camino.

    Si la estimación cae en una celda bloqueada (por la deriva), se parte de la libre
    más cercana.
    """
    inicio = mundo.celda_de(desde, celda)
    filas, columnas = bloqueado.shape
    if not (0 <= inicio[0] < filas and 0 <= inicio[1] < columnas) or bloqueado[inicio]:
        libres = np.argwhere(~bloqueado)
        inicio = tuple(libres[np.argmin(np.linalg.norm((libres + 0.5) * celda - desde[1::-1], axis=1))])
    celdas = planificar(bloqueado, inicio, mundo.celda_de(hasta, celda))
    return None if celdas is None else np.array([mundo.centro_de(c, celda) for c in celdas])


def ejecutar(semilla: int, fuente: str, config: dict) -> dict:
    """Recorre los objetivos en orden usando la pose indicada.

    Un choque termina el episodio: los objetivos restantes cuentan como no alcanzados.

    Args:
        semilla: episodio.
        fuente: una de :data:`FUENTES`.
        config: configuración cargada.

    Returns:
        Métricas del episodio.

    Raises:
        ValueError: si la fuente no existe.
    """
    if fuente not in FUENTES:
        raise ValueError(f"Fuente de pose desconocida: {fuente}")
    control, robot, lidar = config["control"], config["robot"], config["lidar"]
    celda = config["mundo"]["celda"]
    rejilla, pose_inicial, objetivos = preparar(semilla, config)
    bloqueado = mundo.inflar(rejilla, int(np.ceil((robot["radio_cuerpo"] + control["margen"]) / celda)))
    real = RobotSimulado(robot, config["errores"], pose_inicial, np.random.default_rng([semilla, 3]))
    odometria = Odometria(robot["radio_rueda"], robot["via"], robot["pasos_encoder"], pose_inicial)
    ruido = np.random.default_rng([semilla, 4])
    mapas = {nombre: MapaOcupacion(rejilla.shape, celda, config["mapa"]) for nombre in FUENTES}

    resultados: list[dict] = []
    laterales: list[float] = []
    derivas: list[float] = []
    choque = False
    paso = 0
    for objetivo in objetivos:
        estimada = real.pose if fuente == "verdad" else odometria.pose
        camino = _camino(bloqueado, estimada[:2], objetivo, celda)
        llegada, pasos_objetivo = False, 0
        if not choque and camino is not None:
            seguidor = PersecucionPura(camino, control["velocidad"], control["anticipacion"])
            while pasos_objetivo * control["dt"] < control["tiempo_maximo"]:
                estimada = real.pose if fuente == "verdad" else odometria.pose
                if np.linalg.norm(estimada[:2] - objetivo) <= control["tolerancia_llegada"]:
                    llegada = True
                    break
                v, w = seguidor.orden(estimada)
                velocidades = ruedas(v, w, robot["radio_rueda"], robot["via"], robot["velocidad_rueda_maxima"])
                odometria.actualizar(*real.mover(velocidades, control["dt"]))
                paso += 1
                pasos_objetivo += 1
                laterales.append(distancia_a_camino(real.pose[:2], camino))
                if mundo.colisiona(rejilla, real.pose, robot["radio_cuerpo"], celda):
                    choque = True
                    break
                if paso % lidar["periodo"] == 0:
                    angulos, distancias = mundo.barrido(rejilla, real.pose, lidar, celda, ruido)
                    mapas["verdad"].integrar(real.pose, angulos, distancias, lidar["alcance"])
                    mapas["odometria"].integrar(odometria.pose, angulos, distancias, lidar["alcance"])
        error = float(np.linalg.norm(real.pose[:2] - objetivo))
        resultados.append(
            {
                "exito": bool(llegada and error <= control["radio_exito"]),
                "declarado": llegada,
                "error_final_m": error,
                "tiempo_s": pasos_objetivo * control["dt"],
            }
        )
        derivas.append(float(np.linalg.norm(real.pose[:2] - odometria.pose[:2])))

    return {
        "semilla": semilla,
        "fuente": fuente,
        "objetivos": resultados,
        "tasa_exito": float(np.mean([r["exito"] for r in resultados])),
        "choque": choque,
        "recorrido_m": real.recorrido,
        "error_lateral_medio_m": float(np.mean(laterales)) if laterales else None,
        "deriva_final_m": derivas[-1],
        "deriva_por_metro": derivas[-1] / real.recorrido if real.recorrido > 0 else None,
        "mapas": {nombre: comparar(m, rejilla, config["mapa"]["tolerancia"]) for nombre, m in mapas.items()},
    }
