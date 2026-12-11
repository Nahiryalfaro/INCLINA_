# DECISIONES.md: supuestos y decisiones del agente

Formato: qué se decidió · por qué · qué pasa si está mal.

## Fase 0 (2026-10-14)

1. **Entorno.** Se generó y verificó con KiCad 9.0.8 (`kicad-cli` y `pcbnew` 9.0.8). Los archivos están en el
   formato de KiCad 9 (`kicad_sch` 20250114, `kicad_pcb` 20241229), así que abren en KiCad 9 y 10 (KiCad 10 los
   convierte al guardar). Las rutas de las librerías se buscan solas (variable `KICAD9_SYMBOL_DIR` o rutas de Windows).
2. **Huella `SW_PUSH-12mm` verificada** en el `.kicad_mod` oficial (duda 1 de la sección 11): pads "1" en (0, 0) y
   (12.5, 0); pads "2" en (0, 5) y (12.5, 5); pad 3.2 x 1.9 mm, taladro 1.3 mm. Sí están numerados 1, 1, 2, 2.
3. **Pads con anillo menor a 0.40 mm** en las huellas oficiales y cómo se amplían (sección 12 lo permite):

   | Huella | Oficial (pad / taladro / anillo) | En la placa |
   | :--- | :--- | :--- |
   | `RaspberryPi_Pico_Common_THT` | 1.6 / 1.0 / 0.30 | 1.8 (anillo 0.40) |
   | `SW_PUSH-12mm` | 3.2 x 1.9 / 1.3 / 0.30 | 3.2 x 2.2 (anillo 0.45) |
   | `PinSocket_1x08` | 1.7 / 1.0 / 0.35 | 1.9 (anillo 0.45) |
   | `JST_XH_B2B` | 1.7 x 2.0 / 1.0 / 0.35 | 1.9 x 2.0 (anillo 0.45) |
   | `JST_XH_B3B` | 1.7 x 1.95 / 0.95 / 0.375 | 1.9 x 1.95 (anillo 0.475) |
   | `TO-92_Inline_Wide` | 1.5 / 0.8 / 0.35 | 1.7 (anillo 0.45) |

   Resistencias, DO-35, condensadores (1.6 / 0.8), DO-41 (2.2 / 1.1) y buzzer (2.0 / 1.0) ya cumplen: sin cambio.
   Cada huella ampliada genera un aviso `lib_footprint_mismatch` en el DRC. Es esperado.
4. **Símbolos** copiados íntegros de las librerías oficiales: `MCU_Module:RaspberryPi_Pico`, `Device:R`, `C`,
   `C_Polarized`, `D`, `D_Schottky`, `Buzzer`, `Transistor_BJT:Q_NPN_EBC`, `Switch:SW_Push`,
   `Connector_Generic:Conn_01x02/03/08`, `Mechanical:MountingHole`, `power:GND`, `power:PWR_FLAG`. Los símbolos
   específicos `PN2222A`, `1N5817` y `1N4148` de KiCad derivan de otro símbolo (`extends`), por eso se usaron los
   genéricos con el valor escrito. *Si está mal:* nada eléctrico cambia; solo el nombre en el esquemático.
5. **Pinout de la Pico** tomado del símbolo de KiCad (número de pin = pin físico) y de la hoja de datos. No hay foto de
   nuestra Pico en `datasheets/`. *Riesgo bajo* (la Pico tiene un solo pinout), pero el grupo debe comparar con la
   serigrafía antes de la Fase 4.
6. **Separación entre filas de la Pico:** 17.78 mm nominal. *Pendiente medir con calibre.* Si no calza, los sockets
   no entran y hay que mover la fila derecha.

## Fase 1 (2026-10-14)

7. **El GY-521 se alimenta desde VBAT, no desde el 3V3 de la Pico.** El módulo trae regulador de 3.3 V (acepta de
   3 a 5 V) y sus pull-ups van a ese regulador. Además, el pin 3V3 de la Pico está por encima de los pines ADC, y
   llevarlo hasta el IMU cruzaba otras pistas. *Consecuencia:* para probar el IMU con la Pico conectada solo por USB
   hay que encender el interruptor (batería cargada).
