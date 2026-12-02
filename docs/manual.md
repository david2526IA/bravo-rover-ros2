# Bravo Rover G11

**English summary.** Differential-drive rover with a ROS 2 Jazzy simulation, SLAM Toolbox mapping and Nav2 navigation. The project includes an editable mechanical assembly and a Blender workshop that replays a recorded test.

G11 combina una plataforma diferencial compacta con un banco 2D de pruebas. El simulador publica odometría, LiDAR y TF. SLAM Toolbox genera el mapa y Nav2 alcanza objetivos desde la pose estimada.

## Alcance y estado digital

| Parte | Estado |
| --- | --- |
| Cinemática diferencial, encoders y robot con medidas imperfectas | Hecho |
| Mundo en rejilla, LiDAR simulado y mapa de ocupación | Hecho |
| Referencia de navegación: A* y persecución pura | Hecho |
| Evaluación con semillas de desarrollo | Hecho |
| [Protocolo](protocolo.md) | Resultados de desarrollo y reglas de aceptación de esta entrega |
| Integración continua en Linux | Ver las comprobaciones de las pull requests |
| ROS 2 Jazzy, SLAM Toolbox y Nav2 | Ejecutados en el simulador cinemático 2D |
| Simulación de contacto 3D | MuJoCo con el G11, rampa, resalto y adherencia variable |
| Interfaz web | Panel local con mapa en directo, inicio, parada, historial y reproducción |
| Robot físico (motores, ESP32, LiDAR) | Pendiente: sin hardware |
| [Diseño CAD y Blender de G11](../diseno/README.md) | Ensamble editable, STEP, STL, lámina y renders |

## Validación de contacto en MuJoCo

| Superficie | Pasadas completas |
| --- | ---: |
| Suelo plano | 3/3 |
| Rampa de 12° | 3/3 |
| Resalto de 22 mm | 0/3 |
| Baja adherencia | 3/3 |

El resalto de 22 mm documenta un límite de paso del G11. En cada superficie se envía el mismo perfil de avance hasta 0,22 m/s y se mide si cruza la marca de 2,40 m, se mantiene dentro de 0,14 m de deriva y evita contacto del casco y balanceo superior a 25°. [Ensayos del G11](evidencia/3d/banco.json)

En la misión de taller en 3D, el G11 completó tres objetivos con cero contactos. En el repositorio, el panel permite seleccionar el simulador cinemático o MuJoCo para el G11. [Evidencia ROS 2 en 3D](evidencia/3d/nav2.json)

```bash
python3.12 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-3d.txt -r requirements-web.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m rover.banco3d --salida salidas/banco3d
source /opt/ros/jazzy/setup.bash
ROS_DOMAIN_ID=71 .venv/bin/python -m rover.evaluar_ros --motor mujoco --escenario taller --semilla 11 --salida salidas/taller-3d
```

La entrega reúne FreeCAD, STEP, STL, lámina acotada, Blender, renders, vídeo de navegación y trazas. Los archivos editables se abren con FreeCAD 1.1.4 y Blender 4.5 LTS. La [guía de diseño](../diseno/README.md) contiene las instrucciones para regenerar el conjunto y la escena de taller.

## Resultados de integración ROS 2

| Escenario | Semillas | Objetivos alcanzados | Contactos | F1 de paredes |
| --- | --- | ---: | ---: | ---: |
| Taller | 2, 11, 23 | 9/9 | 0 | 0,905–0,969 |
| Pasillos | 2, 11, 17, 23 | 8/8 | 0 | 0,778–0,982 |

El levantamiento recorre puntos prefijados con la pose SLAM. Nav2 planifica los objetivos a partir del mapa que resulta de ese recorrido. En la referencia de pasillos, las dos semillas iniciales terminaron en contacto después de un salto lateral de localización de unos 2,3 m. Al reducir la búsqueda de cierres de bucle a 1,5 m, los siete recorridos completaron sus objetivos sin contactos. En el taller, las dos semillas comparables mantuvieron sus objetivos y bajaron de 0,974–0,986 a 0,965–0,969 de F1 geométrico. Las cifras corresponden a pruebas de integración locales. [Resultados y variantes](evidencia/ros2/resumen.json)

### Ejecutar con ROS 2 Jazzy

En Ubuntu 24.04, con ROS 2 Jazzy, NumPy, Nav2 y SLAM Toolbox disponibles en el entorno de ejecución.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=71
python3 -m rover.evaluar_ros --escenario taller --semilla 2 --salida salidas/taller-2
```

La misión guarda el mapa, el recorrido, las métricas por objetivo, el YAML de SLAM utilizado y los registros de ROS en su propia carpeta. La escena de Blender reproduce la pose real registrada para visualizar el recorrido.

### Abrir el panel local

Con el entorno ROS 2 cargado, instala los requisitos web y ejecuta el panel.

```bash
python3.12 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-web.txt
.venv/bin/python -m rover.web
```

El panel se abre en [127.0.0.1:8766](http://127.0.0.1:8766/). Permite elegir escenario y semilla, iniciar o parar una misión, y reproducir ejecuciones anteriores sobre su mapa final. Con un entorno sin ROS 2 puede reproducir un historial existente. Para varias pilas simultáneas, configura un `ROS_DOMAIN_ID` distinto por proceso.

## Cifras de desarrollo de la referencia Python

**No son resultados de un estudio:** cinco semillas de desarrollo, con seis objetivos cada una; se usaron también para corregir el navegador. La media y el intervalo bootstrap al 95 % salen de [`docs/evidencia/desarrollo/referencia.json`](evidencia/desarrollo/referencia.json).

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
- Los tamaños y errores usados en esta prueba son supuestos del simulador. La validación física corresponde a la fase de prototipo.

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

- [Arquitectura](arquitectura.md)
- [Protocolo](protocolo.md)
- [Decisiones](decisiones.md)
- [Cambios](../CHANGELOG.md)

## Licencia

[MIT](../LICENSE).

## Verificar los archivos

Desde el código fuente del ZIP, usa la carpeta `fuentes/` y sustituye `salidas/entrega` por `..` en estos comandos. La comprobación de CAD requiere Python con los módulos de FreeCAD. La de vídeo requiere FFmpeg y ffprobe.

```bash
.venv/bin/python -m pip install -r requirements-media.txt
python diseno/verificar_entrega.py salidas/entrega --parte cad
blender -b --python-exit-code 1 -P diseno/verificar_entrega.py -- salidas/entrega --parte blender
.venv/bin/python diseno/verificar_entrega.py salidas/entrega --parte medios
```

El ZIP incluye el informe de las pruebas digitales y un archivo `SHA256SUMS` para comprobar los ficheros extraídos.

## Demostración de portada

La animación de portada renderiza la escena «03 · Taller y trayectoria ROS 2» de Blender del fotograma 3873 al 4014, muestreada cada tres fotogramas. El recorrido procede de la misión de taller con semilla 2. El clip es una visualización de la simulación.
