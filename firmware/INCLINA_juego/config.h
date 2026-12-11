// config.h — todo lo que se puede ajustar sin tocar el resto del código
#pragma once

// ---- ¿Hay matriz conectada? ----
// 0 = el juego se dibuja en el Monitor Serie (115200) con letras
// 1 = el juego se dibuja en la matriz (necesita la librería FastLED)
#define USAR_MATRIZ 1

// ---- Pines de la PCB INCLINA v2.0 ----
#define PIN_LED_DATA 2
#define PIN_SDA      4
#define PIN_SCL      5
#define PIN_MENU     14
#define PIN_START    15
#define PIN_VIBRA    16
#define PIN_BUZZER   17
#define PIN_VBAT     26

// ---- Matriz ----
#define MATRIZ_ANCHO 8     // matriz Afel 8 x 8 WS2812B = 64 píxeles
#define MATRIZ_ALTO  8
#define NUM_LEDS     (MATRIZ_ANCHO * MATRIZ_ALTO)
#define BRILLO       25    // 0 a 255
#define TOPE_MA      300   // límite de corriente de la matriz a 5 V (requisito R7). 64 LED en blanco
                           // pedirían ~3,5 A: FastLED baja el brillo solo para no pasar de aquí.
                           // El HW-668 entrega hasta 2 A, así que 500 mA deja margen.
#define MATRIZ_ZIGZAG 0    // 1 si la matriz va en zigzag (lo dice el comando m de prueba_inclina)
#define ORDEN_COLOR  GRB   // si rojo y verde salen cambiados, poner RGB
#define ROTAR_PANTALLA 0   // gira la imagen: 0 = sin giro, 1 = 90°, 2 = 180°, 3 = 270°.
                           // Si la C del menú se ve como U o ∩, probar 1; si sigue girada, probar 3.
#define ESPEJO_PANTALLA 0  // 1 si la imagen sale como en un espejo (la C abre hacia la izquierda)

// ---- Sensor ----
// La orientación real del sensor la aprende la CALIBRACIÓN GUIADA (mantener START 3 s en el menú)
// y queda guardada. Estos tres valores solo se usan si nunca se ha calibrado.
#define INTERCAMBIAR_XY 0
#define INVERTIR_X      0
#define INVERTIR_Y      0
#define I2C_HZ          100000  // 100 kHz: más lento pero más estable con cables
#define FILTRO_SENSOR   0.20f   // 0 a 1: más bajo = más suave (y algo más lento)
#define G_MIN           0.70f   // lecturas cuyo total no está entre G_MIN y G_MAX se descartan
#define G_MAX           1.30f   // (golpes, vibrador o un dato malo por el cable)
#define PAUSA_VIBRA_MS  120     // el sensor no se lee mientras vibra el motor y un poco después
#define DIAGNOSTICO     0       // 1 = imprime el sensor en el Monitor Serie cada 200 ms

// ---- Botones ----
#define MANTENER_MS     800     // mantener MENÚ = cambiar modo
#define LARGO_MS        3000    // mantener START = calibración guiada; MENÚ + START = borrar progreso

// ---- Juego ----
#define UMBRAL_INCLINACION 0.12f   // en g: menos que esto no mueve la bolita
#define PASO_LENTO_MS      260     // con poca inclinación
#define PASO_RAPIDO_MS     70      // con mucha inclinación
#define TIEMPO_CONTRARRELOJ_MS 30000
// ---- Batería LiPo 1S 3000 mAh (4,2 V llena, 3,7 V nominal) ----
#define CORTE_POR_BATERIA 0  // 1 = con batería agotada el juego se detiene y muestra una batería roja.
                             // 0 = nunca se detiene (la LiPo igual trae su propia protección).
#define VBAT_SIN_BATERIA   2.50f   // bajo esto no hay batería conectada (solo USB): no se avisa nada
#define VBAT_BAJA          3.40f   // parpadea un LED rojo en una esquina
#define VBAT_CRITICA       3.25f   // además el brillo baja a BRILLO_AHORRO y el tope a TOPE_AHORRO_MA
#define VBAT_AGOTADA       3.10f   // se apaga el juego y solo parpadea una batería roja: hay que cargar
#define VBAT_RECUPERA      3.35f   // sobre esto vuelve a la normalidad (histéresis)
#define BRILLO_AHORRO      15
#define TOPE_AHORRO_MA     250

// ---- Estados y modos ----
#define EST_MENU     0
#define EST_JUGANDO  1
#define EST_GANO     2
#define EST_PERDIO   3
#define EST_FIN      4
#define EST_PRESENTA 5   // muestra el número del nivel antes de jugar
#define EST_CALIBRA  6   // calibración guiada del sensor

#define PRESENTA_MS  1300  // cuánto se ve el número del nivel

#define MODO_CLASICO      0
#define MODO_CONTRARRELOJ 1
#define MODO_OSCURAS      2
#define NUM_MODOS         3

#define BAT_NORMAL   0
#define BAT_BAJA     1
#define BAT_CRITICA  2
#define BAT_AGOTADA  3
