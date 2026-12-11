# ESPECIFICACION.md: especificación de la PCB

Nombre del proyecto (sin espacios ni tildes, se usará como nombre de archivo): `INCLINA`

Autor: `Grupo INCLINA (Nahiry Alfaro, Miguel Zelaya, Belén Hurtado, José Tomás Villavicencio)`   Fecha: `2026-10-14`   Versión de la especificación: `1.1`

---

## 0. Entorno

| Dato | Valor |
| :--- | :--- |
| Sistema operativo | `Windows 11` (computadores del grupo). Los archivos se generaron y verificaron con KiCad 9.0.8 |
| Versión de KiCad y ruta de `kicad-cli` | `9.0.x: C:\Program Files\KiCad\9.0\bin\kicad-cli.exe` (los archivos también abren en KiCad 10.0) |
| Agente y modelo | `Claude (Opus 5.5) por terminal` |
| Fabricante y servicio | `JLCPCB, PCB de 2 capas, sin ensamblaje` |
| Fuentes autorizadas para descargar huellas que no estén en KiCad | `ninguna` (todo sale de la librería oficial de KiCad) |

## 1. Objetivo del circuito

Placa base de INCLINA, una consola de laberinto que se juega inclinándola, pensada para niños de 5 a 9 años. Una
Raspberry Pi Pico (montada en sockets) lee la inclinación con un módulo GY-521 (MPU6050) por I2C, dibuja el laberinto
en una matriz 8x8 de LEDs WS2812B (módulo rígido de 65 x 65 mm que va arriba de la placa, conectado por cable), hace
sonar un buzzer pasivo y activa un motor vibrador tipo moneda. Tiene dos pulsadores: MENÚ y REINICIO.
La energía viene de una batería LiPo de 1 celda que se carga con un módulo TP4056 USB-C. La batería, el cargador, el
interruptor, la matriz y el motor van fuera de la placa y se conectan con conectores JST XH.

```
[LiPo 3.7 V] -- [TP4056 USB-C] --J1--> [interruptor externo] --J2--> riel VBAT (3.5 a 4.2 V)
     VBAT --D1 (1N5817)--> VSYS --> [Raspberry Pi Pico] (regulador propio, 3.3 V interno)
     VBAT --> J4 --> [matriz 8x8 WS2812B]      Pico GP26 --R3--> DIN de la matriz
     VBAT --> J3 --> [GY-521 / MPU6050]         Pico GP19/GP18 <--I2C1--> SCL/SDA, GP17 <-- INT
     VBAT --R4/R5--> Pico GP28 (ADC2): mide la batería
     Pico GP22 --R1--> Q1 --> [buzzer pasivo]   Pico GP16 --R2--> Q2 --J5--> [motor vibrador]
     Pico GP14 <-- SW1 MENÚ      Pico GP15 <-- SW2 REINICIO      (J6: mismos botones, por cable, plan B)
```

## 2. Microcontrolador o módulo principal

| Dato | Valor |
| :--- | :--- |
| Modelo exacto (fabricante, variante, tensión, reloj) | Raspberry Pi Pico o Pico W (RP2040, 133 MHz, lógica 3.3 V), **con pines ya soldados** (tipo Pico H o con headers de fábrica). El WiFi de la Pico W no se usa |
| Cómo va montado | Enchufada en dos sockets hembra 1x20, paso 2.54 mm, soldados a la placa. La Pico se compra aparte y se puede sacar |
| Cara de la placa donde va y orientación | Cara **superior** (Top). El micro USB de la Pico queda hacia el **borde superior** (y = 0) para poder programarla con la consola cerrada |
| Paso de pines (pitch) | 2.54 mm |
| Separación entre filas **medida con calibre** | 17.78 mm nominal (0.7 in). **Pendiente: medir en nuestra Pico antes de pedir la placa** |
| Número de pines por fila y orden del pin 1 | 20 por fila. Pin 1 (GP0) arriba a la izquierda, mirando la placa con el USB hacia arriba. Fila izquierda: pines 1 a 20 de arriba hacia abajo. Fila derecha: pines 40 a 21 de arriba hacia abajo |
| Fuente del pinout que verificaste | Pinout oficial de la hoja de datos de la Pico (datasheets.raspberrypi.com/pico/pico-datasheet.pdf) y símbolo `MCU_Module:RaspberryPi_Pico` de KiCad. **Pendiente: foto de la serigrafía de nuestra Pico** en `datasheets/` |
| Pines que SÍ se pueden usar | GP0 a GP22, GP26, GP27, GP28. Se usan: GP14, GP15, GP16, GP17, GP18, GP19, GP22, GP26, GP28 (sección 5) |
| Pines PROHIBIDOS y por qué | VBUS (no se conecta: el USB de la Pico es solo para programar), 3V3_EN y RUN (si se dejan a GND la Pico se apaga), ADC_VREF (referencia interna del ADC), 3V3 (no se usa como fuente en esta placa). GP23, GP24, GP25 y GP29 no salen al header. En la Pico W, GP29 (medición interna de VSYS) se comparte con el WiFi, por eso la batería se mide con un divisor externo en GP28 |
| ¿El módulo ya trae regulador, USB y desacoplos? | Sí: regulador buck-boost RT6150 (VSYS de 1.8 a 5.5 V), USB y condensadores. La placa solo le entrega VSYS |
| Huella KiCad conocida | `Module:RaspberryPi_Pico_Common_THT` (40 pads THT, filas a 17.78 mm). Se amplían los pads de 1.6 a 1.8 mm (taladro 1.0 mm, anillo 0.40 mm) para soldar a mano. Esta modificación está autorizada |

