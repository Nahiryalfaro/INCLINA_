// INCLINA · laberinto por inclinación — firmware del juego
// Placa: Waveshare RP2350-Plus (Arduino IDE + núcleo "Raspberry Pi Pico/RP2040/RP2350" de earlephilhower)
//
// Archivos (pestañas):
//   config.h      -> pines y ajustes (USAR_MATRIZ, orientación, brillo...)
//   niveles.h     -> los 10 laberintos
//   entradas.ino  -> sensor MPU6050, botones y batería
//   logica.ino    -> estados, menú, movimiento de la bolita, niveles y modos
//   salidas.ino   -> dibujo (matriz o Monitor Serie), buzzer y vibrador
//
// Cómo se juega:
//   MENÚ: el número grande es el nivel elegido (su color es el modo).
//         Toque MENÚ = siguiente nivel desbloqueado · Mantener MENÚ = cambia el modo (C, T, O)
//         Toque START = jugar · Mantener START 3 s = calibración guiada del sensor
//         MENÚ + START juntos 3 s = borrar el progreso.
//   JUGANDO: inclinar mueve la bolita hasta la meta. MENÚ vuelve al menú en cualquier momento.
//   Al perder o terminar los 10 niveles: START repite.

#include <Wire.h>
#include <EEPROM.h>
#include "config.h"
#include "niveles.h"

#if USAR_MATRIZ
#include <FastLED.h>
CRGB leds[NUM_LEDS];
#endif

void setup() {
  Serial.begin(115200);
  iniciarSalidas();
  iniciarEntradas();
  cargarProgreso();      // abre la memoria flash (EEPROM)
  prepararSensor();      // usa la calibración guardada o toma el cero al encender
  Serial.println(F("INCLINA listo."));
  irAlMenu();
}

// Bucle fijo de 10 ms, sin delay(): entradas -> lógica -> salidas
void loop() {
  static uint32_t proximo = 0;
  uint32_t ahora = millis();
  if ((int32_t)(ahora - proximo) < 0) return;
  proximo = ahora + 10;

  leerEntradas();
  actualizarLogica();
  actualizarSalidas();
}
