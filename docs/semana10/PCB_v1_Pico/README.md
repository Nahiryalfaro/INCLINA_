# INCLINA: placa base (Raspberry Pi Pico)

Placa de la consola INCLINA, el laberinto que se juega inclinando la consola (proyecto final IND474, UAI 2026).
Grupo: Nahiry Alfaro, Miguel Zelaya, Belén Hurtado y José Tomás Villavicencio.

La placa lleva la Raspberry Pi Pico en sockets, el socket del sensor GY-521 (MPU6050), el buzzer, los transistores
del buzzer y del motor, el divisor para medir la batería, los dos pulsadores (MENÚ y REINICIO) y los conectores JST XH
para la batería, el interruptor, la matriz 8x8 WS2812B, el motor vibrador y los botones externos (plan B).
Todo es THT y se suelda a mano. La placa mide 90 x 90 mm, tiene 2 capas (señales arriba y plano de GND abajo) y
4 agujeros M3.

## Estado

| Fase | Estado | Resultado |
| :--- | :--- | :--- |
| 0. Especificación | Lista | `ESPECIFICACION.md` |
| 1. Esquemático | Listo | ERC: 0 errores, 1 aviso excluido y explicado (AGND a GND) |
| 2. PCB | Listo | DRC: 0 errores, 0 sin conectar, paridad 0. 121 tramos, 499 mm de pistas, 0 vías |
| 3. Revisión | Por terminal lista; **falta la revisión con piezas reales** (ver abajo) | `DECISIONES.md` |
| 4. Fabricación | Generado | `fabricacion/INCLINA_gerbers.zip` |

Los 11 avisos del DRC son `lib_footprint_mismatch`: salen porque ampliamos los pads de algunas huellas para soldar
más fácil (anillo de 0.40 mm o más). Está explicado en `DECISIONES.md`.

## Carpetas

```
ESPECIFICACION.md   qué tiene que hacer la placa (la escribe el grupo)
DECISIONES.md       todo lo que se decidió en el camino y por qué
BOM.csv             lista de componentes de la placa
netlist.csv         todas las conexiones, pin por pin
INCLINA/            proyecto KiCad (.kicad_pro, .kicad_sch, .kicad_pcb) y verificacion/ (ERC, DRC, imágenes)
fabricacion/        Gerbers, taladros, zip para JLCPCB, mapa de taladros, hoja 1:1 para imprimir y esquemático en PDF
scripts/            scripts que generan todo de nuevo
datasheets/         hojas de datos y fotos que faltan (ver LEEME.md)
```

## Cómo regenerar todo

Desde esta carpeta, en orden (en Windows el "Python de KiCad" es `C:\Program Files\KiCad\9.0\bin\python.exe`):

```
python scripts/gen_esquematico.py          esquemático, proyecto y reglas DFM
python scripts/gen_listas.py               BOM.csv y netlist.csv
<Python de KiCad> scripts/gen_pcb.py       PCB: colocación, ruteo, plano de GND y serigrafía (unos 5 s)
python scripts/verificar.py INCLINA        ERC + DRC + paridad + DFM + imágenes (tiene que decir SIN ERRORES)
python scripts/gen_fabricacion.py          Gerbers, taladros, zip, hoja 1:1 y esquemático (pip install pypdf para
                                           que la hoja 1:1 quede centrada)
```

Antes de correr `verificar.py` o `gen_pcb.py`, cerrar KiCad (si no, la GUI se queda con una copia vieja).

## Pedido en JLCPCB

| Parámetro | Valor |
| :--- | :--- |
| Archivo | `fabricacion/INCLINA_gerbers.zip` |
| Base material | FR-4 |
| Layers | 2 |
| Dimensions | 90 x 90 mm (lo lee solo del zip) |
| PCB Qty | 5 (el mínimo) |
| PCB Thickness | 1.6 mm |
| PCB Color | Green |
| Silkscreen | White |
| Surface Finish | LeadFree HASL (HASL sin plomo) |
| Outer Copper Weight | 1 oz |
| Via Covering | Tented (igual no hay vías) |
| Remove Order Number | No |
| PCB Assembly | No (soldamos nosotros) |

### Revisar en el visor de Gerbers de JLCPCB antes de pagar

- [ ] Dice 2 capas y 90 x 90 mm.
- [ ] Se ven todas las capas: cobre arriba y abajo, máscara, serigrafía, contorno y taladros.
- [ ] El contorno está cerrado y con las esquinas redondeadas.
- [ ] Los 4 agujeros M3 aparecen sin cobre (NPTH) y la Pico tiene sus 40 agujeros.
- [ ] La capa de abajo es casi toda cobre (plano de GND).
- [ ] Se leen INCLINA v1.0 2026, MENÚ, REINICIO, BAT, SWITCH, MATRIZ, MOTOR y el `+` de J1.
- [ ] Taladros: 100 con cobre (0.8, 0.95, 1.0, 1.1 y 1.3 mm) y 4 sin cobre de 3.2 mm.
- [ ] Si el visor avisa que hay líneas de serigrafía finas (0.12 mm), es esperado: son las de las huellas de KiCad
      (ver `DECISIONES.md`, punto 28).

## Antes de pedir la placa (Fase 3 con piezas reales)

1. Imprimir `fabricacion/INCLINA_1a1.pdf` al **100 %** (sin "ajustar a la página") y medir que el cuadrado mida 90 mm.
2. Pegar la hoja en cartón y pinchar las patas de la Pico con sus sockets, los pulsadores, los XH y el GY-521.
3. Medir con calibre: filas de la Pico (17.78 mm), patas del buzzer (7.6 mm), el GY-521 (21 x 16 mm).
4. Confirmar que el transistor comprado es E-B-C mirando la cara plana.
5. Abrir el proyecto en KiCad y hacer Herramientas > Actualizar PCB desde el esquemático: no debe proponer cambios.

## Orden de soldadura

De lo más bajo a lo más alto, así la placa queda apoyada:

1. Resistencias R1 a R6 (no tienen polaridad).
2. Diodos D1 (1N5817) y D2, D3 (1N4148): la **banda** va al lado del pad cuadrado (cátodo).
3. Condensadores cerámicos C2 y C3.
4. Transistores Q1 y Q2: la cara plana como muestra la serigrafía.
5. Buzzer BZ1: el `+` al pad cuadrado.
6. Sockets 1x20 de la Pico: soldarlos **con la Pico puesta** para que queden derechos. Lo mismo con el socket 1x08 del
   GY-521.
7. Conectores JST XH (J1 a J6): cada uno girado igual que su contorno en la serigrafía (no todos miran hacia el
   mismo lado) y con el pin 1 en el pad cuadrado. En J1 el pin 1 es el `+` de la batería.
8. Electrolítico C1: la pata larga (+) al pad cuadrado.
9. Pulsadores SW1 y SW2.

### Primera prueba (sin la Pico ni el GY-521 puestos)

1. Con el multímetro en continuidad: VBAT contra GND **no** debe pitar (pads de J2.2 y J1.2). Puede sonar un
   instante mientras se carga C1; si suena todo el rato, hay un corto.
2. Conectar la batería cargada y encender: medir VBAT en J4.1 (3.5 a 4.2 V) y VSYS en el pin 39 del socket (0.3 V
   menos).
3. Apagar, poner la Pico y el GY-521, encender y cargar el programa de prueba.
