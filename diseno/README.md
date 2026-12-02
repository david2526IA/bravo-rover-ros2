# Bravo Rover G11 · revisión mecánica A

El rover mide **190,5 × 178 × 139,7 mm** en su conjunto nominal. Tiene dos ruedas motrices de Ø66 × 18 mm, un apoyo pasivo trasero, un chasis de dos placas con carcasa ventilada y un LiDAR centrado sobre el eje motriz. La vía de 160 mm, el radio de rueda de 33 mm y la altura de barrido de 130 mm coinciden con la simulación.

| Archivo | Contenido |
| --- | --- |
| `Bravo_Rover_G11.FCStd` | Ensamblaje nativo en milímetros. Grupos por subsistema y hoja **Cotas de tapas** vinculada a las dos placas. Los patrones de taladros se regeneran con el script. |
| `Bravo_Rover_G11.step` | Ensamblaje completo en sólidos BREP para intercambio CAD. |
| `STL/` | Doce sólidos orientados en Z=0. Incluye placas, carcasa, cunas aislantes, adaptador trasero, llantas y neumáticos. |
| `G11_Plano.svg` | Planta, frontal y lateral proyectados desde los sólidos, con las cotas principales. |
| `Bravo_Rover_G11.blend` | Rover montado, despiece de servicio y taller de 8 × 6 m con la trayectoria ROS registrada. Materiales, luces, cámaras y mallas editables. |
| `G11_*.png` | Cuatro renders Cycles a 1920 × 1080. El taller y la planta muestran geometría de simulación. |
| `inspeccion.json` | Geometría, masa y centro de gravedad estimados, holguras y comprobación de intersecciones. |

## Componentes dimensionados

| Conjunto | Base dimensional |
| --- | --- |
| Tracción | Dos Pololu 25D **#4863**, con motor de 12 V, reductora 20,4:1, eje D de Ø4 mm y encoder. Sus 979,62 cuentas por vuelta se parametrizarían en el equipo físico. [Motor y ficha](https://www.pololu.com/product/4863) |
| Ruedas | Cada llanta PETG recibe un cubo Pololu **#1997** Ø19 × 5 y cuatro tornillos M3. Los resaltes de la llanta retienen axialmente el neumático TPU. [Cubo y plano](https://www.pololu.com/product/1997/resources) |
| Apoyo trasero | Pololu **#2692**, bola Ø25,4 y conjunto de 29 mm de alto. El adaptador repite tres orificios M3 sobre un círculo Ø14. [Plano del apoyo](https://www.pololu.com/file/0J959/2692-dimensions.pdf) |
| Computación | Raspberry Pi 5 de 85 × 56 mm con patrón 58 × 49, disipador de perfil bajo y acceso frontal a Ethernet y USB. ESP32-DevKitC con cuna propia. [Raspberry Pi](https://pip.raspberrypi.com/categories/892-raspberry-pi-5) · [ESP32-DevKitC](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) |
| Drivers | Dos portadoras DRV8876 **#4036**, con cuna y espacio reservado para conectores. [Portadora](https://www.pololu.com/product/4036/specs) |
| Alimentación | Gens ace **GEA8503S80X3** de 58 × 30 × 22 mm, con bandeja, calces y paso para correa. El volumen del regulador DC/DC está reservado. [Ficha de la batería](https://gensace.de/de/collections/xml-online/products/gea8503s80x3) |
| Escáner | RPLIDAR A1M8, con patrón de soporte de 56 y 40 mm de ancho, 70 mm entre hileras y eje de giro en XY=(0,0). [Plano de Slamtec, página 16](https://wiki.slamtec.com/download/attachments/83066883/LD108_SLAMTEC_rplidar_datasheet_A1M8_v3.0_en.pdf?api=v2#page=16) |

Las formas de los componentes comerciales se modelaron a partir de sus fichas. El cableado de Blender representa el recorrido de montaje. El CAD reserva el volumen nominal de conectores, cuerpo, montaje y electrónica.

## Montaje y comprobaciones

1. Montar las escuadras de aluminio 5052 de 1,6 mm bajo la placa ASA y orientar los encoders hacia dentro. Los orificios laterales Ø3,3 están a ±8,5 mm del eje. El cubo queda por fuera de la brida.
2. Centrar las llantas PETG y probar un aro de TPU antes de imprimir ambos neumáticos. La holgura radial nominal es de 0,15 mm y el juego axial entre soporte y llanta es de 0,40 mm. El ajuste final depende de la contracción de la impresión.
3. Atornillar el adaptador y el apoyo trasero. Apoyar las tres ruedas en un plano para verificar el nivel de la placa. Colocar la batería con la correa y fijar las placas en las cunas y separadores.
4. Encajar la carcasa entre placas y cerrar con tornillos M3. Instalar el LiDAR en los cuatro separadores. El recorrido del cable pasa por el hueco de la tapa.

La comprobación CAD filtra los pares por cajas envolventes y calcula el volumen común de todos los pares candidatos. Se verifica la envolvente radial de 109,19 mm frente al radio de colisión simulado de 120 mm. El chasis queda 42 mm por debajo del plano óptico y los standoffs del sensor están por debajo de la banda de barrido. Masa y centro de gravedad son estimaciones a partir de volúmenes o masas nominales. Quedan por validar el ajuste real de las piezas impresas, la refrigeración, la autonomía y la electrónica del prototipo.

## Regeneración

Desde el repositorio, con Python capaz de importar FreeCAD 1.1.4 y sus módulos Part, MeshPart y TechDraw, más Blender 4.5 LTS.

```bash
python diseno/cad.py salidas/diseno
python diseno/plano.py salidas/diseno/Bravo_Rover_G11.FCStd salidas/diseno/G11_Plano.svg
blender -b --python-exit-code 1 -P diseno/blender.py -- \
  salidas/diseno/mallas.json salidas/taller-2/resultado.json salidas/diseno
```

Pasar `--gui` a `cad.py` antes de la carpeta de salida guarda los colores y la vista isométrica si FreeCAD dispone de pantalla. El Blender se genera desde las mallas del mismo CAD. El JSON de trayectoria del taller se obtiene con la misión ROS 2 o se abre desde el paquete de diseño.
