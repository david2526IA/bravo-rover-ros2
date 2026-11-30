# Encargo de diseño: rover diferencial modular

Para la pasada de diseño. Se ejecuta solo cuando el propietario lo pida.

## Lo que hay

Cotas preliminares en `config/rover.toml`: radio de rueda 33 mm, vía 160 mm, círculo envolvente de 120 mm de radio y encoders de 1 440 cuentas por vuelta. No hay modelo CAD ni URDF.

## Lo que se quiere

- Chasis modular imprimible en FreeCAD (o Fusion), con alojamiento para dos motorreductores con encoder, ESP32, ordenador de a bordo, batería y LiDAR.
- Ensamblaje, STEP, STL y planos con tolerancias y piezas comerciales.
- Escena y renders en Blender.

## Restricciones

- Si una cota que usa la simulación cambia (radio de rueda, vía, envolvente), se actualiza la configuración y se repiten los experimentos.
- Elegir los componentes comerciales antes de fijar los alojamientos; hoy no hay ninguno confirmado.

## Criterios de aceptación

- El ensamblaje no tiene interferencias y todas las cotas funcionales están declaradas en milímetros.
- El LiDAR ve 360° sin piezas del propio robot en su plano.
- La masa y el centro de gravedad se estiman a partir del modelo.
