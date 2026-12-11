# INCLINA · carcasa lista para imprimir (versión 3)
Cuerpo 120 × 120 × 50 mm · con asas 200 × 172 mm · todo se imprime SIN SOPORTES.

## 1. Imprimir
Abrir los archivos de `STL_para_imprimir/` en el laminador (Cura, PrusaSlicer, Bambu Studio...).
Ya vienen girados en su posición y apoyados en la cama: no hay que rotarlos.

Ajustes sugeridos (PLA): capa 0,2 mm · 3 perímetros · relleno 20 % (asas 15 %, giroide) · soportes: NO.

| Orden | Archivo | Color | Nota |
|---|---|---|---|
| 2 | 02_base | amarillo | Pieza más alta (50 mm) |
| 3 | 03_tapa_boca_abajo | amarillo | La cara que toca la cama es la que se ve: difusor de 1 mm liso |
| 4 | 04_rejilla, 04b_marco_matriz | negro | |
| 5 | 05_tecla_menu, 06_tecla_start | amarillo / verde | Con borde (brim) |
| 6 | 07_asa_izq, 08_asa_der | amarillo (PLA) o TPU 95A | 80 × 172 mm |
| 7 | 09_deslizador, 10_perilla | rojo | Piezas chicas |
Colores según [`CMF.md`](CMF.md): la carcasa completa en PLA amarillo.
Todo cabe en camas de 180 × 180 mm o más.

## 2. Holguras del modelo
Entre piezas impresas que encajan se dejó 0,25 mm. Si algo no calza en su impresora, cambiar el número en
`modelo_parametrico/inclina_carcasa.py` (SW_PALANCA, SW_CARRERA, USB_W, DIFUSOR...) y correr
`python3 inclina_carcasa.py salida` y `python3 imprimir.py`.

## 3. Armar
1. Calentar y poner los insertos M3: 4 en los postes de la base y 2 en cada asa.
2. Atornillar las asas desde adentro de la base (4 × M3 × 8).
3. Pasar el deslizador desde adentro por la ranura de la pared derecha y pegar la perilla afuera (gota de pegamento).
4. Bajar la PCB a los postes cuidando que la palanca de SW3 entre en la horquilla del deslizador. 4 × M3 × 6.
5. Batería en su bolsillo, HW-668 y vibrador en sus marcos (doble faz). Cables con holgura.
6. Pantalla: marco abajo → matriz con los LED hacia arriba y la entrada V-G-DI hacia la muesca → rejilla → tapa.
   4 × M2 × 10 desde abajo del marco a las torretas de la tapa. Conectar el cable de la matriz a J1.
7. Cerrar la tapa dentro de la pared con 4 × M2 × 8 avellanados en las esquinas.

## 4. Modificar en Fusion 360
Archivo › Abrir › Abrir desde mi equipo › `STEP/INCLINA_ensamble.step` (cada pieza con su color; los componentes
electrónicos vienen en `componentes_referencia` y no se imprimen). El STEP trae sólidos sin historial: se editan
con modelado directo (Presionar/Tirar). Para cambios grandes, editar los parámetros del script.

## Protección de la pantalla
- La tapa va 3 mm bajo el borde de la pared: boca abajo, golpea el borde.
- Difusor de 1 mm apoyado cada 8 mm por la rejilla.
- La matriz queda encerrada entre rejilla y marco, atornillados a la tapa.
- Si se aprieta fuerte, el marco topa con la placa (1,4 mm) antes de que la matriz se doble.

## Medidas a confirmar con pie de metro
Palanca del interruptor (se usó un OS102011 de referencia: 2 mm de ancho, 2 mm de carrera, 4 mm sobre el cuerpo),
alto de la RP2350-Plus sobre la PCB, batería (envolvente 50 × 64 × 10).