## 3. Alimentación

| Dato | Valor |
| :--- | :--- |
| Fuente de energía y conector | Batería LiPo 1 celda 3.7 V 1000 mAh (formato 503450, aprox. 5 x 34 x 50 mm, con cables). Se carga con un módulo TP4056 USB-C con protección (DW01A). La salida OUT+/OUT- del módulo llega a **J1** (JST XH 2 pines). El interruptor externo se conecta a **J2** (JST XH 2 pines) |
| Tensión de entrada (rango) | 3.3 V (batería casi vacía; el firmware apaga a 3.5 V) a 4.2 V (batería llena) |
| Rieles necesarios y corriente | **VBAT** (3.5 a 4.2 V; el firmware corta a 3.5 V): matriz (limitada por software a 300 mA; sin límite podría pedir más de 1 A), buzzer (aprox. 80 mA), motor (aprox. 80 mA), GY-521 (aprox. 5 mA). **VSYS** (VBAT menos 0.3 V): Pico, aprox. 25 mA. Consumo promedio estimado del juego: 156 mA; peor caso 490 mA (ver Excel, hoja Energía) |
| ¿Hace falta regulador? | No. Se eliminó el elevador MT3608 de la semana 8: la Pico trae su regulador y la matriz WS2812B funciona entre 3.5 y 5.3 V. Con la matriz a VBAT, la señal de 3.3 V de la Pico alcanza el nivel alto de la matriz (0.7 x VDD = 2.9 V con 4.2 V) sin convertidor de nivel |
| Protecciones | D1 (Schottky 1N5817) entre VBAT y VSYS: cuando la Pico está conectada al USB, evita que el USB cargue la batería por VSYS. Protección de la batería (sobrecarga, sobredescarga, cortocircuito) en el módulo TP4056 |
| Capacitores de desacoplo | C1 470 uF 10 V (electrolítico) + C2 100 nF junto a J4, en la entrada de la matriz. C3 100 nF en la entrada del ADC (GP28). La Pico y el GY-521 ya traen los suyos |

## 4. Lista de componentes