8. **GND con símbolos `power:GND`** (no con etiquetas globales) porque la Pico tiene pines de potencia.
9. **AGND (pin 33) unido a GND.** La hoja de datos de la Pico dice que AGND puede ir a GND si el ADC no es crítico (aquí
   solo mide la batería). En el símbolo de KiCad, GND (pin 3) y AGND son "power output", y el ERC marca
   `pin_to_pin`. Se excluyó **ese aviso puntual** en el `.kicad_pro` (`erc_exclusions`, con comentario), igual que hacer
   clic derecho y "Excluir" en la GUI. `verificar.py` lo lista como 1 aviso.
10. **PWR_FLAG** en VSYS (la entrada VSYS de la Pico es "power input" y solo la alimenta D1) y en VBAT.
11. **No conectados:** pines sin uso de la Pico (sección 5) y J3.5, J3.6, J3.7. Los 6 GND ocultos del símbolo de la
    Pico están en el mismo punto que el pin 3, así que quedan unidos a GND.
12. **Valores:** los conectores llevan su función (BAT, SWITCH, MATRIZ, MOTOR, BOTONES, IMU_GY-521) y los pulsadores
    MENÚ y REINICIO, para que el esquemático se lea solo. `BOM.csv` los agrupa por pieza (`scripts/gen_listas.py`).
13. **Orden de J4:** 1 VBAT, 2 DIN, 3 GND (como las tiras de LED). El cable a la matriz se arma con ese orden.
14. **Divisor de batería** 100 k / 100 k con C3 de 100 nF: con 4.2 V entrega 2.1 V (bajo los 3.3 V del ADC) y
    consume 21 uA.
15. **R6 = 33 Ohm** para el buzzer: con una bobina de 16 a 42 Ohm la corriente queda entre 55 y 85 mA. Si suena muy
    fuerte o muy débil, se cambia R6 (no hay que tocar la placa).

## Resultado de la Fase 1

ERC: **0 errores**, 1 aviso excluido (decisión 9). `BOM.csv` y `netlist.csv` se generan con `scripts/gen_listas.py`.

## Fase 2 (2026-10-14)

16. **Colocación.** La Pico va arriba a la izquierda con el USB en el borde superior (se programa con la consola
    cerrada). Los bloques quedan a la derecha de la fila derecha de la Pico **en el mismo orden que sus pines**, de
    arriba hacia abajo: D1 (VSYS, pin 39), divisor de batería (GP28, pin 34), R3 de la matriz (GP26, pin 31), R1/Q1/BZ1
    del buzzer (GP22, pin 29), J3 del IMU (GP19, GP18, GP17) y el bloque del motor (GP16). Así las pistas salen en
    abanico sin cruzarse. Los conectores con cable (J1, J2, J4, J5) van en la franja derecha, fuera de la zona de la
    matriz, y J6 entre los dos pulsadores. Las posiciones están en `COLOCACION` de `scripts/gen_pcb.py`, que además
    comprueba al correr que los pines quedaron donde corresponde.
17. **Asignación de pines** (duda 2 de la sección 11): con la asignación de la especificación **todo se ruteó en F.Cu,
    sin vías**. No se cambió ningún pin.
18. **Ruteo** con `scripts/rutear.py` (A* en rejilla de 0.2 mm, preparado para 2 capas, adaptado del ejemplo del
    curso). Primero potencia: VBAT a 0.8 mm con un "tronco" guiado por el borde derecho (si no, VBAT encerraba a los
    conectores y la línea de la matriz daba una vuelta de 34 mm), VSYS a 0.6 mm. Después las señales a 0.3 mm, con
    reordenamiento cuando una red falla o se desvía; se comparan 12 soluciones y se guarda la de menor puntaje.
    Resultado: **121 tramos, 499 mm, 0 vías, 0 mm en B.Cu**. Tarda unos 5 s.
19. **Plano de GND** en B.Cu: separación 0.3 mm, alivios térmicos de 0.5 mm (se sueldan más fácil), ancho mínimo
    0.25 mm. La huella oficial de la Pico trae una zona prohibida bajo la antena de la Pico W y el plano la respeta.
20. **Sin pistas a menos de 3.5 mm de los agujeros M3** (cabeza del tornillo), en las dos capas.
21. **Serigrafía:** las referencias y los nombres de conectores se acomodan solos sin pisar pads ni otras líneas
    (`serigrafia()` en `gen_pcb.py`). Las referencias de H1-H4 van ocultas. Se borraron 12 trazos de serigrafía de SW1 y
    SW2 que quedaban encima de los pads ampliados. Se agregó `+` junto al pin 1 de J1 (polaridad de la batería), el
    contorno del GY-521 (21 x 16 mm aprox.: **medir el nuestro**) y la zona de la matriz en User.Drawings.
