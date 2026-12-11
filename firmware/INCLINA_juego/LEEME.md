# INCLINA · firmware del juego

## Cargar el juego en la consola (Arduino IDE 2)
1. Archivo › Preferencias › "URLs adicionales de gestor de placas":
   https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
2. Herramientas › Placa › Gestor de placas: instalar **Raspberry Pi Pico/RP2040/RP2350** (Earle F. Philhower).
3. Herramientas › Placa: **Waveshare RP2350 Plus**.
4. Abrir `INCLINA_juego.ino` (las otras pestañas se abren solas; la carpeta debe llamarse INCLINA_juego).
5. Conectar el USB-C y elegir el puerto. Si no aparece: desconectar, mantener BOOT, conectar y soltar.
6. Subir (flecha →). Abrir el Monitor Serie a 115200 para ver mensajes.

## Antes de subir: config.h
- `USAR_MATRIZ 0` dibuja el juego en el Monitor Serie (sirve sin matriz). Con la matriz conectada: `1`
  e instalar la librería **FastLED** (Herramientas › Administrar bibliotecas).
- La dirección del sensor ya no se ajusta aquí: se hace con la **calibración guiada** (ver abajo).
- `DIAGNOSTICO 1` imprime el sensor en el Monitor Serie cada 200 ms (para revisar si está bien).
- Si los LEDs van en zigzag (se ve con el comando `m` de prueba_inclina): `MATRIZ_ZIGZAG 1`.
- Si rojo y verde salen cambiados: `ORDEN_COLOR RGB`.

## Matriz y energía (ya configurado)
- Matriz Afel 8 × 8 WS2812B = 64 píxeles (`MATRIZ_ANCHO`, `MATRIZ_ALTO`); niveles de 8 × 8.
- Se alimenta del riel de 5 V del HW-668 (ajustado a 5,0 V): con solo USB y SW3 en OFF la matriz no enciende.
- Brillo 40/255 y tope de 500 mA: FastLED baja el brillo solo si una imagen pediría más corriente.
- Batería LiPo 3000 mAh, medida cada 5 s por GP26:
  - bajo 3,40 V: parpadea un LED rojo en la esquina;
  - bajo 3,25 V: modo ahorro (brillo 15, tope 250 mA);
  - bajo 3,10 V (15 s seguidos): el juego se pausa y solo parpadea una batería roja. Cargar por USB-C;
    vuelve solo cuando la batería pasa 3,35 V.
  - sin batería (solo USB) no avisa nada.

## Cómo se juega
- **Menú** (todo con botones, sin inclinar):
  - el número grande es el nivel elegido y su color indica el modo
    (azul = clásico, naranjo = contrarreloj, morado = a oscuras);
  - **toque MENÚ**: siguiente nivel (solo los desbloqueados; después del último vuelve al 1);
  - **mantener MENÚ** (casi 1 s): cambia el modo y se ve su letra (C, T u O);
  - **toque START**: jugar;
  - **mantener START 3 s**: calibración guiada del sensor;
  - **MENÚ + START juntos 3 s**: borrar el progreso.
- Antes de cada nivel aparece su número. Se gana llevando la bolita (blanca) a la meta (verde).
- MENÚ vuelve al menú en cualquier momento.

## Calibración guiada del sensor (hacerla una vez, con la consola armada)
Primero la pantalla tiene que verse derecha (el número del menú bien leído; si no, `ROTAR_PANTALLA`).
1. En el menú, mantener START 3 s. Aparece un cuadrado amarillo: dejar la consola **plana** y tocar START.
2. Aparece una flecha a la derecha: **inclinar hacia la derecha**, mantener y tocar START.
3. Aparece una flecha hacia abajo: **inclinar hacia uno** (abajo), mantener y tocar START.
4. Prueba: la bolita sigue la inclinación. Si va bien, START guarda; si no, MENÚ cancela y se repite.
La calibración queda guardada: ya no importa cómo se encienda la consola.

## Cambiar o agregar niveles
`niveles.h`: cada nivel son 8 filas de 8 letras. `#` muro, `.` libre, `S` salida, `M` meta.
Para agregar uno, súmalo a la lista y sube `NUM_NIVELES`. Revisar que haya camino de S a M.
