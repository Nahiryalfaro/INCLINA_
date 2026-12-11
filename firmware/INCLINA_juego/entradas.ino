// entradas.ino — sensor MPU6050 (GY-521), botones MENÚ/START y voltaje de batería

const uint8_t MPU = 0x68;
bool  sensorOk = false;
float incX = 0, incY = 0;        // inclinación filtrada, en g (+X derecha, +Y abajo, vista desde el niño)
float acel[3] = {0, 0, 1};       // última lectura buena de los 3 ejes del sensor, en g
float cero[3] = {0, 0, 0};       // lectura con la consola plana
// Qué eje del sensor es la derecha y cuál es abajo, y con qué signo (lo aprende la calibración guiada)
uint8_t ejeX = INTERCAMBIAR_XY ? 1 : 0, ejeY = INTERCAMBIAR_XY ? 0 : 1;
int8_t  signoX = INVERTIR_X ? -1 : 1,   signoY = INVERTIR_Y ? -1 : 1;
uint32_t lecturasMalas = 0;

// Botones: índice 0 = MENÚ, 1 = START
const uint8_t btnPin[2] = {PIN_MENU, PIN_START};
bool     btnEstable[2]  = {true, true};    // true = suelto (pull-up)
bool     btnLectura[2]  = {true, true};
uint32_t btnCambio[2]   = {0, 0};
uint32_t btnDesde[2]    = {0, 0};          // cuándo se apretó
bool     btnApretado[2] = {false, false};  // solo en el ciclo en que se aprieta
bool     btnCorto[2]    = {false, false};  // solo en el ciclo en que se suelta tras un toque corto
bool     btnMantenido[2]= {false, false};  // una sola vez, al cumplir MANTENER_MS apretado
bool     btnUsado[2]    = {false, false};  // el toque ya se usó: al soltar no cuenta como corto

float    vbat = 0;
uint8_t  estadoBateria = BAT_NORMAL;
uint8_t  lecturasBajas = 0;          // lecturas seguidas bajo VBAT_AGOTADA (evita falsas alarmas)
uint32_t tBateria = 0;

void escribirMPU(uint8_t reg, uint8_t valor) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(valor);
  Wire.endTransmission();
}

// Lee los 3 ejes. Devuelve false si el cable falla o el dato no es creíble (golpe, vibración, ruido).
bool leerAcel3(float a[3]) {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);                       // ACCEL_XOUT_H
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU, (size_t)6) != 6) return false;
  float total = 0;
  for (int i = 0; i < 3; i++) {
    int16_t r = (Wire.read() << 8) | Wire.read();
    a[i] = r / 16384.0f;                  // escala ±2 g
    total += a[i] * a[i];
  }
  total = sqrtf(total);                   // quieto, el total siempre es ~1 g (la gravedad)
  return total > G_MIN && total < G_MAX;
}

// Promedia n lecturas buenas de los 3 ejes. Devuelve false si casi todas fallaron.
bool promediarSensor(float m[3], int n) {
  float s[3] = {0, 0, 0}, a[3];
  int buenas = 0;
  for (int i = 0; i < n; i++) {
    if (leerAcel3(a)) { for (int k = 0; k < 3; k++) s[k] += a[k]; buenas++; }
    delay(5);
  }
  if (buenas < n / 2) return false;
  for (int k = 0; k < 3; k++) m[k] = s[k] / buenas;
  return true;
}

void calibrarCero() {
  if (!sensorOk) return;
  float m[3];
  if (promediarSensor(m, 50)) for (int k = 0; k < 3; k++) cero[k] = m[k];
  incX = incY = 0;
  Serial.printf("Cero del sensor: %.2f %.2f %.2f g\n", cero[0], cero[1], cero[2]);
}

// ---------- Calibración guardada en la flash (después del progreso) ----------
const uint8_t MARCA_SENSOR = 0x5B;
const int     DIR_SENSOR   = 8;

void guardarCalibracion() {
  EEPROM.write(DIR_SENSOR, MARCA_SENSOR);
  EEPROM.write(DIR_SENSOR + 1, ejeX);
  EEPROM.write(DIR_SENSOR + 2, (uint8_t)signoX);
  EEPROM.write(DIR_SENSOR + 3, ejeY);
  EEPROM.write(DIR_SENSOR + 4, (uint8_t)signoY);
  EEPROM.put(DIR_SENSOR + 8, cero);
  EEPROM.commit();
  Serial.printf("Calibracion guardada: derecha = eje %d (%+d), abajo = eje %d (%+d)\n", ejeX, signoX, ejeY, signoY);
}

bool cargarCalibracion() {      // se llama después de EEPROM.begin()
  if (EEPROM.read(DIR_SENSOR) != MARCA_SENSOR) return false;
  uint8_t ex = EEPROM.read(DIR_SENSOR + 1), ey = EEPROM.read(DIR_SENSOR + 3);
  if (ex > 2 || ey > 2 || ex == ey) return false;
  ejeX = ex; ejeY = ey;
  signoX = (int8_t)EEPROM.read(DIR_SENSOR + 2) < 0 ? -1 : 1;
  signoY = (int8_t)EEPROM.read(DIR_SENSOR + 4) < 0 ? -1 : 1;
  EEPROM.get(DIR_SENSOR + 8, cero);
  Serial.printf("Calibracion cargada: derecha = eje %d (%+d), abajo = eje %d (%+d)\n", ejeX, signoX, ejeY, signoY);
  return true;
}

