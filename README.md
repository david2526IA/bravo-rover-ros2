# Bravo Rover: rover diferencial autónomo con ROS 2

**English summary.** Differential-drive rover project. This repository currently holds a pure-Python reference stack in a 2D simulation: wheel odometry with realistic errors, a ray-cast LiDAR, occupancy mapping, A* planning and pure pursuit. **ROS 2, SLAM Toolbox, Nav2, a physics simulator and the physical robot are not implemented yet.**

Proyecto G11. Todo es **simulación 2D**.

## Estado

| Parte | Estado |
| --- | --- |
| Cinemática diferencial, encoders y robot con medidas imperfectas | Hecho |
| Mundo en rejilla, LiDAR simulado y mapa de ocupación | Hecho |
| Referencia de navegación: A* y persecución pura | Hecho |
| Evaluación con semillas de desarrollo | Hecho |
| [Protocolo](docs/protocolo.md) | Borrador, sin congelar |
| Integración continua en Linux | Ver las comprobaciones de las pull requests |
| ROS 2, Gazebo, SLAM Toolbox y Nav2 | Pendiente: faltan paquetes por instalar |
| Interfaz web | Pendiente |
| Robot físico (motores, ESP32, LiDAR) | Pendiente: sin hardware |
| [Diseño CAD](diseno/ENCARGO.md) | Aplazado a la pasada de diseño |

## Cifras de desarrollo

**No son resultados de un estudio:** cinco semillas de desarrollo, con seis objetivos cada una; se usaron también para corregir el navegador. La media y el intervalo bootstrap al 95 % salen de [`docs/evidencia/desarrollo/referencia.json`](docs/evidencia/desarrollo/referencia.json).

| Medida | Navega con la pose real | Navega solo con odometría |
| --- | ---: | ---: |
| Objetivos alcanzados | 1,00 | 0,10 (0,00 a 0,23) |
| Episodios con choque | 0,00 | 1,00 |
| Deriva de la odometría por metro recorrido | 0,093 m | 0,091 m |
| Distancia media al camino planificado | 0,008 m | 0,101 m |
| F1 de paredes del mapa integrado con la pose real | 0,94 | 0,63 |
| F1 del mapa integrado con la odometría | 0,25 | 0,37 |

- Con los errores configurados, **la odometría sola no basta**: todos los episodios acaban en choque. Es el hueco que tiene que cubrir la localización (SLAM Toolbox y Nav2).
- Un choque termina el episodio, así que las filas de la columna de odometría se miden sobre recorridos más cortos; las dos columnas no comparten distancia.
- La navegación con pose real es una cota superior: usa además el mapa verdadero para planificar.
- Los tamaños y errores del robot son supuestos de diseño, no medidas de un robot construido.

## Ejecutar

Probado en Windows con Python 3.11. Solo necesita NumPy.

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

```powershell
.\.venv\Scripts\python.exe -m rover evaluar --salida salidas\desarrollo.json
```

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Documentación

- [Arquitectura](docs/arquitectura.md)
- [Protocolo](docs/protocolo.md)
- [Decisiones](docs/decisiones.md)
- [Cambios](CHANGELOG.md)

## Licencia

[MIT](LICENSE).
