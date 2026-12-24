# Bravo Rover G11

Rover diferencial compacto para mapear y navegar en interiores con ROS 2 Jazzy, SLAM Toolbox y Nav2. Tiene dos ruedas motrices y un apoyo pasivo.

![Rover G11 en el taller de Blender, siguiendo una trayectoria registrada de ROS 2](media/Demo.gif)

[Ver el vídeo y descargar CAD y Blender](https://github.com/david2526IA/bravo-rover-ros2/releases/latest) · [Ver las misiones ROS 2 en 3D](docs/evidencia/3d/nav2.json)

## Resultado

El G11 completó **17 de 17 objetivos en 2D** y tres objetivos de taller en 3D sin contactos. En el ensayo de tracción completó las tres repeticiones con un borde de 5 mm. Desde 10 mm quedó por debajo del criterio de cruce en todas las alturas probadas.

<details>
<summary>Resultados completos de las 24 pasadas</summary>

| Altura del borde | Cruces válidos |
| --- | ---: |
| 0 mm | 3/3 |
| 5 mm | 3/3 |
| 10 mm | 0/3 |
| 15 mm | 0/3 |
| 22 mm | 0/3 |
| 30 mm | 0/3 |
| 40 mm | 0/3 |
| 50 mm | 0/3 |

</details>

El ensayo usa un borde rígido y cuadrado, un mando de avance de hasta 0,22 m/s y tres semillas nuevas distintas de las del banco anterior. Para contar como cruce debe superar la marca de 2,40 m, mantener la deriva lateral en 0,14 m o menos y evitar contacto del chasis y balanceo excesivo. El resultado depende del perfil del borde, la adherencia y las inercias del modelo. Queda pendiente medir esos parámetros en el prototipo.

## Reproducir

Desde el repositorio, con Python 3.12. El barrido funciona por CPU y sin ROS 2.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-3d.txt
MUJOCO_GL=disable .venv/bin/python -m rover.ensayo_resalto --salida salidas/resalto
```

El comando guarda resultados por intento e incluye avance, deriva, balanceo y contactos. [JSON con los 24 intentos](docs/evidencia/3d/resalto.json) · [Tabla CSV](docs/evidencia/3d/resalto.csv)

El [manual](docs/manual.md) explica la navegación con ROS 2 Jazzy y cómo reproducir las entregas. La [guía de diseño](diseno/README.md) documenta las piezas editables y cómo regenerar el CAD y Blender.

[MIT para el código](LICENSE)

**Autor** [David (@david2526IA)](https://github.com/david2526IA)
