"""Pruebas del modelo, el mundo, el mapa, la navegación y el bucle cerrado."""

import contextlib
import copy
import io
import unittest

import numpy as np

from rover import episodio, mundo
from rover.__main__ import main
from rover.config import cargar, semillas
from rover.mapa import MapaOcupacion, comparar
from rover.modelo import Odometria, RobotSimulado, avanzar, ruedas
from rover.navegacion import PersecucionPura, distancia_a_camino, planificar

CONFIG = cargar()
SIN_ERRORES = {"radio": 0.0, "via": 0.0, "deslizamiento": 0.0}


class ModeloPruebas(unittest.TestCase):
    """Cinemática y odometría."""

    def test_recta_arco_y_giro_sobre_si_mismo(self) -> None:
        """Casos con solución analítica."""
        origen = np.zeros(3)
        np.testing.assert_allclose(avanzar(origen, 1.0, 1.0, 0.2), [1, 0, 0], atol=1e-12)
        via, radio = 0.2, 1.0
        cuarto = avanzar(origen, (radio - via / 2) * np.pi / 2, (radio + via / 2) * np.pi / 2, via)
        np.testing.assert_allclose(cuarto, [1, 1, np.pi / 2], atol=1e-12)
        giro = avanzar(origen, -0.1, 0.1, via)
        np.testing.assert_allclose(giro, [0, 0, 1.0], atol=1e-12)

    def test_saturacion_conserva_la_curvatura(self) -> None:
        """Al limitar, la proporción entre ruedas no cambia."""
        libre = ruedas(0.5, 2.0, 0.033, 0.16, 1e9)
        limitada = ruedas(0.5, 2.0, 0.033, 0.16, 5.0)
        self.assertAlmostEqual(max(map(abs, limitada)), 5.0)
        self.assertAlmostEqual(limitada[0] / limitada[1], libre[0] / libre[1])

    def test_odometria_sin_errores_coincide_y_con_errores_deriva(self) -> None:
        """Sin errores solo queda la cuantización del encoder; con ellos aparece deriva."""
        robot = CONFIG["robot"]
        desviaciones = []
        for errores in (SIN_ERRORES, CONFIG["errores"]):
            real = RobotSimulado(robot, errores, np.zeros(3), np.random.default_rng(1))
            estimada = Odometria(robot["radio_rueda"], robot["via"], robot["pasos_encoder"], np.zeros(3))
            for i in range(300):
                estimada.actualizar(*real.mover((6.0, 7.0 if i < 150 else 5.0), 0.1))
            desviaciones.append(np.linalg.norm(real.pose[:2] - estimada.pose[:2]))
        self.assertLess(desviaciones[0], 0.01)
        self.assertGreater(desviaciones[1], 5 * desviaciones[0])


class MundoPruebas(unittest.TestCase):
    """Rejilla, colisiones, LiDAR y mapa."""

    def setUp(self) -> None:
        """Habitación vacía de 4 × 4 m con celdas de 5 cm."""
        self.rejilla = np.zeros((80, 80), bool)
        self.rejilla[[0, -1], :] = True
        self.rejilla[:, [0, -1]] = True
        self.celda = 0.05

    def test_inflar(self) -> None:
        """Un punto se convierte en un disco y no se envuelve por los bordes."""
        punto = np.zeros((7, 7), bool)
        punto[0, 0] = True
        salida = mundo.inflar(punto, 2)
        self.assertEqual(int(salida.sum()), 6)
        self.assertFalse(salida[-1, -1])

    def test_colision(self) -> None:
        """Libre en el centro y choque al tocar la pared."""
        self.assertFalse(mundo.colisiona(self.rejilla, np.array([2.0, 2.0]), 0.12, self.celda))
        self.assertTrue(mundo.colisiona(self.rejilla, np.array([0.16, 2.0]), 0.12, self.celda))
        self.assertFalse(mundo.colisiona(self.rejilla, np.array([0.18, 2.0]), 0.12, self.celda))

    def test_lidar_mide_las_paredes(self) -> None:
        """Desde el centro, el haz frontal llega a la cara interior de la pared."""
        lidar = {"haces": 4, "alcance": 5.0, "ruido": 0.0}
        angulos, distancias = mundo.barrido(self.rejilla, np.array([2.0, 2.0, 0.0]), lidar, self.celda)
        frontal = distancias[np.argmin(np.abs(angulos))]
        self.assertAlmostEqual(frontal, 1.95, delta=self.celda / 2 + 1e-9)

    def test_mapa_con_pose_real_es_fiel_y_con_pose_falsa_no(self) -> None:
        """Integrar desde la pose correcta reconstruye las paredes; desplazada, no."""
        lidar = {"haces": 360, "alcance": 5.0, "ruido": 0.0}
        poses = [np.array([x, y, 0.3]) for x in (1.0, 2.0, 3.0) for y in (1.0, 3.0)]
        resultados = []
        for desplazamiento in (0.0, 0.3):
            mapa = MapaOcupacion(self.rejilla.shape, self.celda, CONFIG["mapa"])
            for pose in poses:
                angulos, distancias = mundo.barrido(self.rejilla, pose, lidar, self.celda)
                falsa = pose + np.array([desplazamiento, 0.0, 0.0])
                mapa.integrar(falsa, angulos, distancias, lidar["alcance"])
            resultados.append(comparar(mapa, self.rejilla, 1))
        self.assertGreater(resultados[0]["f1"], 0.9)
        self.assertGreater(resultados[0]["cobertura"], 0.9)
        self.assertLess(resultados[1]["f1"], resultados[0]["f1"] - 0.3)


