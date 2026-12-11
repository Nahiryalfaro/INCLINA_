# INCLINA · Consola de laberinto para niños

**IND474 Desarrollo de Productos Físicos · Universidad Adolfo Ibáñez · 2026**
Grupo: Nahiry Alfaro · Miguel Zelaya · Belén Hurtado · José Tomás Villavicencio

INCLINA es una consola de 120 × 120 × 50 mm con asas tipo volante. El niño la inclina y una bolita de luz recorre un
laberinto en una matriz LED de 8 × 8. Tiene 10 niveles, 3 modos de juego, sonido y vibración, y guarda el progreso.

![INCLINA](cad/renders/01_heroe.png)

**Modelo 3D en Fusion 360:** [INCLINA_ensamble](https://alumnos27020.autodesk360.com/g/shares/SH3a9e9QT2649a137be20b8795fa25c92aa9)

---

## Contenido

| Carpeta o archivo | Qué hay |
| --- | --- |
| [`hardware/`](hardware/) | Proyecto KiCad de la placa v2.0, BOM con MPN, netlist, puesta en marcha (`BRINGUP.md`) y cambios sobre la placa (`CAMBIOS.md`) |
| [`firmware/`](firmware/) | Código del juego, programa de prueba, archivos `.uf2` listos y archivo de pines (`PINES.md`) |
| [`cad/`](cad/) | Enlace al modelo de Fusion 360, STEP, STL por pieza, planos, renders y ficha `CMF.md` |
| [`experiencia/`](experiencia/) | Perfil de usuario y protocolo de la prueba con 5 personas |
| [`docs/`](docs/) | Presentación, guía de pruebas y soldadura, ficha de la matriz y entregable de la semana 10 |
| [`DECISIONES.md`](DECISIONES.md) | Trazabilidad: decisión → requisito → razón |

## 1. Perfil de usuario

| | |
| --- | --- |
| **Quién** | Niños y niñas de 5 a 9 años. Muchos de 5 aún no leen |
| **Dónde** | En la casa, en el auto o en una sala de espera, en ratos de 10 a 20 minutos |
| **Qué usan hoy** | El celular o la tablet de un adulto, que no es suyo y se rompe si se cae |
| **Qué necesitan** | Un juego propio, que enciendan y entiendan sin ayuda y que aguante caídas |
| **Mano** | Palma de 60 a 68 mm de ancho (8 a 10 años; menor a los 5) y alcance del pulgar de ≈ 39 mm |

Ejemplo: una niña de 7 años que viaja 20 minutos en auto al colegio. Hoy juega en el celular de su mamá; quiere algo
suyo que pueda prender y usar sola.

## 2. Requerimientos y requisitos

| # | Requerimiento (palabras del usuario) | Requisito | Valor de diseño |
| --- | --- | --- | --- |
| R1 | “Que lo pueda agarrar bien” | Asa que calce con una palma de 60 a 68 mm | Tramo recto de 60 mm, asa de 20 × 18 mm |
| R2 | “Que lo pueda prender solo” | Interruptor que se encuentra sin mirar | Perilla deslizante roja en la pared derecha |
| R3 | “Que no se rompa si se cae” | Pantalla hundida bajo el borde | 3 mm |
| R4 | “Que se vea la bolita” | Celda iluminada | 8 × 8 mm por LED, difusor de 1 mm |
| R5 | “Saber qué botón es cuál” | Teclas distinguibles sin texto | Íconos en relieve y dos colores |
| R6 | “Que dure harto” | Autonomía jugando | ≈ 4 h con LiPo de 3000 mAh |
| R7 | “Que no se abra” | Apertura solo con herramienta | 4 tornillos M2 avellanados |

Cada decisión de diseño apunta a uno de estos requisitos en [`DECISIONES.md`](DECISIONES.md).

## 3. Cómo funciona

```
LiPo 3000 mAh ─J3─ SW3 ─┬─J5─ RP2350-Plus (conector de batería MX1.25; se carga por su USB-C)
                        ├─J4─ HW-668 elevador (5,0 V) ─ +5V ─ C1, U3, matriz (J1), vibrador (J2), buzzer
                        └─ R3/R4 100k/100k ─ GP26 (medición de batería)
RP2350-Plus GP2 ─ U3 SN74AHCT125 (3,3 → 5 V) ─ R1 330 Ω ─ J1 DIN de la matriz
GP4/GP5 ─ I2C ─ GY-521 (MPU6050)      GP14 MENÚ · GP15 START      GP16 vibrador · GP17 buzzer
```

Pines completos en [`firmware/PINES.md`](firmware/PINES.md).

## 4. Placa y puesta en marcha

PCB **INCLINA v2.0** de 90 × 90 mm, 2 capas, toda de agujero pasante (THT), fabricada en JLCPCB. Proyecto en
[`hardware/INCLINA/`](hardware/INCLINA/) (ERC sin errores; DRC 0 errores, 0 sin conectar, paridad 0); especificación en [`hardware/ESPECIFICACION.md`](hardware/ESPECIFICACION.md)
y decisiones de la placa en [`hardware/DECISIONES_PCB.md`](hardware/DECISIONES_PCB.md). Procedimiento y registro en
[`hardware/BRINGUP.md`](hardware/BRINGUP.md); diferencias entre el diseño y la placa montada en
[`hardware/CAMBIOS.md`](hardware/CAMBIOS.md). La primera placa, con Raspberry Pi Pico, quedó como historial en
[`docs/semana10/`](docs/semana10/).

| Punto de prueba | Valor de diseño |
| --- | --- |
| +5V en J1 (salida HW-668) | 5,0 V ± 0,1 |
| 3,3 V en el GY-521 | 3,3 V ± 0,1 |
| Corriente en el menú | menos de 150 mA |
| Corriente jugando (tope de la matriz) | menos de 600 mA |

## 5. Montaje

1. Soldar la placa en el orden de [`docs/INCLINA_pruebas_y_soldadura.pdf`](docs/INCLINA_pruebas_y_soldadura.pdf):
   primero lo más bajo (resistencias, diodo), luego pulsadores, conectores y C1 (respetar polaridad).
2. **Antes de conectar la matriz**, ajustar el HW-668 a **5,0 V** con su tornillo, midiendo con multímetro.
3. **Antes de conectar la RP2350-Plus a la batería**, medir la polaridad del cable de J5: el + debe marcar +3,7 V.
4. Conectar la matriz a J1: V → +5V, G → GND, DI → DIN ([`docs/INCLINA_matriz_ficha_conexion.pdf`](docs/INCLINA_matriz_ficha_conexion.pdf)).
5. Imprimir las piezas 02 a 10 de `cad/STL_para_imprimir/` (ajustes en [`cad/LEEME.md`](cad/LEEME.md)).
6. Base: batería en su bolsillo, PCB sobre 4 postes M3 con inserto térmico, HW-668 bajo la PCB.
7. Tapa: matriz entre rejilla y marco con 4 M2 × 10; teclas en sus tubos guía; asas con 2 M3 cada una.
8. Cerrar con 4 tornillos M2 avellanados.

> **Ojo con los botones al cerrar.** Al atornillar la tapa hasta el fondo, las teclas MENÚ y START quedan
> apretando los pulsadores todo el tiempo y el juego no responde bien. En el prototipo la tapa quedó **un poco
> suelta** (tornillos sin apretar del todo) para que las teclas tengan juego. Hay que **reajustar los botones**:
> acortar las teclas impresas (o el tubo guía) cerca de 1 mm, o poner separadores bajo los postes de la PCB, hasta
> que con la tapa bien apretada las teclas no presionen solas y se sienta el “clic” al apretarlas. Ver el cambio 9
> en [`hardware/CAMBIOS.md`](hardware/CAMBIOS.md).

## 6. Cómo compilar y cargar el juego

**Opción A, sin instalar nada:** con SW3 en OFF, mantener **BOOT**, conectar el USB-C y soltar BOOT. Aparece la
unidad **RP2350**; arrastrar `firmware/uf2/INCLINA_juego_con_matriz.uf2`. La placa se reinicia sola con el juego.

**Opción B, Arduino IDE 2:**
1. Archivo › Preferencias › URL adicional:
   `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json`
2. Gestor de placas: instalar **Raspberry Pi Pico/RP2040/RP2350** (Earle F. Philhower, III).
   No usar “Arduino Mbed OS RP2040”: con ese falta `EEPROM.h`.
3. Gestor de bibliotecas: instalar **FastLED** (Daniel Garcia).
4. Abrir `firmware/INCLINA_juego/INCLINA_juego.ino` (la carpeta debe llamarse igual que el `.ino`).
5. Herramientas › Placa › **Waveshare RP2350 Plus**; elegir el puerto (COM en Windows, `/dev/cu.usbmodem…` en Mac).
6. La primera vez, entrar en modo BOOT (Opción A) y elegir el puerto **UF2 Board**; después aparece un puerto COM.
7. Verificar ✓ y Subir →. Monitor Serie a **115200** para ver los mensajes (debe decir “Sensor responde”).

Ajustes en `config.h`: `USAR_MATRIZ`, `BRILLO` (25), `ROTAR_PANTALLA` y `ESPEJO_PANTALLA` (orientación de la imagen),
la velocidad de la bolita (`UMBRAL_INCLINACION`, `PASO_LENTO_MS`, `PASO_RAPIDO_MS`), `TIEMPO_CONTRARRELOJ_MS`,
`DIAGNOSTICO` (imprime el sensor) y `CORTE_POR_BATERIA`. La orientación del sensor **no** se ajusta aquí: se hace con
la calibración guiada (sección 7).

Si al verificar aparece `call of overloaded 'max' is ambiguous`, es una versión de FastLED más nueva que la
probada: el código de este repositorio ya lo evita; si persiste, instalar FastLED **3.9.20**.

## 7. Cómo se juega

Todo se controla con dos botones; las instrucciones completas están en
[`firmware/INCLINA_juego/LEEME.md`](firmware/INCLINA_juego/LEEME.md).

**Menú** (no se inclina nada): el número grande es el nivel y su color el modo (azul Clásico, naranjo
Contrarreloj, morado A oscuras). Abajo, un punto por cada nivel desbloqueado (blanco = el elegido).

| Acción | Qué hace |
| --- | --- |
| Toque MENÚ | Siguiente nivel desbloqueado |
| Mantener MENÚ (≈ 1 s) | Cambia el modo (se ve su letra C, T u O) |
| Toque START | Jugar |
| Mantener START 3 s | Calibración guiada del sensor |
| MENÚ + START juntos 3 s | Borra el progreso (vuelve al nivel 1) |
| MENÚ durante el juego | Vuelve al menú |

**Jugando:** inclinar la consola mueve la bolita (blanca) por el laberinto hasta la meta (verde); más inclinación,
más rápido. Al chocar un muro suena y vibra. Hay 10 niveles y tres modos: Clásico, Contrarreloj (los muros pasan de
azul a rojo a medida que se acaba el tiempo) y A oscuras (solo se ven los muros cerca de la bolita). Una esquina
roja parpadeando avisa batería baja.

### Calibración guiada del sensor (una vez, con la consola armada)

Le enseña al juego cómo quedó montado el sensor dentro de la caja; queda guardada aunque se apague.
Antes, la pantalla debe verse derecha (si no, `ROTAR_PANTALLA`).

1. En el menú, mantener START 3 s. Aparece un cuadrado amarillo: dejar la consola **plana** y tocar START.
2. Flecha a la derecha: **inclinar a la derecha**, mantener y tocar START.
3. Flecha hacia abajo: **inclinar hacia uno** (hacia los botones) y tocar START.
4. Prueba: la bolita sigue la inclinación. START guarda; MENÚ cancela y se repite.

Calibrar con la tapa puesta y moviendo **toda** la consola: el sensor está en la base y la pantalla en la tapa.
Repetirla solo si se desarma o se mueve el sensor.

## 8. Observaciones y limitaciones del prototipo

**Teclas y cierre de la caja.** Con la tapa atornillada a fondo, las teclas MENÚ y START quedaban presionando los
pulsadores, por lo que el prototipo se presentó con la tapa levemente suelta. Es un problema de tolerancia
entre el largo de las teclas impresas, el tubo guía y la altura de la PCB, y se corrige en la próxima iteración
(sección 5 y cambio 9 de [`hardware/CAMBIOS.md`](hardware/CAMBIOS.md)).

**Funcionamiento autónomo con batería.** No logramos que la consola funcionara de forma confiable con la
batería sola: con el cable USB conectado el juego corre correctamente, pero al desconectarlo no siempre se
mantiene en funcionamiento. No alcanzamos a aislar la causa dentro del plazo del curso. Las hipótesis que
manejamos, en orden de probabilidad, son:

1. el camino de energía de la RP2350-Plus desde la batería (cable de J5 hacia su conector MX1.25: contacto o
   polaridad);
2. el estado de carga o la capacidad real de la batería LiPo;
3. la caída de tensión en el interruptor SW3, cuyo modelo está especificado para 100 mA, bajo el consumo de la
   matriz;
4. un daño parcial en la etapa de alimentación de la placa, asociado al incidente registrado en
   [`hardware/BRINGUP.md`](hardware/BRINGUP.md).

Para cerrarlo, el siguiente paso es medir con la consola desconectada del USB la tensión de la batería, la de J5,
VSYS (pin 39) y 3V3 (pin 36) de la RP2350-Plus y la salida del HW-668 (tabla en `BRINGUP.md`), y reemplazar SW3 por
un interruptor de al menos 1 A. Lo registramos como una limitación del prototipo y como aprendizaje para la
siguiente versión: validar la alimentación con batería como prueba aislada antes de integrar la placa en la caja.

## 9. Bibliografía

- Ulrich, K. T., Eppinger, S. D. y Yang, M. C. (2020). *Product Design and Development* (7.ª ed.). McGraw-Hill.
- Osorio, C. (2010). *Prototipos de inspiración, evolución y validación*.
- Lim, Y., Stolterman, E. y Tenenberg, J. (2008). The anatomy of prototypes. *ACM TOCHI*, 15(2).
- Norman, D. A. (2004). *Emotional Design*. Basic Books.
- Rams, D. *Ten principles for good design*. Vitsœ.
- Chatzioglou et al. (2024). *Anatomy & Cell Biology*.
- Parhi, P., Karlson, A. K. y Bederson, B. B. (2006). Target size study for one-handed thumb use on small touchscreen devices. *MobileHCI*.
- White, E. (2024). *Making Embedded Systems* (2.ª ed.). O’Reilly.
- Ganssle, J. (2008). *The Art of Designing Embedded Systems* (2.ª ed.). Newnes.
- Thompson, R. (2007). *Manufacturing Processes for Design Professionals*. Thames & Hudson.
- Hallgrimsson, B. (2012). *Prototyping and Modelmaking for Product Design*. Laurence King.
- Redwood, B., Schöffer, F. y Garret, B. (2017). *The 3D Printing Handbook*. 3D Hubs.
- Hojas de datos: Raspberry Pi RP2350, Waveshare RP2350-Plus, Worldsemi WS2812B, Texas Instruments SN74AHCT125, InvenSense MPU-6050.