| Ref | Cant. | Descripción / valor | Encapsulado | THT/SMD | Cara | Huella KiCad | Hoja de datos / enlace | Notas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| U1 | 1 | Raspberry Pi Pico o Pico W, con pines | Módulo 21 x 51 mm | THT | Top | `Module:RaspberryPi_Pico_Common_THT` | pico-datasheet.pdf | Va en 2 sockets hembra 1x20 (se compran aparte). Pads ampliados a 1.8 mm |
| J3 | 1 | Socket hembra 1x08 para módulo GY-521 (MPU6050) | 1x08, 2.54 mm | THT | Top | `Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical` | MPU-6000/6050 Product Specification | Pines: VCC, GND, SCL, SDA, XDA, XCL, AD0, INT. Pads 1.9 mm |
| J1, J2, J5 | 3 | Conector JST XH 2 pines, vertical | XH 2.50 mm | THT | Top | `Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical` | JST XH | J1 batería (desde TP4056), J2 interruptor, J5 motor. Pads 1.9 x 2.0 mm |
| J4, J6 | 2 | Conector JST XH 3 pines, vertical | XH 2.50 mm | THT | Top | `Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical` | JST XH | J4 matriz, J6 botones externos (plan B). Pads 1.9 x 1.95 mm |
| SW1, SW2 | 2 | Pulsador táctil 12 x 12 mm, 4 patas | 12 x 12 THT | THT | Top | `Button_Switch_THT:SW_PUSH-12mm` | genérico 12 x 12 | Pads "1" unidos internamente y "2" también. Pads ampliados a 3.2 x 2.2 mm |
| D1 | 1 | Diodo Schottky 1N5817 (20 V, 1 A) | DO-41 | THT | Top | `Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal` | 1N5817 | Cátodo (pin 1) a VSYS |
| D2, D3 | 2 | Diodo 1N4148 | DO-35 | THT | Top | `Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal` | 1N4148 | Diodos de rueda libre del buzzer y del motor |
| Q1, Q2 | 2 | Transistor NPN 2N2222A (P2N2222A) | TO-92 | THT | Top | `Package_TO_SOT_THT:TO-92_Inline_Wide` | P2N2222A | Pinout E-B-C (verificar en el que compremos). Pads 1.7 mm |
| R1, R2 | 2 | Resistencia 1 kOhm 1/4 W | Axial | THT | Top | `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal` | - | Base de Q1 y Q2 |
| R3 | 1 | Resistencia 330 Ohm 1/4 W | Axial | THT | Top | igual a R1 | - | Serie en la línea DIN de la matriz |
| R4, R5 | 2 | Resistencia 100 kOhm 1/4 W | Axial | THT | Top | igual a R1 | - | Divisor de la batería (VBAT/2 a GP28) |
| R6 | 1 | Resistencia 33 Ohm 1/4 W | Axial | THT | Top | igual a R1 | - | Limita la corriente del buzzer |
| C1 | 1 | Electrolítico 470 uF 10 V (o 16 V), 8 mm | Radial 8 mm, paso 3.5 | THT | Top | `Capacitor_THT:CP_Radial_D8.0mm_P3.50mm` | - | Altura máxima 12.5 mm |
| C2, C3 | 2 | Cerámico 100 nF | Disco, paso 5 mm | THT | Top | `Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm` | - | - |
| BZ1 | 1 | Buzzer pasivo 12 mm, patas a 7.6 mm | 12 x 9.5 mm | THT | Top | `Buzzer_Beeper:Buzzer_12x9.5RM7.6` | - | Pasivo (no activo). Verificar separación de patas |
| H1-H4 | 4 | Agujero de montaje M3 sin cobre | NPTH 3.2 mm | - | - | `MountingHole:MountingHole_3.2mm_M3` | - | Tornillos y separadores no van en la BOM de la placa |

Fuera de la placa (van en la lista de compras del proyecto, no en el esquemático): matriz 8x8 WS2812B rígida 65 x 65 mm,
batería LiPo 1000 mAh, módulo TP4056 USB-C con protección, interruptor deslizante (0.5 A), motor vibrador 1027 de 3 V,
2 sockets hembra 1x20, módulo GY-521, cables con conectores XH hembra, tornillos M3.

Regla para SMD: **no hay componentes SMD en esta placa.**

## 5. Conexiones (netlist funcional)

Los botones usan `INPUT_PULLUP` (pulsado = LOW), sin resistencias externas. El GY-521 ya trae pull-ups de 4.7 kOhm en
SCL y SDA y su propio regulador de 3.3 V, por eso se alimenta desde VBAT. El agente puede reasignar pines libres si lo
justifica, avisando y actualizando `netlist.csv`.

| Red | Desde (ref.pin) | Hasta (ref.pin) | Pin de la Pico | Tipo | Requisito |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VBAT_IN | J1.1 | J2.1 | - | potencia | 0.8 mm |
| VBAT | J2.2 | D1.2 (A), J4.1, J3.1, J5.1, C1.1 (+), C2.1, R4.1, R6.1, D3.1 (K) | - | potencia | 0.8 mm |
| VSYS | D1.1 (K) | U1.39 | VSYS | potencia | 0.6 mm |
| VBAT_ADC | R4.2, R5.1, C3.1 | U1.34 | GP28 / ADC2 | señal analógica | corta |
| LED_DIN_PICO | U1.31 | R3.1 | GP26 | señal | R3 cerca de la Pico |
| LED_DIN | R3.2 | J4.2 | - | señal | - |
| I2C_SCL | J3.3 | U1.25 | GP19 (I2C1 SCL) | señal | - |
| I2C_SDA | J3.4 | U1.24 | GP18 (I2C1 SDA) | señal | - |
| IMU_INT | J3.8 | U1.22 | GP17 | señal | - |
| BUZZ_PWM | U1.29 | R1.1 | GP22 | señal | - |
| BUZZ_B | R1.2 | Q1.2 (B) | - | señal | - |
| BUZZ_C | Q1.3 (C) | BZ1.2 (-), D2.2 (A) | - | potencia | 0.3 mm basta (80 mA) |
| BUZZ_V | R6.2 | BZ1.1 (+), D2.1 (K) | - | potencia | 0.3 mm basta |
| VIB_PWM | U1.21 | R2.1 | GP16 | señal | - |
| VIB_B | R2.2 | Q2.2 (B) | - | señal | - |
| VIB_C | Q2.3 (C) | J5.2, D3.2 (A) | - | potencia | 0.3 mm basta (80 mA) |
| BTN_MENU | SW1.1 | U1.19, J6.1 | GP14 | señal | - |
| BTN_REINICIO | SW2.1 | U1.20, J6.2 | GP15 | señal | - |
| GND | J1.2, J3.2, J4.3, J6.3, C1.2, C2.2, C3.2, R5.2, Q1.1 (E), Q2.1 (E), SW1.2, SW2.2 | U1.3, 8, 13, 18, 23, 28, 33 (AGND), 38 | GND | GND | plano continuo en B.Cu |

