// logica.ino — estados del juego, menú, movimiento, niveles y modos

uint8_t  estado = EST_MENU;
uint8_t  modo = MODO_CLASICO;
uint8_t  nivel = 0;            // 0..NUM_NIVELES-1
uint8_t  nivelElegido = 0;
uint8_t  nivelMax = 0;         // último nivel desbloqueado (se guarda en la memoria flash)
uint32_t tMuestraModo = 0;      // hasta cuándo el menú muestra la letra del modo
bool     borradoHecho = false;
uint8_t  pasoCal = 0;           // paso de la calibración guiada (0 plana, 1 derecha, 2 abajo, 3 prueba)
float    calCero[3];
int8_t   bolaX = 0, bolaY = 0, metaX = 7, metaY = 7;
uint32_t tEstado = 0;          // cuándo empezó el estado actual
uint32_t tInicioNivel = 0;
uint32_t tUltX = 0, tUltY = 0, tUltChoque = 0, tMenuMov = 0;

const char* NOMBRE_MODO[NUM_MODOS] = {"Clasico", "Contrarreloj", "A oscuras"};

bool esMuro(int x, int y) {
  if (x < 0 || x > 7 || y < 0 || y > 7) return true;
  return NIVELES[nivel][y][x] == '#';
}

void cambiarEstado(uint8_t e) {
  estado = e;
  tEstado = millis();
  pedirRedibujo();
}

void irAlMenu() {
  cambiarEstado(EST_MENU);
  Serial.printf("\n== MENU == Modo: %s · Nivel: %d\n", NOMBRE_MODO[modo], nivelElegido + 1);
  Serial.println(F("MENU: siguiente nivel · mantener MENU: modo · START: jugar · mantener START 3 s: calibrar sensor"));
}

void empezarNivel() {
  for (int y = 0; y < 8; y++)
    for (int x = 0; x < 8; x++) {
      if (NIVELES[nivel][y][x] == 'S') { bolaX = x; bolaY = y; }
      if (NIVELES[nivel][y][x] == 'M') { metaX = x; metaY = y; }
    }
  cambiarEstado(EST_PRESENTA);   // primero se muestra el número del nivel
  sonarInicio();
  Serial.printf("\n>> Nivel %d · %s", nivel + 1, NOMBRE_MODO[modo]);
  if (modo == MODO_CONTRARRELOJ) Serial.printf(" · %d s", TIEMPO_CONTRARRELOJ_MS / 1000);
  Serial.println();
}

// ---------- Progreso guardado (EEPROM emulada en la flash) ----------
const uint8_t MARCA_PROGRESO = 0xA5;

void cargarProgreso() {
  EEPROM.begin(64);
  if (EEPROM.read(0) == MARCA_PROGRESO && EEPROM.read(1) < NUM_NIVELES) nivelMax = EEPROM.read(1);
  else nivelMax = 0;
  nivelElegido = nivelMax;
  Serial.printf("Progreso: nivel %d desbloqueado\n", nivelMax + 1);
}

void guardarProgreso() {
  if (EEPROM.read(0) == MARCA_PROGRESO && EEPROM.read(1) == nivelMax) return;   // nada nuevo: no escribe
  EEPROM.write(0, MARCA_PROGRESO);
  EEPROM.write(1, nivelMax);
  EEPROM.commit();
}

void ganar() {
  if (nivel + 1 > nivelMax && nivel + 1 < NUM_NIVELES) {   // desbloquea el siguiente
    nivelMax = nivel + 1;
    guardarProgreso();
  }
  cambiarEstado(EST_GANO);
  sonarGanar();
  vibrar(150);
  Serial.printf("¡Nivel %d superado en %.1f s!\n", nivel + 1, (millis() - tInicioNivel) / 1000.0f);
}

void perder() {
  cambiarEstado(EST_PERDIO);
  sonarPerder();
  vibrar(400);
  Serial.println(F("Se acabo el tiempo. START repite el nivel, MENU vuelve al menu."));
}

