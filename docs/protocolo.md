# Protocolo del estudio

**Estado: borrador.** Los métodos están implementados. Los resultados ROS 2 disponibles son pruebas de integración y el estudio confirmatorio sigue pendiente.

## Pregunta

> ¿Cuánto del éxito de navegación y de la fidelidad del mapa se pierde al localizarse solo con odometría, y cuánto recupera la localización con LiDAR (SLAM Toolbox y Nav2)?

## Métodos

| Nombre | Pose del controlador | Papel | Estado |
| --- | --- | --- | --- |
| `verdad` | La real | Cota superior | Hecho |
| `odometria` | Encoders | Suelo | Hecho |
| `slam_nav2` | SLAM Toolbox, con Nav2 | Método estudiado | Implementado y probado en dos escenarios fijos |

## Medidas

| Medida | Definición |
| --- | --- |
| Éxito por objetivo | El controlador declara la llegada y el robot real está a menos de `radio_exito` |
| Choque | El círculo del robot toca una celda ocupada; termina el episodio |
| Deriva por metro | Distancia final entre pose real y odometría, dividida por el recorrido |
| Error lateral | Distancia media del robot real al camino planificado |
| F1 de paredes | Armónica de precisión y exhaustividad de las paredes del mapa, con `tolerancia` celdas |
| Cobertura | Fracción del espacio libre real marcado como libre |

## Diseño previsto

- Unidad de análisis: el episodio (semilla). Todos los métodos reciben el mismo mundo, objetivos y errores sorteados.
- Bootstrap percentil sobre episodios.
- Antes de congelar: fijar hipótesis y criterios, igualar la distancia recorrida o medir la deriva a distancia fija, y decidir si el planificador de `slam_nav2` usa el mapa que construye.

## Límites previstos

- Simulación 2D cinemática: sin dinámica, inclinación ni suelo irregular.
- Errores gaussianos supuestos; no calibrados con un robot.
- El LiDAR no falla con materiales reflectantes ni con cristales.


## Pruebas de integración

El taller y los pasillos se definen en `config/escenarios.toml`. La fase inicial ejecuta un levantamiento guiado con la pose SLAM. Para la fase de navegación, una meta se da por alcanzada si Nav2 devuelve éxito, el centro queda a 0,20 m o menos del objetivo, el error de orientación es de 0,30 rad o menos y el rover no entra en contacto. El mapa se puntúa contra la rejilla nominal de 5 cm, con tolerancia de una celda. La pose real se usa para la validación geométrica.

Los escenarios, metas y fases de las pruebas de integración difieren del estudio de referencia Python. Cada variante y semilla queda identificada en el [resumen de integración](evidencia/ros2/resumen.json). Los registros de recorrido se obtienen con `python3 -m rover.evaluar_ros`.

## Cierre de la versión digital

La entrega fija como comprobación del G11 la reproducción del banco de cuatro superficies y una misión ROS 2 en taller. El resalto de 22 mm se conserva como caso negativo reproducible. Las cifras del estudio de desarrollo conservan su propio alcance y no forman parte de un estudio confirmatorio.