Pines sin uso de la Pico (marcar como no conectados): 1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 17, 26, 27, 30,
32, 35, 36, 37, 40. Pines sin uso de J3: 5 (XDA), 6 (XCL), 7 (AD0; el módulo ya lo deja a GND, dirección 0x68).

## 6. Mecánica y posiciones

| Dato | Valor |
| :--- | :--- |
| Dimensiones exteriores | 90 x 90 mm (va dentro de una carcasa impresa de 100 x 100 x 42 mm, con 5 mm de margen por lado) |
| Forma | Cuadrado con esquinas redondeadas. Sin DXF |
| Radio de esquinas | 4 mm |
| Origen de coordenadas | Esquina superior izquierda = (0, 0); X hacia la derecha, Y hacia abajo (convención de KiCad) |
| Agujeros de montaje | 4 x NPTH 3.2 mm (M3) en (4.5, 4.5), (85.5, 4.5), (4.5, 85.5), (85.5, 85.5) |
| Altura máxima de componentes | 15 mm bajo la matriz (la matriz va pegada bajo la rejilla de la tapa y queda 16 mm sobre la PCB). Fuera de la zona de la matriz: 20 mm |
| Zonas prohibidas (keep-out) y por qué | Zona de la matriz: x de 12.5 a 77.5, y de 3 a 68 (se permiten componentes de hasta 15 mm; los conectores con cable van fuera de esta zona). Sin pistas en F.Cu a menos de 3.5 mm del centro de cada agujero (cabeza del tornillo M3) |
| Espesor de placa | `1.6 mm` |

Posiciones fijas. Los pulsadores usan el **origen de la huella `SW_PUSH-12mm`** (pad 1 de arriba a la izquierda); el
centro del botón queda en (+6.25, +2.5) respecto a ese origen. La Pico usa su **pad 1**. Nada de esto se mueve:

| Ref | x (mm) | y (mm) | Rotación (°) | Cara | Por qué es fija |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SW1 (MENÚ) | 23.75 | 77.5 | 0 | Top | Botón izquierdo de la tapa: centro en (30, 80) |
| SW2 (REINICIO) | 53.75 | 77.5 | 0 | Top | Botón derecho de la tapa: centro en (60, 80) |
| U1 (Pico) | 13.11 | 2.87 (pad 1) | 0 | Top | USB hacia el borde superior; filas en x = 13.11 y x = 30.89 |
| H1-H4 | ver arriba | | - | - | Calzan con los postes de la base impresa |

Los conectores J1, J2, J4 y J5 van en la franja derecha (x mayor que 78), fuera de la zona de la matriz, cerca de la
pared donde van el cargador y el interruptor. J6 va entre SW1 y SW2.

## 7. Fabricante y reglas de diseño (DFM)

| Parámetro | Mi valor | Mínimo del fabricante (JLCPCB 2 capas) |
| :--- | :--- | :--- |
| Número de capas | 2 | - |
| Ancho mínimo de pista (señal) | 0.20 mm (usamos 0.30 mm) | 0.127 mm |
| Ancho de pistas de potencia | 0.80 mm VBAT y VBAT_IN, 0.60 mm VSYS | - |
| Separación mínima cobre-cobre | 0.20 mm | 0.127 mm |
| Vía: diámetro / taladro | 0.80 / 0.40 mm (mínimo permitido 0.60 / 0.30) | 0.45 / 0.20 mm |
| Anillo anular THT (soldadura manual) | ≥ 0.40 mm | 0.15 mm |
| Cobre a borde de placa | 0.30 mm | 0.20 mm |
| Agujero a agujero | 0.25 mm | - |
| Serigrafía: trazo / alto de texto | 0.15 / 1.0 mm | 0.15 mm |
| Acabado superficial | HASL sin plomo | - |
| Color de máscara | Verde | - |
| ¿Ensamblaje SMT por el fabricante? | No | - |

