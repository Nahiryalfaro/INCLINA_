// salidas.ino — dibujo (matriz o Monitor Serie), buzzer y vibrador

// ---------- Cuadro de 8 x 8 ----------
uint32_t colorCelda[8][8];   // 0xRRGGBB
char     letraCelda[8][8];   // para el Monitor Serie
char     letraAnterior[8][8];
bool     redibujar = true;
uint32_t tSerie = 0;

void pedirRedibujo() { redibujar = true; }

void pon(int x, int y, uint32_t color, char letra) {
  if (x < 0 || x > 7 || y < 0 || y > 7) return;
  colorCelda[y][x] = color;
  letraCelda[y][x] = letra;
}

void limpiar() {
  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) { colorCelda[y][x] = 0; letraCelda[y][x] = '.'; }
}

uint32_t mezclar(uint32_t a, uint32_t b, float t) {   // t=0 -> a, t=1 -> b
  if (t < 0) t = 0; if (t > 1) t = 1;
  uint8_t r = ((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t;
  uint8_t g = ((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t;
  uint8_t bl = (a & 255) * (1 - t) + (b & 255) * t;
  return ((uint32_t)r << 16) | ((uint32_t)g << 8) | bl;
}

// Letras de 5 x 5 para el menú: C (clásico), T (contrarreloj), O (a oscuras)
const uint8_t LETRA_MODO[NUM_MODOS][5] = {
  {0b01110, 0b10000, 0b10000, 0b10000, 0b01110},
  {0b11111, 0b00100, 0b00100, 0b00100, 0b00100},
  {0b01110, 0b10001, 0b10001, 0b10001, 0b01110},
};
const uint32_t COLOR_MODO[NUM_MODOS] = {0x00A0FF, 0xFF8000, 0x8000FF};

// Números de 3 x 5 para presentar el nivel
const uint8_t DIGITO[10][5] = {
  {7,5,5,5,7},{2,6,2,2,7},{7,1,7,4,7},{7,1,7,1,7},{5,5,7,1,1},
  {7,4,7,1,7},{7,4,7,5,7},{7,1,1,2,2},{7,5,7,5,7},{7,5,7,1,7}};

void dibujarDigito(int d, int x0, int y0, uint32_t color) {
  for (int f = 0; f < 5; f++)
    for (int c = 0; c < 3; c++)
      if (DIGITO[d][f] & (4 >> c)) pon(x0 + c, y0 + f, color, '#');
}

void dibujarPresenta() {
  int n = nivel + 1;
  uint32_t col = COLOR_MODO[modo];
  if (n < 10) dibujarDigito(n, 2, 1, col);
  else { dibujarDigito(n / 10, 0, 1, col); dibujarDigito(n % 10, 4, 1, col); }
  for (int x = 0; x < 8; x++) pon(x, 7, x <= nivel * 8 / NUM_NIVELES ? 0x00A030 : 0x101010, '_');   // barra de avance
}

// Menú: número grande del nivel elegido en el color del modo; al cambiar de modo se ve su letra 1,2 s.
// Abajo, un punto por nivel desbloqueado (blanco = el elegido).
void dibujarMenu() {
  if (tMuestraModo) {
    for (int f = 0; f < 5; f++)
      for (int c = 0; c < 5; c++)
        if (LETRA_MODO[modo][f] & (0b10000 >> c)) pon(c + 1, f, COLOR_MODO[modo], '#');
  } else {
    int n = nivelElegido + 1;
    if (n < 10) dibujarDigito(n, 2, 0, COLOR_MODO[modo]);
    else { dibujarDigito(n / 10, 0, 0, COLOR_MODO[modo]); dibujarDigito(n % 10, 4, 0, COLOR_MODO[modo]); }
  }
  for (int i = 0; i <= nivelMax; i++)
    pon(i % 8, 7 - i / 8, i == nivelElegido ? 0xFFFFFF : 0x00A030, i == nivelElegido ? '@' : 'o');
}

// Calibración: cuadrado (plana), flecha derecha, flecha abajo y prueba con la bolita
void dibujarCalibra(uint32_t ahora) {
  const uint32_t AMARILLO = 0xFFC000;
  bool on = (ahora / 400) % 2;
  if (pasoCal == 0) {
    for (int i = 0; i < 8; i++) { pon(i, 0, 0x303030, '-'); pon(i, 7, 0x303030, '-'); pon(0, i, 0x303030, '|'); pon(7, i, 0x303030, '|'); }
    if (on) { pon(3, 3, AMARILLO, '#'); pon(4, 3, AMARILLO, '#'); pon(3, 4, AMARILLO, '#'); pon(4, 4, AMARILLO, '#'); }
  } else if (pasoCal == 1 || pasoCal == 2) {
    // flecha hacia la derecha; para "abajo" se dibuja la misma con x e y cambiados
    const int8_t F[][2] = {{1,3},{2,3},{3,3},{4,3},{5,3},{6,3},{1,4},{2,4},{3,4},{4,4},{5,4},{6,4},
                           {5,2},{5,5},{4,1},{4,6}};
    for (auto &p : F) {
      int x = p[0], y = p[1];
      if (pasoCal == 2) { int t = x; x = y; y = t; }
      pon(x, y, on ? AMARILLO : 0x604000, '>');
    }
  } else {
    pon(3, 3, 0x202020, '+'); pon(4, 3, 0x202020, '+'); pon(3, 4, 0x202020, '+'); pon(4, 4, 0x202020, '+');
    int x = (int)lroundf(3.5f + incX * 9), y = (int)lroundf(3.5f + incY * 9);
    if (x < 0) x = 0; if (x > 7) x = 7; if (y < 0) y = 0; if (y > 7) y = 7;
    pon(x, y, 0xFFFFFF, 'O');
  }
}

void dibujarJuego(uint32_t ahora) {
  uint32_t colorMuro = 0x0030FF;
  if (modo == MODO_CONTRARRELOJ)   // los muros pasan de azul a rojo con el tiempo
    colorMuro = mezclar(0x0030FF, 0xFF0000, (float)(ahora - tInicioNivel) / TIEMPO_CONTRARRELOJ_MS);

  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) {
      if (NIVELES[nivel][y][x] != '#') continue;
      bool visible = true;
      if (modo == MODO_OSCURAS) visible = (x - bolaX) >= -1 && (x - bolaX) <= 1 && (y - bolaY) >= -1 && (y - bolaY) <= 1;
      if (visible) pon(x, y, colorMuro, '#');
      else letraCelda[y][x] = ' ';
    }
  bool parpadeo = (ahora / 300) % 2;
  pon(metaX, metaY, parpadeo ? 0x00FF00 : 0x003000, 'M');
  pon(bolaX, bolaY, 0xFFFFFF, 'O');
}

void dibujarGano(uint32_t ahora) {
  bool on = ((ahora - tEstado) / 250) % 2 == 0;
  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) pon(x, y, on ? 0x00FF00 : 0, '+');
}

void dibujarPerdio() {
  for (int i = 0; i < 8; i++) { pon(i, i, 0xFF0000, 'X'); pon(7 - i, i, 0xFF0000, 'X'); }
}

void dibujarFin(uint32_t ahora) {
  const uint32_t paleta[6] = {0xFF0000, 0xFF8000, 0xFFFF00, 0x00FF00, 0x0080FF, 0x8000FF};
  int d = (ahora / 120) % 6;
  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) pon(x, y, paleta[(x + y + d) % 6], '*');
}

// ---------- Matriz o Monitor Serie ----------
uint8_t indiceLed(int x, int y) {
#if MATRIZ_ZIGZAG
  if (y & 1) return y * MATRIZ_ANCHO + (MATRIZ_ANCHO - 1 - x);
#endif
  return y * MATRIZ_ANCHO + x;
}

void mostrar(uint32_t ahora) {
#if USAR_MATRIZ
  (void)ahora;
  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) {
      int sx = x, sy = y;                       // celda del dibujo que va en este LED
#if ROTAR_PANTALLA == 1
      sx = y; sy = 7 - x;
#elif ROTAR_PANTALLA == 2
      sx = 7 - x; sy = 7 - y;
#elif ROTAR_PANTALLA == 3
      sx = 7 - y; sy = x;
#endif
#if ESPEJO_PANTALLA
      sx = 7 - sx;
#endif
      leds[indiceLed(x, y)] = CRGB(colorCelda[sy][sx]);
    }
  FastLED.show();
#else
  // Sin matriz: imprime el cuadro solo si cambió (máx. ~7 veces por segundo)
  if (ahora - tSerie < 150) return;
  if (memcmp(letraCelda, letraAnterior, sizeof(letraCelda)) == 0) return;
  memcpy(letraAnterior, letraCelda, sizeof(letraCelda));
  tSerie = ahora;
  Serial.println(F("+--------+"));
  for (int y = 0; y < 8; y++) {
    Serial.print('|');
    for (int x = 0; x < 8; x++) Serial.print(letraCelda[y][x]);
    Serial.println('|');
  }
  Serial.println(F("+--------+  O bolita  M meta  # muro"));
#endif
}

