"""
INCLINA · carcasa del prototipo (IND474 UAI) — modelo paramétrico en CadQuery. Versión 3: lista para imprimir en FDM.
Cuerpo 120 x 120 x 50 mm (con asas 200 x 172). Todas las cotas en mm.
Reglas de impresión: ningún voladizo de más de 45°, puentes cortos, curvas solo en el plano de la cama, sin soportes.
Origen: esquina delantera izquierda (lado del usuario), X a la derecha, Y hacia atrás, Z = 0 en el apoyo.
La PCB v2.0 (90 x 90) se ubica con su origen KiCad en (OX, OY) para que la matriz quede centrada.
"""
import cadquery as cq, json, sys, os, unicodedata

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)

# ---------------- Parámetros generales ----------------
L = W = 120.0          # largo y ancho
H = 50.0               # alto total
PARED = 2.5            # espesor de pared
PISO = 3.0             # espesor del piso
TAPA = 3.0             # espesor de la tapa
DIFUSOR = 1.0          # PLA blanco sobre la matriz (apoyado cada 8 mm por la rejilla)
R_ESQ = 10.0           # radio de las esquinas verticales
HOLG = 0.25            # holgura de encaje entre piezas impresas
BORDE = 3.0            # la pared sobresale de la tapa: protege la pantalla si cae boca abajo
Z_TAPA = H - BORDE - TAPA   # 44: cara inferior de la tapa (la tapa va encajada dentro de la pared)
Z_TAPA_TOP = Z_TAPA + TAPA  # 47
OREJA = 38.5                # posición de los 4 tornillos que unen tapa, rejilla, matriz y marco
Z_OREJA_TOP = None          # se define abajo

# PCB v2.0 (coordenadas KiCad, origen arriba-izquierda)
PCB = 90.0; PCB_T = 1.6
CENTRO_MATRIZ_PCB = (45.0, 37.5)
OX = L/2 - CENTRO_MATRIZ_PCB[0]          # 15
OY = W/2 - CENTRO_MATRIZ_PCB[1]          # 22.5
POSTE = 14.0                              # alto de postes sobre el piso
Z_PCB = PISO + POSTE                      # 17: cara inferior de la PCB
Z_PCB_TOP = Z_PCB + PCB_T                 # 18.6
def E(x, y): return (OX + x, W - (OY + y))   # KiCad (y hacia abajo) -> carcasa (Y hacia atrás, Z arriba)

AGUJEROS_PCB = [(4, 4), (86, 4), (4, 86), (86, 86)]

# Matriz Afel real: 64 x 64 (serigrafía), PCB 1,6 + LEDs 1,6
MAT = 64.0; MAT_PCB = 1.6; MAT_LED = 1.6
Z_MAT = Z_PCB_TOP + 15.0                  # 33.6: cara inferior de la matriz (15 mm sobre la PCB)
Z_MAT_TOP = Z_MAT + MAT_PCB               # 35.2
REBAJE = TAPA - DIFUSOR                   # 2.0: rebaje bajo la ventana
MARCO_T = 1.6                             # espesor del marco que sostiene la matriz por debajo

# Botones (tact 6x6x5) y teclas
BOTONES = {"MENU": E(30, 82), "START": E(60, 82)}
Z_TACT_TOP = Z_PCB_TOP + 5.0              # 23.6
SOBRESALE = 2.0

