# Decisiones

## 30/11/2026 · Claude — referencia en Python antes que ROS 2

Nav2 y SLAM Toolbox no están instalados. Se construye primero una referencia propia, pequeña y probada, con la que comparar. Así la comparación posterior no depende solo de la configuración de las herramientas.

## 30/11/2026 · Claude — choques con la pose real

Al evaluar, la cota superior chocaba. Diagnóstico con 40 semillas ajenas a desarrollo y confirmatorias (desde 94 000 000):

| Variante | Éxito | Episodios con choque (de 40) |
| --- | ---: | ---: |
| Anticipación 0,30 m, giro en el sitio desde 90° (inicial) | 0,762 | 17 |
| Margen de planificación 0,08 m | 0,762 | 17 |
| Anticipación 0,18 m | 0,988 | 1 |
| Giro en el sitio desde 45° | 0,992 | 2 |
| **Anticipación 0,18 m y giro desde 45°** | **1,000** | **0** |

La persecución pura atajaba las esquinas. Se adopta la última variante; aumentar el margen no aportaba nada. La prueba `test_con_pose_real_no_choca_en_ninguna_semilla_de_desarrollo` falla con los valores iniciales. Los valores se eligieron con esas semillas, así que no deben usarse para informar resultados.

## 30/11/2026 · Claude — planificar sobre el mapa verdadero

En esta etapa el planificador conoce el mapa real; lo único que cambia entre métodos es la pose. Aísla el efecto de la localización, y habrá que revisarlo al incorporar SLAM.

## Localización en pasillos repetitivos

La referencia de SLAM Toolbox perdió unos 2,3 m en el eje lateral durante dos levantamientos del escenario de pasillos. Son pasillos con geometría similar y separados aproximadamente la distancia del salto. Ambas repeticiones sin cierres de bucle eliminaron el salto. La evidencia apunta a cierres falsos entre tramos paralelos. La variante final limita `loop_search_maximum_distance` a 1,50 m y conserva el cierre de bucle y los umbrales de respuesta originales. El perfil más estricto también permitió completar las misiones, con menor F1 de paredes en el taller. [Parámetros de SLAM Toolbox](https://github.com/SteveMacenski/slam_toolbox#configuration) · [Comparación reproducible](evidencia/ros2/resumen.json)

El gestor de ciclo de vida activa SLAM Toolbox antes de los servidores de navegación. En un arranque concurrente, la activación del lanzamiento de referencia quedó pendiente tras configurar el nodo. En las siete pruebas del perfil final se observó la pila activa antes de la misión. Para volver a probar la configuración anterior de SLAM, usar `--slam docs/evidencia/ros2/slam-referencia.yaml`.
