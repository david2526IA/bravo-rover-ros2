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