class NavegacionPruebas(unittest.TestCase):
    """A* y persecución pura."""

    def test_rodea_un_muro_y_no_corta_esquinas(self) -> None:
        """El camino no pisa celdas bloqueadas ni pasa en diagonal entre dos."""
        rejilla = np.zeros((10, 10), bool)
        rejilla[2:9, 5] = True
        camino = planificar(rejilla, (5, 1), (5, 8))
        self.assertIsNotNone(camino)
        self.assertEqual((camino[0], camino[-1]), ((5, 1), (5, 8)))
        for (f0, c0), (f1, c1) in zip(camino, camino[1:], strict=False):
            self.assertLessEqual(max(abs(f1 - f0), abs(c1 - c0)), 1)
            self.assertFalse(rejilla[f1, c1] or rejilla[f0, c1] or rejilla[f1, c0])

    def test_sin_camino(self) -> None:
        """Un muro completo o una meta ocupada devuelven None."""
        rejilla = np.zeros((6, 6), bool)
        rejilla[:, 3] = True
        self.assertIsNone(planificar(rejilla, (1, 1), (1, 5)))
        self.assertIsNone(planificar(rejilla, (1, 1), (1, 3)))

    def test_persecucion_converge_al_camino(self) -> None:
        """Partiendo desviado, termina sobre la recta."""
        camino = np.column_stack([np.linspace(0, 4, 81), np.zeros(81)])
        seguidor = PersecucionPura(camino, 0.25, 0.3)
        pose = np.array([0.0, 0.3, 0.0])
        for _ in range(100):
            v, w = seguidor.orden(pose)
            pose = avanzar(pose, (v - w * 0.08) * 0.1, (v + w * 0.08) * 0.1, 0.16)
        self.assertLess(distancia_a_camino(pose[:2], camino), 0.02)


class EpisodioPruebas(unittest.TestCase):
    """Bucle cerrado."""

    def test_reproducible_y_objetivos_comunes(self) -> None:
        """La misma semilla prepara lo mismo para cualquier método."""
        semilla = semillas(CONFIG)[0]
        a, b = episodio.preparar(semilla, CONFIG), episodio.preparar(semilla, CONFIG)
        np.testing.assert_array_equal(a[0], b[0])
        np.testing.assert_allclose(a[2], b[2])
        self.assertEqual(len(a[2]), CONFIG["diseno"]["objetivos_por_episodio"])

    def test_con_pose_real_alcanza_los_objetivos(self) -> None:
        """La referencia de navegación funciona cuando la localización es perfecta."""
        corto = copy.deepcopy(CONFIG)
        corto["diseno"]["objetivos_por_episodio"] = 3
        resultado = episodio.ejecutar(semillas(CONFIG)[0], "verdad", corto)
        self.assertEqual(resultado["tasa_exito"], 1.0)
        self.assertFalse(resultado["choque"])
        self.assertGreater(resultado["mapas"]["verdad"]["f1"], 0.8)

    def test_con_pose_real_no_choca_en_ninguna_semilla_de_desarrollo(self) -> None:
        """Regresión: al atajar las esquinas, la cota superior chocaba incluso sin error de localización."""
        for semilla in semillas(CONFIG):
            resultado = episodio.ejecutar(semilla, "verdad", CONFIG)
            self.assertFalse(resultado["choque"], semilla)
            self.assertEqual(resultado["tasa_exito"], 1.0, semilla)

    def test_entradas_invalidas(self) -> None:
        """Fuente desconocida, demasiados episodios y semillas separadas."""
        with self.assertRaises(ValueError):
            episodio.ejecutar(1, "gps", CONFIG)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["evaluar", "--episodios", "999"]), 2)
        self.assertFalse(set(semillas(CONFIG)) & set(semillas(CONFIG, confirmatorio=True)))


if __name__ == "__main__":
    unittest.main()