// Mueve la bolita en un eje según la inclinación; más inclinación = más rápido
void moverEje(float inc, int dx, int dy, uint32_t ahora, uint32_t &tUlt) {
  float a = fabsf(inc);
  if (a < UMBRAL_INCLINACION) { tUlt = 0; return; }
  float k = (a - UMBRAL_INCLINACION) / (0.5f - UMBRAL_INCLINACION);
  if (k > 1) k = 1;
  uint32_t intervalo = PASO_LENTO_MS - (uint32_t)((PASO_LENTO_MS - PASO_RAPIDO_MS) * k);
  if (tUlt != 0 && ahora - tUlt < intervalo) return;
  tUlt = ahora | 1;

  int s = (inc > 0) ? 1 : -1;
  int nx = bolaX + dx * s, ny = bolaY + dy * s;
  if (esMuro(nx, ny)) {
    if (ahora - tUltChoque > 600) { sonarChoque(); vibrar(40); tUltChoque = ahora; }
    return;
  }
  bolaX = nx; bolaY = ny;
  sonarPaso();
  pedirRedibujo();
  if (bolaX == metaX && bolaY == metaY) ganar();
}

// ---------- Menú: todo con botones, sin inclinar ----------
void logicaMenu(uint32_t ahora) {
  bool menuAbajo = !btnEstable[0], startAbajo = !btnEstable[1];

  // MENÚ + START juntos 3 s = borrar el progreso
  if (menuAbajo && startAbajo) {
    btnUsado[0] = btnUsado[1] = true;      // al soltar no cuentan como toques
    uint32_t desde = (btnDesde[0] > btnDesde[1]) ? btnDesde[0] : btnDesde[1];   // el que se apretó último
    if (!borradoHecho && ahora - desde > LARGO_MS) {
      borradoHecho = true;
      nivelMax = 0; nivelElegido = 0; guardarProgreso();
      sonarPerder(); vibrar(200); pedirRedibujo();
      Serial.println(F("Progreso borrado: se vuelve al nivel 1"));
    }
    return;
  }
  borradoHecho = false;

  // Mantener START 3 s (solo) = calibración guiada del sensor
  if (startAbajo && !menuAbajo && ahora - btnDesde[1] > LARGO_MS) {
    btnUsado[1] = true;
    empezarCalibracion();
    return;
  }

  bool cambio = false;
  if (btnCorto[0]) {                                   // toque MENÚ = siguiente nivel desbloqueado
    nivelElegido = (nivelElegido + 1) % (nivelMax + 1);
    tMuestraModo = 0;
    cambio = true;
  }
  if (btnMantenido[0] && !startAbajo) {                // mantener MENÚ = siguiente modo
    modo = (modo + 1) % NUM_MODOS;
    tMuestraModo = ahora + 1200;
    vibrar(40);
    cambio = true;
  }
  if (btnCorto[1]) { nivel = nivelElegido; empezarNivel(); return; }   // toque START = jugar

  if (cambio) {
    sonarPaso();
    pedirRedibujo();
    Serial.printf("Modo: %s · Nivel: %d\n", NOMBRE_MODO[modo], nivelElegido + 1);
  }
  if (tMuestraModo && (int32_t)(ahora - tMuestraModo) >= 0) { tMuestraModo = 0; pedirRedibujo(); }
}

// ---------- Calibración guiada: el juego aprende cómo quedó montado el sensor ----------
void empezarCalibracion() {
  pasoCal = 0;
  cambiarEstado(EST_CALIBRA);
  sonarInicio();
  Serial.println(F("\n== CALIBRACION ==  (MENU cancela)"));
  Serial.println(F("1/3 Deja la consola PLANA sobre la mesa y toca START"));
}

// Diferencia de cada eje respecto de la consola plana; devuelve el eje que más cambió
int ejeQueMasCambio(float m[3], int excluir, float &delta) {
  int mejor = -1; delta = 0;
  for (int k = 0; k < 3; k++) {
    if (k == excluir) continue;
    float d = m[k] - calCero[k];
    if (fabsf(d) > fabsf(delta)) { delta = d; mejor = k; }
  }
  return mejor;
}

