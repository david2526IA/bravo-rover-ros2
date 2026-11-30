# Protocolo del estudio

**Estado: borrador del 30/11/2026.** No se ha generado ninguna semilla confirmatoria. Se congelará cuando existan los métodos de ROS 2 que se van a comparar.

## Pregunta

> ¿Cuánto del éxito de navegación y de la fidelidad del mapa se pierde al localizarse solo con odometría, y cuánto recupera la localización con LiDAR (SLAM Toolbox y Nav2)?

## Métodos

| Nombre | Pose del controlador | Papel | Estado |
| --- | --- | --- | --- |
| `verdad` | La real | Cota superior | Hecho |
| `odometria` | Encoders | Suelo | Hecho |
| `slam_nav2` | SLAM Toolbox, con Nav2 | Método estudiado | Pendiente |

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