## 8. Estrategia de ruteo

| Dato | Valor |
| :--- | :--- |
| Capa de señales preferente | F.Cu (señales y potencia) |
| Plano de masa | B.Cu continuo. Los pads THT de GND se unen al plano directamente |
| ¿Se permiten vías? | Solo si una red no se puede rutear en F.Cu. Máximo aproximado: 6, con tramos cortos en B.Cu para no cortar el plano |
| Ancho de pistas | Señales 0.30 mm; VBAT y VBAT_IN 0.80 mm; VSYS 0.60 mm |
| Redes críticas | VBAT (corriente de la matriz, hasta 1 A): 0.80 mm y C1 junto a J4. VBAT_ADC corta |
| ¿Se permite autorouter? | Sí, un router A* propio en `scripts/` (como el ejemplo del curso), F.Cu primero y B.Cu solo como último recurso |
| ¿Puede el agente reasignar pines libres? | Sí, avisando y actualizando `netlist.csv` y `DECISIONES.md` |
| Ángulos permitidos | `45° y 90°` |

## 9. Serigrafía y marcas

- F.SilkS: `INCLINA v1.0 2026` e `IND474 UAI` en el borde inferior; `MENÚ` y `REINICIO` bajo los pulsadores; nombre de
  cada conector (BAT, SWITCH, MATRIZ, MOTOR, BOTONES, IMU); `USB` junto al borde superior sobre la Pico; contorno del
  módulo GY-521 para saber hacia qué lado va; `+` junto al pin 1 de J1.
- Alto 1.0 mm, trazo 0.15 mm (o más grande donde quepa).
- Las líneas de las huellas de la librería de KiCad quedan como vienen (trazo de 0.12 mm). Ver `DECISIONES.md`, punto 28.
- Zona de la matriz (65 x 65 mm) dibujada en la capa User.Drawings como referencia (no se fabrica).

## 10. Entregables que espero del agente

- [x] Proyecto KiCad completo (`.kicad_pro`, `.kicad_sch`, `.kicad_pcb`) que abre sin errores en KiCad 9.0 y 10.0.
- [x] ERC y DRC con 0 errores, con los mínimos DFM de la sección 7 escritos en el proyecto.
- [x] `BOM.csv`, `netlist.csv`, `DECISIONES.md`, `README.md` del proyecto.
- [x] Imágenes de verificación (`verificacion/`).
- [x] Paquete de fabricación (`fabricacion/*.zip`) cuando el grupo apruebe la Fase 3.
- [x] Scripts reproducibles en `scripts/` para generar esquemático y PCB.

## 11. Decisiones ya tomadas y preguntas abiertas

Decisiones que ya tomamos y no queremos discutir:

- Raspberry Pi Pico (o Pico W) en vez del Arduino Nano de la semana 8, en sockets para poder sacarla.
- Sin elevador MT3608: todo funciona directo desde la LiPo (ver sección 3).
- Matriz rígida de 65 x 65 mm, conectada por cable a J4.
- Solo componentes THT. Pedido a JLCPCB solo de PCB desnudo.
- Botones soldados en la placa (con émbolo impreso hasta la tapa) y J6 en paralelo por si el émbolo no funciona y hay
  que usar pulsadores de panel.

Dudas para la Fase 0:

- ¿La huella `SW_PUSH-12mm` oficial tiene los pads numerados 1, 1, 2, 2 como suponemos? Confírmalo leyendo el `.kicad_mod`.
- ¿Se puede rutear todo en F.Cu sin vías con esta asignación de pines? Si no, propón otra.

## 12. Restricciones adicionales para el agente

- No usar componentes SMD. No cambiar las posiciones fijas de la sección 6.
- No descargar nada de internet. Todo sale de las librerías oficiales de KiCad.
- Solo se permite modificar las huellas oficiales para ampliar pads (anillo ≥ 0.40 mm), y hay que anotarlo en `DECISIONES.md`.
- Los scripts que generen el esquemático y el PCB deben poder ejecutarse de nuevo y dar el mismo resultado.