// ---------- Sonido (buzzer pasivo, sin bloquear) ----------
// Cada melodía: pares {frecuencia Hz, duración ms} y termina en 0
const uint16_t MEL_PASO[]   = {1800, 12, 0};
const uint16_t MEL_CHOQUE[] = {180, 45, 0};
const uint16_t MEL_INICIO[] = {660, 80, 880, 120, 0};
const uint16_t MEL_GANAR[]  = {523, 100, 659, 100, 784, 100, 1047, 260, 0};
const uint16_t MEL_PERDER[] = {392, 160, 330, 160, 262, 380, 0};
const uint16_t MEL_FIN[]    = {523, 120, 659, 120, 784, 120, 1047, 120, 784, 120, 1047, 400, 0};

const uint16_t* melodia = nullptr;
uint8_t  melIdx = 0;
uint32_t melFin = 0;
bool     melPrioritaria = false;

void tocar(const uint16_t* m, bool prioritaria) {
  if (melodia && melPrioritaria && !prioritaria) return;   // no cortar una melodía importante
  melodia = m; melIdx = 0; melFin = millis(); melPrioritaria = prioritaria;
}
void sonarPaso()   { tocar(MEL_PASO, false); }
void sonarChoque() { tocar(MEL_CHOQUE, false); }
void sonarInicio() { tocar(MEL_INICIO, true); }
void sonarGanar()  { tocar(MEL_GANAR, true); }
void sonarPerder() { tocar(MEL_PERDER, true); }
void sonarFin()    { tocar(MEL_FIN, true); }