22. **Vista 3D:** la librería 3D de KiCad 9 no trae `SW_PUSH-12mm.step`; para la vista 3D, SW1 y SW2 usan el modelo
    del pulsador 12 x 12 de Würth (misma posición de pads). No cambia nada de la fabricación.
23. **`verificar.py` adaptado a KiCad 9:** `kicad-cli` 9 no tiene `pcb drc --refill-zones --save-board` ni
    `pcb export stats`. Con KiCad 9 el DRC usa el relleno de zonas guardado (`gen_pcb.py` rellena antes de guardar; si
    se mueve algo en la GUI, rellenar con la tecla B y guardar) y las estadísticas se leen del `.kicad_pcb`. Con KiCad 10
    hace lo mismo que el original.
24. **Avisos que quedan y por qué son aceptables:** DRC con 11 `lib_footprint_mismatch` (U1, SW1, SW2, J1 a J6, Q1,
    Q2) por los pads ampliados (decisión 3). ERC con 1 aviso excluido (decisión 9). Nada más.

## Fase 3 (2026-10-14): revisión por terminal

25. Verificado con `verificar.py`: ERC 0 errores, DRC 0 errores, 0 sin conectar, 0 errores de paridad, mínimos DFM
    escritos en el proyecto. Placa de 90.00 x 90.00 mm (estadísticas). `gen_pcb.py` comprueba la posición de los pines
    fijos (Pico, pulsadores) y el sentido de las piezas giradas.
26. **Pendiente para el grupo con las piezas reales, antes de pedir la placa:** imprimir `fabricacion/INCLINA_1a1.pdf`
    a escala 100 % y poner encima la Pico con sus sockets, los pulsadores, los conectores XH y el GY-521; medir la
    separación entre filas de la Pico (17.78 mm) y las patas del buzzer (7.6 mm); confirmar el pinout E-B-C del
    transistor comprado; abrir el proyecto en KiCad y ejecutar Herramientas > Actualizar PCB desde el esquemático
    (debe decir que no hay cambios).

## Cambio después de dibujar la carcasa (2026-10-14)

27. **Interruptor deslizante en vez de balancín KCD11 (especificación v1.1).** Al dibujar el interior de la carcasa,
    el balancín no cabe: bajo la PCB hay 8 mm libres y sobre la franja derecha están los conectores. El TP4056, la
    batería, el motor y un interruptor deslizante van en el piso, bajo la PCB, con aberturas en la pared derecha. Como
    el deslizante soporta 0.5 A, el firmware limita la matriz a 300 mA: el peor caso queda en 490 mA (hoja Energía del
    Excel). No cambia nada de la placa: el interruptor igual se conecta a J2.

## Revisión final (2026-10-15)

28. **Trazo de la serigrafía de las huellas.** Los textos que pusimos cumplen con JLCPCB (trazo de 0.15 mm o más y alto
    de 1.0 mm o más), pero las líneas que traen las huellas de la librería de KiCad son de 0.12 mm y JLCPCB recomienda
    0.15 mm. No las engrosamos: habría que modificar todas las huellas y cada una sumaría un aviso
    `lib_footprint_mismatch`. Lo peor que puede pasar es que algunas líneas salgan más finas; es solo estético y no
    afecta la fabricación del cobre.
29. **La matriz cuelga de la tapa.** La matriz va pegada bajo la rejilla (cinta doble contacto, o tornillos M2 si la
    matriz trae agujeros) y la rejilla va encajada en la tapa. Así la PCB no necesita agujeros para separadores, quedan
    16 mm libres entre la PCB y la matriz, y al sacar la tapa (desenchufando J4) se puede revisar la placa.
30. **Hoja 1:1 centrada y esquemático en PDF.** KiCad dibuja la placa en el origen y quedaba pegada a la esquina de la
    hoja, donde la impresora no imprime. `gen_fabricacion.py` ahora la centra en la hoja A4 (con pypdf) y además exporta
    `fabricacion/INCLINA_esquematico.pdf`. El BOM ya no repite notas en las filas agrupadas.