void logicaCalibracion() {
  if (pasoCal == 3) {                                  // prueba: la bolita sigue la inclinación
    if (btnCorto[1]) {
      guardarCalibracion();
      sonarGanar(); vibrar(150);
      irAlMenu();
    }
    pedirRedibujo();
    return;
  }
  if (!btnCorto[1]) return;
  delay(400);                                          // que la mano se quede quieta tras soltar START
  float m[3];
  if (!promediarSensor(m, 50)) {
    sonarPerder();
    Serial.println(F("El sensor da datos malos: revisar cables del GY-521 y que esté bien fijo"));
    return;
  }
  if (pasoCal == 0) {
    for (int k = 0; k < 3; k++) calCero[k] = m[k];
    pasoCal = 1;
    Serial.println(F("2/3 Inclina hacia la DERECHA (como la flecha), mantenla así y toca START"));
  } else {
    float d;
    int eje = ejeQueMasCambio(m, pasoCal == 2 ? ejeX : -1, d);
    if (fabsf(d) < 0.25f) {                            // casi no se inclinó
      sonarPerder();
      Serial.printf("Muy poca inclinacion (%.2f g): inclina mas y toca START de nuevo\n", d);
      return;
    }
    if (pasoCal == 1) {
      ejeX = eje; signoX = d > 0 ? 1 : -1;
      pasoCal = 2;
      Serial.println(F("3/3 Inclina hacia ABAJO, hacia ti (como la flecha), y toca START"));
    } else {
      ejeY = eje; signoY = d > 0 ? 1 : -1;
      for (int k = 0; k < 3; k++) cero[k] = calCero[k];
      incX = incY = 0;
      pasoCal = 3;
      Serial.println(F("Prueba: la bolita debe ir hacia donde inclinas. START guarda, MENU cancela"));
    }
  }
  sonarPaso(); vibrar(60);
  pedirRedibujo();
}

void actualizarLogica() {
  uint32_t ahora = millis();
  if (estadoBateria == BAT_AGOTADA) return;    // pausa: la pantalla muestra la batería vacía
  if (btnApretado[0] && estado != EST_MENU) {          // MENÚ siempre vuelve al menú
    btnUsado[0] = true;                                // y al soltarlo no cambia el nivel
    if (estado == EST_CALIBRA) { cargarCalibracion(); Serial.println(F("Calibracion cancelada")); }
    irAlMenu();
    return;
  }

  switch (estado) {
    case EST_MENU:
      logicaMenu(ahora);
      break;

    case EST_CALIBRA:
      logicaCalibracion();
      break;

    case EST_PRESENTA:
      if (ahora - tEstado > PRESENTA_MS || btnApretado[1]) {
        tInicioNivel = ahora;
        tUltX = tUltY = 0;
        cambiarEstado(EST_JUGANDO);
      }
      break;

    case EST_JUGANDO:
      if (modo == MODO_CONTRARRELOJ && ahora - tInicioNivel > TIEMPO_CONTRARRELOJ_MS) { perder(); break; }
      moverEje(incX, 1, 0, ahora, tUltX);
      if (estado == EST_JUGANDO) moverEje(incY, 0, 1, ahora, tUltY);
      break;

    case EST_GANO:
      if (ahora - tEstado > 1500) {
        if (nivel < NUM_NIVELES - 1) { nivel++; nivelElegido = nivel; empezarNivel(); }
        else {
          cambiarEstado(EST_FIN);
          sonarFin();
          Serial.println(F("*** ¡Terminaste los 10 niveles! START juega de nuevo ***"));
        }
      }
      break;

    case EST_PERDIO:
      if (btnApretado[1]) empezarNivel();
      break;

    case EST_FIN:
      if (btnApretado[1]) { nivel = 0; empezarNivel(); }
      break;
  }
}