void iniciarEntradas() {
  pinMode(PIN_MENU, INPUT_PULLUP);
  pinMode(PIN_START, INPUT_PULLUP);
  analogReadResolution(12);

  Wire.setSDA(PIN_SDA);
  Wire.setSCL(PIN_SCL);
  Wire.begin();
  Wire.setClock(I2C_HZ);
  Wire.setTimeout(10);

  Wire.beginTransmission(MPU);
  Wire.write(0x6B);                       // PWR_MGMT_1
  Wire.write(0x01);                       // despertar, reloj del giroscopio (más estable)
  sensorOk = (Wire.endTransmission() == 0);
  if (sensorOk) {
    escribirMPU(0x1A, 0x05);              // filtro digital ~10 Hz: quita temblor y vibración
    escribirMPU(0x1C, 0x00);              // acelerómetro ±2 g
    delay(50);
    Wire.beginTransmission(MPU); Wire.write(0x75); Wire.endTransmission(false);
    Wire.requestFrom(MPU, (size_t)1);
    Serial.printf("Sensor responde. WHO_AM_I = 0x%02X\n", Wire.read());
  } else {
    Serial.println(F("ERROR: el MPU6050 no responde en 0x68 (revisar GY-521, SDA=GP4, SCL=GP5)"));
  }
}

// Si nunca se ha hecho la calibración guiada, toma el cero al encender (hay que partir plana)
void prepararSensor() {
  if (!cargarCalibracion()) {
    Serial.println(F("Sin calibracion guiada: mantener START 3 s en el menu para hacerla"));
    calibrarCero();
  }
}

void leerBateria() {
  uint32_t suma = 0;
  for (int k = 0; k < 8; k++) suma += analogRead(PIN_VBAT);
  vbat = (suma / 8.0f) / 4095.0f * 3.3f * 2.0f;   // divisor 100k/100k

  uint8_t antes = estadoBateria;
  if (vbat < VBAT_SIN_BATERIA) {                    // solo USB, sin batería: no hay nada que cuidar
    estadoBateria = BAT_NORMAL; lecturasBajas = 0;
  } else if (vbat < VBAT_AGOTADA) {
    if (++lecturasBajas >= 3) estadoBateria = BAT_AGOTADA;   // 3 lecturas seguidas = 15 s
  } else {
    lecturasBajas = 0;
    if (estadoBateria == BAT_AGOTADA && vbat < VBAT_RECUPERA) { /* sigue agotada hasta cargar */ }
    else if (vbat < VBAT_CRITICA) estadoBateria = BAT_CRITICA;
    else if (vbat < VBAT_BAJA) estadoBateria = BAT_BAJA;
    else if (estadoBateria == BAT_NORMAL || vbat > VBAT_RECUPERA) estadoBateria = BAT_NORMAL;
  }
#if !CORTE_POR_BATERIA
  if (estadoBateria == BAT_AGOTADA) estadoBateria = BAT_CRITICA;   // avisa, pero no detiene el juego
#endif
  Serial.printf("Bateria medida: %.2f V\n", vbat);              // cada 5 s, para revisar la lectura
  if (estadoBateria != antes) {
    const char* nombre[4] = {"normal", "baja", "critica (ahorro)", "agotada: cargar por USB-C"};
    Serial.printf("Bateria %.2f V -> %s\n", vbat, nombre[estadoBateria]);
  }
}

void leerEntradas() {
  uint32_t ahora = millis();

  // Sensor: descarta datos malos, pasa a derecha/abajo según la calibración y suaviza
  float a[3];
  if (sensorOk && !sensorEnPausa()) {
    if (leerAcel3(a)) {
      for (int k = 0; k < 3; k++) acel[k] = a[k];
      float x = (a[ejeX] - cero[ejeX]) * signoX;
      float y = (a[ejeY] - cero[ejeY]) * signoY;
      incX += FILTRO_SENSOR * (x - incX);
      incY += FILTRO_SENSOR * (y - incY);
    } else lecturasMalas++;
  }
#if DIAGNOSTICO
  static uint32_t tDiag = 0;
  if (ahora - tDiag > 200) {
    tDiag = ahora;
    Serial.printf("ejes %.2f %.2f %.2f g | derecha %+.2f abajo %+.2f | malas %lu\n",
                  acel[0], acel[1], acel[2], incX, incY, (unsigned long)lecturasMalas);
  }
#endif

  // Botones con antirrebote de 25 ms: apretar, toque corto (al soltar) y mantenido
  for (int i = 0; i < 2; i++) {
    btnApretado[i] = btnCorto[i] = btnMantenido[i] = false;
    bool l = digitalRead(btnPin[i]);
    if (l != btnLectura[i]) { btnLectura[i] = l; btnCambio[i] = ahora; }
    if (ahora - btnCambio[i] > 25 && l != btnEstable[i]) {
      btnEstable[i] = l;
      if (!l) { btnApretado[i] = true; btnDesde[i] = ahora; btnUsado[i] = false; }
      else if (!btnUsado[i]) btnCorto[i] = true;
    }
    if (!btnEstable[i] && !btnUsado[i] && ahora - btnDesde[i] >= MANTENER_MS) {
      btnMantenido[i] = true;
      btnUsado[i] = true;
    }
  }

  // Batería cada 5 s
  if (ahora - tBateria > 5000 || tBateria == 0) {
    tBateria = ahora | 1;
    leerBateria();
  }
}
