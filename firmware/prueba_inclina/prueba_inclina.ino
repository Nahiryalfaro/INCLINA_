// prueba_inclina.ino — Pruebas por bloque de la PCB INCLINA v2.0 (RP2350-Plus)
// Arduino IDE + núcleo "Raspberry Pi Pico/RP2040/RP2350" (earlephilhower). Placa: Waveshare RP2350-Plus.
// Abrir el Monitor Serie a 115200 y escribir una letra + Enter:
//   s = buscar dispositivos I2C (el GY-521 debe aparecer en 0x68)
//   i = leer el MPU6050 10 veces (inclinar la placa: los valores deben cambiar)
//   b = buzzer 1 segundo (necesita +5V: puente 1 o MT3608)
//   v = vibrador 1 segundo (necesita +5V)
//   a = voltaje de la batería por GP26 (necesita batería y SW3 en ON)
//   m = prueba de la matriz (solo si USAR_MATRIZ es 1 y la matriz está conectada)
// Los botones se informan solos al apretarlos.

#include <Wire.h>

#define USAR_MATRIZ 0      // poner 1 cuando la matriz y U3 (o el puente 2) estén listos; requiere la librería FastLED
#define PIN_LED_DATA 2
#define PIN_SDA 4
#define PIN_SCL 5
#define PIN_MENU 14
#define PIN_START 15
#define PIN_VIBRA 16
#define PIN_BUZZER 17
#define PIN_VBAT 26
#define MPU 0x68

#if USAR_MATRIZ
#include <FastLED.h>
CRGB leds[64];
#endif

bool menuAntes = true, startAntes = true;

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_MENU, INPUT_PULLUP);
  pinMode(PIN_START, INPUT_PULLUP);
  pinMode(PIN_VIBRA, OUTPUT);
  digitalWrite(PIN_VIBRA, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
  analogReadResolution(12);
  Wire.setSDA(PIN_SDA);
  Wire.setSCL(PIN_SCL);
  Wire.begin();
  Wire.setClock(400000);
#if USAR_MATRIZ
  FastLED.addLeds<WS2812B, PIN_LED_DATA, GRB>(leds, 64);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, 300);  // 300 mA para pruebas (500 en el juego)
  FastLED.clear(true);
#endif
  Serial.println("INCLINA - prueba por bloques. Comandos: s i b v a m");
}

void escanearI2C() {
  int n = 0;
  for (byte d = 1; d < 127; d++) {
    Wire.beginTransmission(d);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  Encontrado 0x%02X\n", d);
      n++;
    }
  }
  Serial.println(n ? "  Fin del escaneo" : "  Nada: revisar zócalo del GY-521, SDA=GP4, SCL=GP5 y 3V3");
}

void leerIMU() {
  Wire.beginTransmission(MPU);
  Wire.write(0x6B);  // PWR_MGMT_1: despertar el sensor
  Wire.write(0);
  if (Wire.endTransmission() != 0) {
    Serial.println("  El MPU6050 no responde en 0x68");
    return;
  }
  for (int k = 0; k < 10; k++) {
    Wire.beginTransmission(MPU);
    Wire.write(0x3B);  // ACCEL_XOUT_H
    Wire.endTransmission(false);
    Wire.requestFrom(MPU, 6);
    int16_t ax = Wire.read() << 8 | Wire.read();
    int16_t ay = Wire.read() << 8 | Wire.read();
    int16_t az = Wire.read() << 8 | Wire.read();
    Serial.printf("  ax=%6d  ay=%6d  az=%6d   (plano: az cerca de 16384)\n", ax, ay, az);
    delay(200);
  }
}

void leerBateria() {
  uint32_t suma = 0;
  for (int k = 0; k < 16; k++) suma += analogRead(PIN_VBAT);
  float v = (suma / 16.0f) / 4095.0f * 3.3f * 2.0f;  // divisor 100k/100k
  Serial.printf("  VBAT = %.2f V (comparar con el multímetro en J3)\n", v);
}

void probarMatriz() {
#if USAR_MATRIZ
  CRGB colores[3] = {CRGB::Red, CRGB::Green, CRGB::Blue};
  for (int c = 0; c < 3; c++) {
    for (int i = 0; i < 64; i++) {
      FastLED.clear();
      leds[i] = colores[c];
      FastLED.setBrightness(40);
      FastLED.show();
      delay(15);
    }
  }
  fill_solid(leds, 64, CRGB::White);
  FastLED.setBrightness(40);
  FastLED.show();
  Serial.println("  Los 64 en blanco suave 3 s (medir corriente en J4)");
  delay(3000);
  FastLED.clear(true);
#else
  Serial.println("  Matriz desactivada: poner USAR_MATRIZ 1 y volver a cargar");
#endif
}

void loop() {
  bool menu = digitalRead(PIN_MENU), start = digitalRead(PIN_START);
  if (menu != menuAntes) Serial.println(menu ? "  MENU suelto" : "  MENU apretado");
  if (start != startAntes) Serial.println(start ? "  START suelto" : "  START apretado");
  menuAntes = menu;
  startAntes = start;

  if (Serial.available()) {
    char c = Serial.read();
    switch (c) {
      case 's': escanearI2C(); break;
      case 'i': leerIMU(); break;
      case 'b': Serial.println("  Buzzer 1 s"); tone(PIN_BUZZER, 1000, 1000); break;
      case 'v': Serial.println("  Vibrador 1 s"); digitalWrite(PIN_VIBRA, HIGH); delay(1000);
                digitalWrite(PIN_VIBRA, LOW); break;
      case 'a': leerBateria(); break;
      case 'm': probarMatriz(); break;
    }
  }
  delay(20);
}
