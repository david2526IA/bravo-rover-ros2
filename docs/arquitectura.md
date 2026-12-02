# Arquitectura

```mermaid
flowchart LR
    CFG[config/rover.toml] --> W[mundo.py<br/>habitación y LiDAR]
    CFG --> R[modelo.py<br/>robot real y encoders]
    R -->|cuentas| O[Odometría]
    O -->|pose estimada| C[navegacion.py<br/>A* y persecución pura]
    C -->|velocidades de rueda| R
    W -->|barridos| M[mapa.py<br/>log-odds]
    R -->|pose real| M
    O --> M
    M --> E[episodio.py<br/>métricas]
```

| Módulo | Papel |
| --- | --- |
| `modelo` | Cinemática exacta por arcos, saturación que conserva la curvatura, odometría y robot verdadero |
| `mundo` | Rejilla de ocupación, colisión de un círculo y LiDAR por avance de haces |
| `mapa` | Mapa por log-odds y su comparación con la verdad |
| `navegacion` | A* sin cortar esquinas y persecución pura |
| `episodio` | Bucle cerrado por objetivos |
| `__main__` | Orden `evaluar` |

## Convenios

Unidades SI. Ejes de ROS (REP 103): X delante, Y izquierda, ángulos antihorarios. Rejillas `[fila, columna]`, con la fila creciendo en Y.

## Integración ROS 2 Jazzy

```mermaid
flowchart LR
    R[Simulador cinemático] -->|/scan y odom → base_link| S[SLAM Toolbox]
    S -->|/map y map → odom| N[Nav2]
    R -->|/scan y /odom| N
    N -->|/cmd_vel| R
    M[Misión] -->|NavigateToPose| N
    M -->|/cmd_vel durante el levantamiento| R
    R -->|Pose de referencia y contactos| M
    S -->|Mapa y transformada| M
    M -->|JSON de estado e historial| W[Panel local]
```

El simulador reutiliza la odometría y el raycast de referencia. El nodo `mision_ros` publica velocidad durante el levantamiento guiado, usando el marco `map`. Cuando completa el levantamiento, Nav2 toma el mando por la acción `NavigateToPose`. Solo el evaluador utiliza la pose real simulada para puntuar la llegada. El panel inicia y cancela el supervisor como proceso independiente y lee la telemetría de las misiones.

La evaluación acelerada publica su propio reloj ROS. Un gestor activa SLAM Toolbox y luego los servidores de navegación. La pista de Blender reproduce la pose real del simulador a escala, con la geometría del taller declarada en `config/escenarios.toml`.

## Modelos 3D

MuJoCo genera el G11 desde `config/robots3d.toml`. Su base tiene dos ruedas motrices y una bola pasiva. El banco de contacto ejecuta ensayos deterministas sin ROS. En la marcha ROS, el LiDAR se muestrea en un plano estabilizado en yaw.

La trayectoria real se conserva para el evaluador y Blender. El controlador de rumbo usa el giroscopio. Nav2 recibe la odometría y el mapa de SLAM Toolbox. La simulación 2D conserva el modelo cinemático original como arranque por defecto.
