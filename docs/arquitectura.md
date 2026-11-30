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

## Cómo encajará ROS 2

`modelo.Odometria` corresponde al nodo que publicará `/odom`; el barrido, a `/scan`; el mapa, a la referencia frente a SLAM Toolbox; A* y la persecución pura, a la referencia frente a Nav2. Los nodos aún no existen.