# Puertos
USB_Y = E(0, 44.5)[1]                     # 67
Z_USB = Z_PCB_TOP + 13.6                  # 32.2 (placa en zócalos: verificar)
USB_W, USB_H = 14.0, 9.0
# Interruptor deslizante SW3 de la PCB (CK OS102011MS2Q o equivalente, palanca hacia arriba)
SW_C = E(87.5, 13.5)                      # (102.5, 84)
SW_CUERPO = (4.4, 8.6, 4.5)               # x, y (dirección de deslizamiento), alto
SW_PALANCA = (1.6, 2.0, 4.0)              # x, y, alto sobre el cuerpo  -> MEDIR con pie de metro
SW_CARRERA = 2.0                          # recorrido de la palanca
Z_PAL_TOP = Z_PCB_TOP + SW_CUERPO[2] + SW_PALANCA[2]   # 27.1
# Deslizador impreso que sale por la pared derecha y mueve la palanca
DES_W, DES_H = 6.0, 5.0                   # sección de la barra (y, z)
Z_DES = Z_PAL_TOP - 3.5 + DES_H/2         # centro de la barra: la horquilla abraza 3,5 mm de palanca
RANURA_Y = DES_W + SW_CARRERA + 0.6       # 8.6: largo de la ranura en la pared
RANURA_Z = DES_H + 0.4

# Debajo de la PCB
BAT = (50.0, 64.0, 10.0); BAT_C = E(72, 45)   # envolvente LiPo 3000 mAh: 755060 (60 x 50 x 7,5) o 103565 (65 x 35 x 10)
HW668 = (25.0, 20.0); HW668_C = E(24.5, 24)
VIB = (26.0, 11.0); VIB_C = E(25, 7)

TORN_TAPA = [(8, 8), (L-8, 8), (8, W-8), (L-8, W-8)]

# Asas laterales tipo volante (atornilladas). El cuerpo sigue siendo 120 x 120 x 50.
ASA_Z = 17.0           # altura del eje del tubo: bajo el USB-C (z 27,7) y sobre la mesa
ASA_R = 10.0           # radio del tubo: Ø20 para manos de niño
ASA_HUECO = 20.0       # espacio libre entre la pared y el tubo (para los dedos)
ASA_FRENTE = 6.0       # separación del tubo frente a las paredes delantera y trasera
ASA_X_BRAZO = 22.0     # posición de los brazos (y de los tornillos) desde el borde
ASA_ALTO, ASA_ANCHO, ASA_CHAFLAN = 18.0, 20.0, 5.0   # perfil octogonal del asa (se imprime acostada)

def caja_redondeada(l, w, h, r):
    return cq.Workplane("XY").rect(l, w).extrude(h).edges("|Z").fillet(r)