void actualizarSonido(uint32_t ahora) {
  if (!melodia || (int32_t)(ahora - melFin) < 0) return;
  uint16_t f = melodia[melIdx];
  if (f == 0) { noTone(PIN_BUZZER); melodia = nullptr; return; }
  tone(PIN_BUZZER, f);
  melFin = ahora + melodia[melIdx + 1];
  melIdx += 2;
}

// ---------- Vibrador ----------
bool     vibrando = false;
uint32_t vibraFin = 0;

// El motor sacude el sensor: mientras vibra (y PAUSA_VIBRA_MS después) no se lee
bool sensorEnPausa() {
  return vibrando || (int32_t)(millis() - (vibraFin + PAUSA_VIBRA_MS)) < 0;
}

void vibrar(uint16_t ms) {
  digitalWrite(PIN_VIBRA, HIGH);
  vibrando = true;
  vibraFin = millis() + ms;
}

// ---------- Inicio y ciclo de salidas ----------
void iniciarSalidas() {
  pinMode(PIN_VIBRA, OUTPUT);
  digitalWrite(PIN_VIBRA, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
  memset(letraAnterior, 0, sizeof(letraAnterior));
#if USAR_MATRIZ
  FastLED.addLeds<WS2812B, PIN_LED_DATA, ORDEN_COLOR>(leds, NUM_LEDS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, TOPE_MA);
  FastLED.setBrightness(BRILLO);
  FastLED.clear(true);
#endif
}

// Ajusta brillo y tope de corriente según la batería
void ajustarEnergia() {
#if USAR_MATRIZ
  static uint8_t aplicado = 255;
  if (aplicado == estadoBateria) return;
  aplicado = estadoBateria;
  bool ahorro = (estadoBateria >= BAT_CRITICA);
  FastLED.setBrightness(ahorro ? BRILLO_AHORRO : BRILLO);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, ahorro ? TOPE_AHORRO_MA : TOPE_MA);
#endif
}

// Batería vacía: solo un ícono rojo parpadeando (el resto de la matriz apagada)
void dibujarBateriaAgotada(uint32_t ahora) {
  if ((ahora / 600) % 2) return;
  for (int x = 0; x <= 6; x++) { pon(x, 2, 0xFF0000, '='); pon(x, 5, 0xFF0000, '='); }
  for (int y = 2; y <= 5; y++) { pon(0, y, 0xFF0000, '|'); pon(6, y, 0xFF0000, '|'); }
  pon(7, 3, 0xFF0000, ']'); pon(7, 4, 0xFF0000, ']');
  pon(1, 3, 0xFF0000, '#'); pon(1, 4, 0xFF0000, '#');
}

void actualizarSalidas() {
  uint32_t ahora = millis();
  ajustarEnergia();
  actualizarSonido(ahora);
  if (vibrando && (int32_t)(ahora - vibraFin) >= 0) { digitalWrite(PIN_VIBRA, LOW); vibrando = false; }

  // Se redibuja cada 30 ms (animaciones) o cuando la lógica lo pide
  static uint32_t tDibujo = 0;
  if (!redibujar && ahora - tDibujo < 30) return;
  redibujar = false;
  tDibujo = ahora;

  limpiar();
  if (estadoBateria == BAT_AGOTADA) {          // protege la LiPo: se deja de jugar hasta cargar
    dibujarBateriaAgotada(ahora);
    mostrar(ahora);
    return;
  }
  switch (estado) {
    case EST_MENU:    dibujarMenu(); break;
    case EST_PRESENTA: dibujarPresenta(); break;
    case EST_CALIBRA: dibujarCalibra(ahora); break;
    case EST_JUGANDO: dibujarJuego(ahora); break;
    case EST_GANO:    dibujarGano(ahora); break;
    case EST_PERDIO:  dibujarJuego(ahora); dibujarPerdio(); break;
    case EST_FIN:     dibujarFin(ahora); break;
  }
  // Batería baja: esquina superior derecha parpadea en rojo (se ignora si no hay batería)
  if (estadoBateria >= BAT_BAJA && (ahora / 500) % 2) colorCelda[0][7] = 0xFF0000;

  mostrar(ahora);
}