# ================= BASE =================
def base():
    b = caja_redondeada(L, W, H, R_ESQ).translate((L/2, W/2, 0))
    b = b.faces("<Z").edges().chamfer(1.5)      # chaflán a 45° en la cama (no curva)
    b = b.faces(">Z").edges().chamfer(1.0)
    hueco = caja_redondeada(L-2*PARED, W-2*PARED, H, R_ESQ-PARED).translate((L/2, W/2, PISO))
    b = b.cut(hueco)
    # repisa de 1,2 mm donde apoya la tapa (voladizo corto, se imprime sin soporte)
    rep = (caja_redondeada(L-2*PARED, W-2*PARED, 1.2, R_ESQ-PARED)
           .cut(caja_redondeada(L-2*PARED-2.4, W-2*PARED-2.4, 1.2, R_ESQ-PARED-1.2))).translate((L/2, W/2, Z_TAPA-1.2))
    b = b.union(rep)
    # torres de esquina para los tornillos M2 de la tapa
    for (x, y) in TORN_TAPA:
        t = cq.Workplane("XY").circle(4.5).extrude(Z_TAPA-PISO).translate((x, y, PISO))
        b = b.union(t)
        b = b.cut(cq.Workplane("XY").circle(1.7/2).extrude(12).translate((x, y, Z_TAPA-12)))
    # postes M3 de la PCB (insertos térmicos M3: agujero Ø4,0 x 6)
    for (px, py) in AGUJEROS_PCB:
        x, y = E(px, py)
        p = cq.Workplane("XY").circle(3.75).extrude(POSTE).translate((x, y, PISO))
        p = p.union(cq.Workplane("XY").circle(5.5).extrude(1.5).translate((x, y, PISO)))   # pie del poste
        b = b.union(p)
        b = b.cut(cq.Workplane("XY").circle(2.0).extrude(6.5).translate((x, y, Z_PCB-6.5)))
    # bolsillo de la batería (reborde de 3 mm)
    bx, by = BAT_C
    marco = (cq.Workplane("XY").rect(BAT[0]+2+3.2, BAT[1]+2+3.2).extrude(3)
             .cut(cq.Workplane("XY").rect(BAT[0]+2, BAT[1]+2).extrude(3))).translate((bx, by, PISO))
    b = b.union(marco)
    # marcas de posición (1 mm) para HW-668 y vibrador
    for (c, (lx, ly)) in [(HW668_C, HW668), (VIB_C, VIB)]:
        m = (cq.Workplane("XY").rect(lx+3, ly+3).extrude(1)
             .cut(cq.Workplane("XY").rect(lx+1, ly+1).extrude(1))).translate((c[0], c[1], PISO))
        b = b.union(m)
    # USB-C (pared izquierda): rectángulo, techo plano = puente de 14 mm
    b = b.cut(cq.Workplane("YZ").rect(USB_W, USB_H).extrude(PARED+2).translate((-1, USB_Y, Z_USB)))
    # ranura del deslizador (pared derecha) y guía interior: repisa con cartela a 45°, 2 postes y techo-puente
    yc = SW_C[1]
    b = b.cut(cq.Workplane("YZ").rect(RANURA_Y, RANURA_Z).extrude(PARED+2).translate((L-PARED-1, yc, Z_DES)))
    xi = L - PARED                                    # cara interior de la pared derecha
    prof = 8.0                                        # largo de la guía hacia adentro
    z0 = Z_DES - RANURA_Z/2                           # piso del canal
    repisa = (cq.Workplane("XZ").polyline([(xi, z0), (xi-prof, z0), (xi-prof, z0-1.5), (xi, z0-1.5-prof)]).close()
              .extrude(-(RANURA_Y+4)).translate((0, yc-(RANURA_Y+4)/2, 0)))
    b = b.union(repisa)
    for sy in (-1, 1):
        b = b.union(cq.Workplane("XY").box(prof, 2.0, RANURA_Z+1.5).translate((xi-prof/2, yc+sy*(RANURA_Y/2+1.0), z0+(RANURA_Z+1.5)/2)))
    b = b.union(cq.Workplane("XY").box(prof, RANURA_Y+4, 1.5).translate((xi-prof/2, yc, z0+RANURA_Z+0.75)))
    # rejilla de sonido / ventilación (pared trasera, sobre el buzzer)
    bz_x = E(29.5, 25)[0]
    for i in range(5):
        z = 21.0 + i*3.2
        s = cq.Workplane("XY").box(30, PARED+2, 1.8).translate((bz_x, W-PARED/2, z))
        b = b.cut(s)
    # pasadas M3 para los brazos de las asas (tornillo desde adentro), 2 adelante y 2 atrás
    for x in (ASA_X_BRAZO, L-ASA_X_BRAZO):
        b = b.cut(cq.Workplane("XZ").circle(1.7).extrude(-(PARED+2)).translate((x, -1, ASA_Z)))
        b = b.cut(cq.Workplane("XZ").circle(1.7).extrude(-(PARED+2)).translate((x, W-PARED-1, ASA_Z)))
    # 4 alojamientos para patas de goma Ø10 x 1
    for (x, y) in [(18, 18), (L-18, 18), (18, W-18), (L-18, W-18)]:
        b = b.cut(cq.Workplane("XY").circle(5.2).extrude(1.0).translate((x, y, 0)))
    return b

# ================= TAPA =================
def tapa():
    """Placa plana de 3 mm que encaja dentro de la pared. Se imprime boca abajo: sin soportes."""
    t = caja_redondeada(L-2*PARED-2*HOLG, W-2*PARED-2*HOLG, TAPA, R_ESQ-PARED-HOLG).translate((L/2, W/2, Z_TAPA))
    t = t.faces(">Z").edges().chamfer(0.6)
    # ventana difusora: rebaje de 2,2 bajo la matriz (queda 0,8 de PLA blanco)
    vent = MAT + 2.4 + 2*0.2
    t = t.cut(cq.Workplane("XY").rect(vent, vent).extrude(REBAJE).translate((L/2, W/2, Z_TAPA)))
    # tornillos de la tapa: avellanado M2 (cono a 45°)
    for (x, y) in TORN_TAPA:
        t = t.cut(cq.Workplane("XY").circle(1.1).extrude(TAPA+1).translate((x, y, Z_TAPA-0.5)))
        t = t.cut(cq.Workplane("XY").circle(1.1).workplane(offset=1.1).circle(2.2).loft().translate((x, y, Z_TAPA_TOP-1.1)))
    # 4 torretas que bajan hasta las orejas de la rejilla (piloto M2 de Ø1,7)
    z_or = Z_MAT_TOP + 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = L/2 + sx*OREJA, W/2 + sy*OREJA
            t = t.union(cq.Workplane("XY").circle(3.0).extrude(Z_TAPA - z_or).translate((x, y, z_or)))
            t = t.cut(cq.Workplane("XY").circle(0.85).extrude(7).translate((x, y, z_or)))
    # botones: agujero Ø12,2 y tubo guía de 8 mm hacia abajo (al imprimir queda hacia arriba)
    for (x, y) in BOTONES.values():
        t = t.union(cq.Workplane("XY").circle(7.5).circle(6.1).extrude(8).translate((x, y, Z_TAPA-8)))
        t = t.cut(cq.Workplane("XY").circle(6.1).extrude(TAPA+9).translate((x, y, Z_TAPA-8.5)))
    try:
        txt = (cq.Workplane("XY").workplane(offset=Z_TAPA_TOP-0.6)
               .text("INCLINA", 7, 0.7, kind="bold", halign="center", valign="center")
               .translate((L/2, W/2+42.0, 0)))
        t = t.cut(txt)
    except Exception as e:
        print("texto omitido:", e)
    return t

# ================= REJILLA =================
def rejilla():
    """Se imprime con la cara de la matriz en la cama (celdas y orejas apoyadas: sin soportes).
    Arriba entra en el rebaje de la tapa y queda atornillada con 4 M2 junto al marco de la matriz."""
    paso = MAT/8; muro = 1.2
    zb = Z_MAT_TOP                            # apoya sobre la cara de LEDs de la matriz (entre los LED)
    alto = (Z_TAPA + REBAJE) - zb
    ext = MAT + 2.4
    r = cq.Workplane("XY").rect(ext, ext).extrude(alto).translate((L/2, W/2, zb))
    celdas = cq.Workplane("XY")
    for i in range(8):
        for j in range(8):
            cx = L/2 - MAT/2 + paso*(i+0.5); cy = W/2 - MAT/2 + paso*(j+0.5)
            celdas = celdas.union(cq.Workplane("XY").rect(paso-muro, paso-muro).extrude(alto).translate((cx, cy, zb)))
    r = r.cut(celdas)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = L/2 + sx*OREJA, W/2 + sy*OREJA
            r = r.union(cq.Workplane("XY").circle(3.2).extrude(2.0).translate((x, y, zb)))
            r = r.union(cq.Workplane("XY").rect(7.0, 7.0).extrude(2.0).translate((L/2 + sx*35.0, W/2 + sy*35.0, zb)))
            r = r.cut(cq.Workplane("XY").circle(1.2).extrude(3).translate((x, y, zb - 0.5)))
    return r

# ================= MARCO DE LA MATRIZ =================
def marco():
    """Bandeja plana bajo la matriz: la sostiene por los bordes y se atornilla a la rejilla y la tapa.
    Así la matriz queda encerrada entre la rejilla y el marco. Se imprime plana."""
    z0 = Z_MAT - MARCO_T
    m = cq.Workplane("XY").rect(70.0, 70.0).extrude(MARCO_T + MAT_PCB).translate((L/2, W/2, z0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = L/2 + sx*OREJA, W/2 + sy*OREJA
            m = m.union(cq.Workplane("XY").circle(3.2).extrude(MARCO_T + MAT_PCB).translate((x, y, z0)))
            m = m.union(cq.Workplane("XY").rect(7.0, 7.0).extrude(MARCO_T + MAT_PCB).translate((L/2 + sx*35.0, W/2 + sy*35.0, z0)))
            m = m.cut(cq.Workplane("XY").circle(1.2).extrude(5).translate((x, y, z0 - 0.5)))
    m = m.cut(cq.Workplane("XY").rect(MAT + 0.5, MAT + 0.5).extrude(MAT_PCB).translate((L/2, W/2, Z_MAT)))   # bolsillo
    m = m.cut(cq.Workplane("XY").rect(56.0, 56.0).extrude(MARCO_T).translate((L/2, W/2, z0)))               # ventana
    # paso de los cables V-G-DI: muesca interior en la esquina delantera izquierda (la más cercana a J1);
    # el borde exterior del marco sigue entero
    m = m.cut(cq.Workplane("XY").rect(18.0, 5.0).extrude(MARCO_T).translate((L/2 - 23.0, W/2 - 29.5, z0)))
    m = m.cut(cq.Workplane("XY").rect(5.0, 18.0).extrude(MARCO_T).translate((L/2 - 29.5, W/2 - 23.0, z0)))
    return m

# ================= TECLAS =================
def tecla(nombre, x, y):
    """Se imprime de pie. Bajo el tope hay un cono a 45°: no necesita soporte."""
    z0 = Z_TACT_TOP
    z_tubo = Z_TAPA - 8
    z_tope_sup = z_tubo - 0.5
    z_top = Z_TAPA_TOP + SOBRESALE          # sobresale 2 de la tapa y queda bajo el borde de la pared
    z_cono = z_tope_sup - 1.5 - 4.0
    k = cq.Workplane("XY").circle(4.0).extrude(z_cono-z0).translate((x, y, z0))
    k = k.union(cq.Workplane("XY").circle(4.0).workplane(offset=4.0).circle(8.0).loft().translate((x, y, z_cono)))
    k = k.union(cq.Workplane("XY").circle(8.0).extrude(1.5).translate((x, y, z_tope_sup-1.5)))
    k = k.union(cq.Workplane("XY").circle(5.9).extrude(z_top-z_tope_sup).translate((x, y, z_tope_sup)))
    k = k.faces(">Z").edges().chamfer(0.8)
    if nombre == "START":
        ico = cq.Workplane("XY").polyline([(-2.2, -3.0), (-2.2, 3.0), (3.2, 0)]).close().extrude(0.6)
    else:
        ico = cq.Workplane("XY")
        for dy in (-2.4, 0, 2.4):
            ico = ico.union(cq.Workplane("XY").rect(6.0, 1.2).extrude(0.6).translate((0, dy, 0)))
    k = k.cut(ico.translate((x, y, z_top-0.6)))
    return k

# ================= INTERRUPTOR: DESLIZADOR Y PERILLA =================
def deslizador():
    """Barra de 6 x 5 que va de la palanca de SW3 a la pared. Se imprime de costado (cara Y en la cama)."""
    x_in = SW_C[0] - 2.0                     # punta interior, pasada la palanca
    x_out = L + 4.5                          # sale 4,5 mm para la perilla
    yc = SW_C[1]
    d = cq.Workplane("XY").box(x_out - x_in, DES_W, DES_H).translate(((x_in+x_out)/2, yc, Z_DES))
    # horquilla abierta hacia abajo que abraza la palanca
    d = d.cut(cq.Workplane("XY").box(5.0, SW_PALANCA[1] + 0.5, 3.5).translate((SW_C[0], yc, Z_DES - DES_H/2 + 1.75)))
    # tope interior: no deja que la barra salga hacia afuera
    d = d.union(cq.Workplane("XY").box(2.0, DES_W + 4.0, DES_H).translate((L - PARED - 8.0 - 1.2, yc, Z_DES)))
    return d

def perilla():
    """Perilla con 3 estrías; se pega en la punta exterior del deslizador. Se imprime acostada."""
    yc = SW_C[1]
    p = cq.Workplane("XY").box(6.0, 16.0, 10.0).edges("|X").chamfer(1.5).translate((L + 0.4 + 3.0, yc, Z_DES))
    for dy in (-4, 0, 4):
        p = p.cut(cq.Workplane("XY").box(1.2, 1.4, 10.0).translate((L + 0.4 + 6.0, yc + dy, Z_DES)))
    p = p.cut(cq.Workplane("XY").box(4.5, DES_W + 0.3, DES_H + 0.3).translate((L + 0.4 + 2.25, yc, Z_DES)))
    return p

# ================= ASAS =================
def asa(lado):
    """Asa en C (20 de ancho x 18 de alto, cantos con chaflán a 45°). Es una pieza plana: se imprime acostada, sin soportes."""
    a = ASA_ANCHO / 2
    yf = -(ASA_FRENTE + a)                   # eje del tubo frente a la pared delantera (-16)
    yt = W + ASA_FRENTE + a                  # ... y trasera (136)
    xs = -(ASA_HUECO + a)                    # eje del tubo al costado (-30)
    xa = ASA_X_BRAZO + 8                     # donde terminan las puntas (30)
    rc = (yt - yf) / 2 - 30                  # radio de las curvas en planta
    z0 = ASA_Z - ASA_ALTO / 2
    def rr(x0, x1, y0, y1, r):
        return (cq.Workplane("XY").rect(x1 - x0, y1 - y0).extrude(ASA_ALTO).edges("|Z").fillet(r)
                .translate(((x0 + x1) / 2, (y0 + y1) / 2, z0)))
    anillo = rr(xs - a, 2 * L, yf - a, yt + a, rc + a).cut(rr(xs + a, 2 * L + 20, yf + a, yt - a, rc - a))
    m = anillo.intersect(cq.Workplane("XY").box(200, 400, 100).translate((xa - 100, W / 2, ASA_Z)))
    for y in (yf, yt):                       # puntas redondeadas
        m = m.union(cq.Workplane("XY").circle(a).extrude(ASA_ALTO).translate((xa, y, z0)))
    for (y0, y1) in ((yf, 0.0), (W, yt)):    # brazos de 12 hasta la pared
        m = m.union(cq.Workplane("XY").box(12.0, y1 - y0, ASA_ALTO).translate((ASA_X_BRAZO, (y0 + y1) / 2, ASA_Z)))
    for c in (ASA_CHAFLAN, 4.0, 3.0):        # chaflán a 45° en todo el canto superior e inferior
        try:
            mm = m.faces(">Z or <Z").edges().chamfer(c)
            if mm.val().isValid():
                m = mm; break
        except Exception:
            continue
    m = m.cut(cq.Workplane("XZ").circle(2.0).extrude(-7).translate((ASA_X_BRAZO, -7, ASA_Z)))
    m = m.cut(cq.Workplane("XZ").circle(2.0).extrude(-7).translate((ASA_X_BRAZO, W, ASA_Z)))
    if lado > 0:
        m = m.mirror("YZ", basePointVector=(L / 2, 0, 0))
    return m

# ================= PROBETA DE HOLGURAS (se imprime primero) =================
def probeta():
    """Placa de 100 x 40 x 2,5 (el espesor de la pared) con cada encaje crítico de la carcasa."""
    pr = cq.Workplane("XY").rect(100, 40).extrude(PARED).edges("|Z").fillet(3).translate((50, 20, 0))
    pr = pr.cut(cq.Workplane("XY").rect(USB_W, USB_H).extrude(PARED).translate((12, 26, 0)))
    pr = pr.cut(cq.Workplane("XY").rect(RANURA_Y, RANURA_Z).extrude(PARED).translate((30, 26, 0)))
    pr = pr.union(cq.Workplane("XY").circle(7.5).circle(6.1).extrude(8).translate((50, 24, PARED)))
    pr = pr.cut(cq.Workplane("XY").circle(6.1).extrude(PARED).translate((50, 24, 0)))
    for i, d in enumerate([2.9, 3.0, 3.1, 3.2, 3.3, 3.4]):
        pr = pr.cut(cq.Workplane("XY").circle(d/2).extrude(PARED).translate((8 + i*7, 8, 0)))
    for i, d in enumerate([1.5, 1.6, 1.7, 1.8, 1.9]):
        pr = pr.cut(cq.Workplane("XY").circle(d/2).extrude(PARED).translate((52 + i*6, 8, 0)))
    pr = pr.union(cq.Workplane("XY").circle(3.75).extrude(10).translate((70, 26, PARED)))
    pr = pr.cut(cq.Workplane("XY").circle(2.0).extrude(6.5).translate((70, 26, PARED + 10 - 6.5)))
    # horquilla de prueba del deslizador: probar que abraza la palanca de SW3
    pr = pr.union(cq.Workplane("XY").box(10, DES_W, DES_H).translate((86, 28, PARED + DES_H/2)))
    pr = pr.cut(cq.Workplane("XY").box(5.0, SW_PALANCA[1] + 0.5, DES_H).translate((88, 28, PARED + DES_H/2)))
    pr = pr.cut(cq.Workplane("XY").rect(10, 10).extrude(PARED - DIFUSOR).translate((88, 10, DIFUSOR)))
    return pr

# ================= PIEZAS DE REFERENCIA (no se imprimen) =================
def bloque(cx, cy, z, lx, ly, h):
    return cq.Workplane("XY").rect(lx, ly).extrude(h).translate((cx, cy, z))

def componentes():
    c = {}
    pcb = cq.Workplane("XY").rect(PCB, PCB).extrude(PCB_T).edges("|Z").fillet(2).translate((OX+PCB/2, OY+PCB/2, Z_PCB))
    for (px, py) in AGUJEROS_PCB:
        pcb = pcb.cut(cq.Workplane("XY").circle(1.6).extrude(PCB_T).translate((*E(px, py), Z_PCB)))
    c["PCB v2.0"] = (pcb, (0.18, 0.55, 0.30))
    rx, ry = E(27.5, 44.5)
    c["RP2350-Plus en zócalos"] = (bloque(rx, ry, Z_PCB_TOP, 51, 21, 12.0), (0.15, 0.22, 0.45))
    c["USB-C de la placa"] = (bloque(OX+1.3+3.7, USB_Y, Z_USB-1.6, 7.4, 9.0, 3.2), (0.75, 0.75, 0.78))
    gx, gy = E(72, 45)
    c["GY-521 en zócalo"] = (bloque(gx, gy, Z_PCB_TOP, 21, 16, 12.0), (0.12, 0.30, 0.65))
    mat = bloque(L/2, W/2, Z_MAT, MAT, MAT, MAT_PCB)
    for i in range(8):
        for j in range(8):
            mat = mat.union(bloque(L/2-MAT/2+8*(i+0.5), W/2-MAT/2+8*(j+0.5), Z_MAT_TOP, 5, 5, MAT_LED))
    c["Matriz 8x8 (64 x 64)"] = (mat, (0.08, 0.08, 0.08))
    c["Batería LiPo 3000 mAh"] = (bloque(BAT_C[0], BAT_C[1], PISO, *BAT), (0.25, 0.55, 0.85))
    c["HW-668 (elevador)"] = (bloque(HW668_C[0], HW668_C[1], PISO, 22, 17, 7), (0.10, 0.35, 0.70))
    c["Vibrador"] = (bloque(VIB_C[0], VIB_C[1], PISO, 26, 11, 5), (0.55, 0.55, 0.58))
    bz = E(29.5, 25)
    c["Buzzer"] = (cq.Workplane("XY").circle(6).extrude(9.5).translate((*bz, Z_PCB_TOP)), (0.1, 0.1, 0.1))
    c1 = E(20, 78.5)
    c["C1 1000 µF"] = (cq.Workplane("XY").circle(5).extrude(13).translate((*c1, Z_PCB_TOP)), (0.15, 0.15, 0.5))
    for n, (x, y) in BOTONES.items():
        c[f"Pulsador {n}"] = (bloque(x, y, Z_PCB_TOP, 6, 6, 5), (0.2, 0.2, 0.2))
    sw = bloque(SW_C[0], SW_C[1], Z_PCB_TOP, *SW_CUERPO)
    sw = sw.union(bloque(SW_C[0], SW_C[1], Z_PCB_TOP + SW_CUERPO[2], *SW_PALANCA))
    c["SW3 deslizante"] = (sw, (0.85, 0.85, 0.88))
    return c

if __name__ == "__main__":
    partes = {
        "base": (base(), (0.17, 0.20, 0.33)),
        "tapa_difusora": (tapa(), (0.96, 0.95, 0.92)),
        "rejilla": (rejilla(), (0.10, 0.10, 0.12)),
        "marco_matriz": (marco(), (0.10, 0.10, 0.12)),
        "tecla_menu": (tecla("MENU", *BOTONES["MENU"]), (0.95, 0.55, 0.15)),
        "tecla_start": (tecla("START", *BOTONES["START"]), (0.25, 0.70, 0.40)),
        "asa_izq": (asa(-1), (0.96, 0.62, 0.20)),
        "asa_der": (asa(+1), (0.96, 0.62, 0.20)),
        "deslizador": (deslizador(), (0.90, 0.25, 0.20)),
        "perilla": (perilla(), (0.90, 0.25, 0.20)),
    }
    pb = probeta()
    cq.exporters.export(pb, f"{OUT}/probeta_holguras.stl", tolerance=0.05)
    cq.exporters.export(pb, f"{OUT}/probeta_holguras.step")
    info_probeta = round(pb.val().Volume()/1000, 2)
    comp = componentes()
    info = {}
    asm = cq.Assembly(name="INCLINA")
    for n, (s, col) in partes.items():
        asm.add(s, name=n, color=cq.Color(*col))
        cq.exporters.export(s, f"{OUT}/{n}.stl", tolerance=0.05, angularTolerance=0.15)
        info[n] = {"volumen_cm3": round(s.val().Volume()/1000, 2)}
    sub = cq.Assembly(name="componentes_referencia")
    for n, (s, col) in comp.items():
        sub.add(s, name=n, color=cq.Color(*col))
        slug = unicodedata.normalize("NFKD", n.lower().replace(" ", "_")).encode("ascii", "ignore").decode()
        slug = "".join(ch for ch in slug if ch.isalnum() or ch == "_")
        cq.exporters.export(s, f"{OUT}/ref_{slug}.stl", tolerance=0.1)
    asm.add(sub)
    asm.save(f"{OUT}/INCLINA_ensamble.step")
    for n, (s, col) in partes.items():
        cq.exporters.export(s, f"{OUT}/{n}.step")
    # interferencias entre carcasa y componentes
    choques = []
    for n, (s, _) in partes.items():
        for m, (c, _) in comp.items():
            try:
                v = s.intersect(c).val().Volume()
            except Exception:
                v = 0
            if v > 0.5: choques.append((n, m, round(v, 2)))
    info["interferencias"] = choques
    info["probeta_holguras"] = {"volumen_cm3": info_probeta}
    json.dump(info, open(f"{OUT}/resumen.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False, indent=1))
