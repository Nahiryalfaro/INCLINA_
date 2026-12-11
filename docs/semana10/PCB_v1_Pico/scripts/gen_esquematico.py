#!/usr/bin/env python3
"""Genera el proyecto KiCad INCLINA: esquematico, .kicad_pro con las reglas DFM y un .kicad_pcb con solo el contorno.

Ejecutar desde la carpeta raiz del proyecto (donde esta ESPECIFICACION.md), con cualquier Python 3.8+:
    python scripts/gen_esquematico.py

Las tablas de abajo copian las secciones 2 a 7 de ESPECIFICACION.md. Los simbolos se copian integros de las librerias
oficiales de KiCad 9 (no se inventa geometria) y las posiciones de los pines se leen del propio simbolo. Los UUID son
deterministas (uuid5), asi que re-ejecutar el script regenera exactamente el mismo esquematico y no rompe la paridad
con el PCB. Formato de archivo de KiCad 9 (kicad_sch 20250114, kicad_pcb 20241229); KiCad 10 los abre y los convierte.
"""
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import Str, dumps, find, find_all, loads  # noqa: E402

PROYECTO = "INCLINA"
CANDIDATOS_LIBS = [os.environ.get("KICAD9_SYMBOL_DIR"), r"C:\Program Files\KiCad\9.0\share\kicad\symbols",
                   r"C:\Program Files\KiCad\10.0\share\kicad\symbols", "/usr/share/kicad/symbols",
                   "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"]
LIBS = next((c for c in CANDIDATOS_LIBS if c and os.path.isdir(c)), None)
NS = uuid.uuid5(uuid.NAMESPACE_URL, "https://uai.cl/ind474/" + PROYECTO)


def uid(clave):
    return Str(str(uuid.uuid5(NS, clave)))


ROOT = uid("root")

# ---- Seccion 4: huellas -----------------------------------------------------------------------------------------
H_PICO = "Module:RaspberryPi_Pico_Common_THT"
H_SOCKET8 = "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical"
H_XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
H_XH3 = "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"
H_SW = "Button_Switch_THT:SW_PUSH-12mm"
H_DO41 = "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal"
H_DO35 = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
H_TO92 = "Package_TO_SOT_THT:TO-92_Inline_Wide"
H_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
H_CP = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
H_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
H_BZ = "Buzzer_Beeper:Buzzer_12x9.5RM7.6"
H_HOLE = "MountingHole:MountingHole_3.2mm_M3"

# ---- Seccion 5: pines de la Pico (numero de pin fisico -> red). Lo que no esta aqui se marca como no conectado ----
PICO = {
    39: "VSYS", 34: "VBAT_ADC", 31: "LED_DIN_PICO", 29: "BUZZ_PWM", 25: "I2C_SCL", 24: "I2C_SDA",
    22: "IMU_INT", 21: "VIB_PWM", 19: "BTN_MENU", 20: "BTN_REINICIO",
}
PICO_GND = (3, 33)            # GND visible (los otros 6 GND estan ocultos en el mismo punto) y AGND
IMU = {1: "VBAT", 2: "GND", 3: "I2C_SCL", 4: "I2C_SDA", 8: "IMU_INT"}  # J3; 5, 6 y 7 sin conectar
NOMBRES_IMU = "VCC GND SCL SDA XDA XCL AD0 INT".split()

# ---- Secciones 6 y 7: contorno y reglas DFM ---------------------------------------------------------------------
ANCHO, ALTO, RADIO = 90.0, 90.0, 4.0
REGLAS_DFM = {  # -> board.design_settings.rules del .kicad_pro
    "min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.6, "min_via_annular_width": 0.15,
    "min_through_hole_diameter": 0.3, "min_copper_edge_clearance": 0.3, "min_hole_to_hole": 0.25,
    "min_hole_clearance": 0.25, "min_text_height": 1.0, "min_text_thickness": 0.15,
    "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "min_connection": 0.0, "min_resolved_spokes": 2,
    "min_silk_clearance": 0.0, "max_error": 0.005, "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True, "min_groove_width": 0.0,
}
CLASE_BASE = {
    "bus_width": 12, "wire_width": 6, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
    "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
    "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
}
NET_CLASSES = [
    dict(CLASE_BASE, name="Default", clearance=0.2, track_width=0.3, via_diameter=0.8, via_drill=0.4,
         priority=2147483647),
    dict(CLASE_BASE, name="Potencia", clearance=0.2, track_width=0.6, via_diameter=0.8, via_drill=0.4, priority=0),
]
REDES_POTENCIA = ["/VBAT", "/VBAT_IN", "/VSYS"]
EXCLUSIONES_ERC = []  # [clave serializada del aviso, comentario]; la llena esquematico()


# ---- Simbolos oficiales -----------------------------------------------------------------------------------------
_CACHE = {}


def simbolo_oficial(lib_id):
    """Copia integra del simbolo de la libreria oficial, renombrado "Lib:Nombre" como lo guarda KiCad."""
    if lib_id in _CACHE:
        return _CACHE[lib_id]
    lib, nombre = lib_id.split(":")
    if not LIBS:
        sys.exit("No encuentro las librerias de simbolos de KiCad. Define KICAD9_SYMBOL_DIR con su ruta.")
    with open(os.path.join(LIBS, lib + ".kicad_sym"), encoding="utf-8") as f:
        arbol = loads(f.read())
    for s in find_all(arbol, "symbol"):
        if s[1] == nombre:
            if find(s, "extends"):
                sys.exit(f"{lib_id} deriva de otro simbolo; hay que copiar tambien el padre.")
            copia = list(s)
            copia[1] = Str(lib_id)
            _CACHE[lib_id] = copia
            return copia
    sys.exit(f"No encuentro el simbolo {nombre} en {lib}.kicad_sym")


def pines_de(lib_id):
    """numero -> lista de (x, y, angulo) en coordenadas del simbolo (Y hacia arriba)."""
    out = {}
    for unidad in find_all(simbolo_oficial(lib_id), "symbol"):
        for p in find_all(unidad, "pin"):
            at = find(p, "at")
            out.setdefault(str(find(p, "number")[1]), []).append((float(at[1]), float(at[2]), float(at[3])))
    return out


# ---- Esquematico ------------------------------------------------------------------------------------------------
def r(v):
    return round(v + 0.0, 4)


def efectos(justify=None, hide=False, size=1.27, bold=False):
    font = ["font", ["size", size, size]]
    if bold:
        font += [["thickness", round(size * 0.2, 3)], ["bold", "yes"]]
    e = ["effects", font]
    if justify:
        e.append(["justify", *justify.split()])
    if hide:
        e.append(["hide", "yes"])
    return e


class Esquematico:
    def __init__(self):
        self.items, self.cont, self.simbolos = [], {}, {}
        self.n_pwr = 0

    def clave(self, base):
        self.cont[base] = self.cont.get(base, 0) + 1
        return f"{base}/{self.cont[base]}"

    # -- elementos basicos
    def wire(self, *pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.items.append(["wire", ["pts", ["xy", r(x1), r(y1)], ["xy", r(x2), r(y2)]],
                               ["stroke", ["width", 0], ["type", "default"]], ["uuid", uid(self.clave("wire"))]])

    def junction(self, x, y):
        self.items.append(["junction", ["at", r(x), r(y)], ["diameter", 0], ["color", 0, 0, 0, 0],
                           ["uuid", uid(self.clave("junction"))]])

    def label(self, texto, x, y, izquierda=False):
        """Etiqueta local. izquierda=True: el texto se extiende hacia la izquierda del anclaje."""
        ang, just = (180, "right bottom") if izquierda else (0, "left bottom")
        self.items.append(["label", Str(texto), ["at", r(x), r(y), ang], ["fields_autoplaced", "yes"],
                           efectos(just), ["uuid", uid(self.clave("label"))]])

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", r(x), r(y)], ["uuid", uid(self.clave("nc"))]])

    def texto(self, t, x, y, size=1.27, bold=False):
        self.items.append(["text", Str(t), ["exclude_from_sim", "no"], ["at", r(x), r(y), 0],
                           efectos("left bottom", size=size, bold=bold), ["uuid", uid(self.clave("text"))]])

    def marco(self, titulo, x1, y1, x2, y2):
        self.items.append(["rectangle", ["start", r(x1), r(y1)], ["end", r(x2), r(y2)],
                           ["stroke", ["width", 0], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", uid(self.clave("rect"))]])
        self.texto(titulo, x1 + 1.27, y1 - 1.27, size=2.0, bold=True)

    # -- simbolos
    def simbolo(self, lib_id, ref, valor, huella, x, y, desc, ref_at, val_at, in_bom=True, on_board=True,
                datasheet="", oculto_valor=False, oculto_ref=False, angulo=0):
        simbolo_oficial(lib_id)
        s = ["symbol", ["lib_id", Str(lib_id)], ["at", r(x), r(y), angulo], ["unit", 1], ["exclude_from_sim", "no"],
             ["in_bom", "yes" if in_bom else "no"], ["on_board", "yes" if on_board else "no"], ["dnp", "no"],
             ["uuid", uid("sym/" + ref)]]
        (rx, ry, rj), (vx, vy, vj) = ref_at, val_at
        s += [["property", Str("Reference"), Str(ref), ["at", r(x + rx), r(y + ry), 0], efectos(rj, oculto_ref)],
              ["property", Str("Value"), Str(valor), ["at", r(x + vx), r(y + vy), 0], efectos(vj, oculto_valor)],
              ["property", Str("Footprint"), Str(huella), ["at", r(x), r(y), 0], efectos(hide=True)],
              ["property", Str("Datasheet"), Str(datasheet), ["at", r(x), r(y), 0], efectos(hide=True)],
              ["property", Str("Description"), Str(desc), ["at", r(x), r(y), 0], efectos(hide=True)]]
        for num in pines_de(lib_id):
            s.append(["pin", Str(num), ["uuid", uid(f"pin/{ref}/{num}")]])
        s.append(["instances", ["project", Str(PROYECTO),
                                ["path", Str("/" + ROOT), ["reference", Str(ref)], ["unit", 1]]]])
        self.items.append(s)
        self.simbolos[ref] = (lib_id, x, y)

    def potencia(self, lib_id, x, y, angulo=0):
        self.n_pwr += 1
        pref = "#FLG" if "FLAG" in lib_id else "#PWR"
        ref = f"{pref}{self.n_pwr:02d}"
        valor = lib_id.split(":")[1]
        val_at = (0, 3.81, None) if valor == "GND" else (0, -3.81, None)
        self.simbolo(lib_id, ref, valor, "", x, y, "", (0, 6.35, None), val_at, in_bom=False, on_board=True,
                     oculto_ref=True, angulo=angulo, oculto_valor=bool(angulo))  # girado: basta el triangulo

    def gnd(self, x, y, angulo=0):
        self.potencia("power:GND", x, y, angulo)

    def flag(self, x, y):
        self.potencia("power:PWR_FLAG", x, y)

    # -- pines
    def pin(self, ref, num):
        """Posicion (x, y) del pin en la hoja y direccion hacia afuera del simbolo (dx, dy)."""
        lib_id, x, y = self.simbolos[ref]
        px, py, ang = pines_de(lib_id)[str(num)][0]
        dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(ang) % 360]
        return (r(x + px), r(y - py)), (dx, dy)

    def a_red(self, ref, num, red, largo=5.08, rotar_gnd=False):
        """Tramo corto de cable hacia afuera del pin y etiqueta (o simbolo GND) al final."""
        (x, y), (dx, dy) = self.pin(ref, num)
        x2, y2 = r(x + dx * largo), r(y + dy * largo)
        self.wire((x, y), (x2, y2))
        if red == "GND":
            self.gnd(x2, y2, angulo={(-1, 0): 270, (1, 0): 90}.get((dx, dy), 0) if rotar_gnd else 0)
        else:
            self.label(red, x2, y2, izquierda=(dx < 0))
        return x2, y2

    def nc(self, ref, num):
        (x, y), _ = self.pin(ref, num)
        self.no_connect(x, y)


# Posiciones de texto de referencia/valor por tipo de simbolo: ((dx, dy, justify), (dx, dy, justify))
CAMPOS_R = ((2.54, -1.27, "left"), (2.54, 1.27, "left"))
CAMPOS_D = ((0, -3.81, None), (0, 3.81, None))
CAMPOS_Q = ((5.08, -1.27, "left"), (5.08, 1.27, "left"))
CAMPOS_SW = ((0, -5.08, None), (0, 3.81, None))


def campos_conector(npines):
    return ((0, -(npines / 2 + 0.5) * 2.54 - 1.27, None), (0, (npines / 2 + 0.5) * 2.54 + 1.27, None))


def esquematico():
    e = Esquematico()
    e.texto("INCLINA: placa base v1.0 (Raspberry Pi Pico)", 12.7, 10.16, size=3.0, bold=True)
    e.texto("Consola de laberinto por inclinación. IND474 UAI 2026. Todo THT, se suelda a mano.", 12.7, 15.24)

    # 1. Alimentacion y medicion de bateria ------------------------------------------------------------------
    e.marco("1. Alimentación y medición de batería", 12.7, 25.4, 139.7, 127.0)
    e.simbolo("Connector_Generic:Conn_01x02", "J1", "BAT", H_XH2, 38.1, 40.64,
              "Batería: OUT+ (pin 1) y OUT- (pin 2) del módulo cargador TP4056 USB-C", *campos_conector(2))
    e.a_red("J1", 1, "VBAT_IN")
    e.a_red("J1", 2, "GND")
    e.texto("J1: OUT+ / OUT- del TP4056", 45.72, 43.18)
    e.simbolo("Connector_Generic:Conn_01x02", "J2", "SWITCH", H_XH2, 38.1, 58.42,
              "Interruptor deslizante de encendido (0,5 A, pared derecha) entre VBAT_IN y VBAT", *campos_conector(2))
    e.a_red("J2", 1, "VBAT_IN")
    e.a_red("J2", 2, "VBAT")
    e.texto("J2: interruptor de la carcasa", 45.72, 60.96)

    e.simbolo("Device:D_Schottky", "D1", "1N5817", H_DO41, 104.14, 40.64,
              "Schottky de VBAT a VSYS: evita que el USB de la Pico cargue la batería", *CAMPOS_D)
    for num, red in ((1, "VSYS"), (2, "VBAT")):  # PWR_FLAG a 2,54 mm del pin y la etiqueta al final
        (px, py), (dx, _) = e.pin("D1", num)
        e.wire((px, py), (px + 2.54 * dx, py))
        e.wire((px + 2.54 * dx, py), (px + 7.62 * dx, py))
        e.flag(px + 2.54 * dx, py)
        e.label(red, px + 7.62 * dx, py, izquierda=(dx < 0))
    e.texto("D1: el USB de la Pico no carga la batería", 86.36, 50.8)

    e.simbolo("Device:C_Polarized", "C1", "470uF 10V", H_CP, 55.88, 76.2,
              "Electrolítico de entrada de la matriz (junto a J4)", *CAMPOS_R)
    e.simbolo("Device:C", "C2", "100nF", H_C, 71.12, 76.2, "Cerámico de entrada de la matriz (junto a J4)", *CAMPOS_R)
    (c1a, _), (c1b, _) = e.pin("C1", 1), e.pin("C1", 2)
    (c2a, _), (c2b, _) = e.pin("C2", 1), e.pin("C2", 2)
    e.wire(c1a, (c1a[0], c1a[1] - 2.54), (c2a[0], c2a[1] - 2.54), c2a)
    e.label("VBAT", c1a[0], c1a[1] - 2.54, izquierda=True)
    e.wire(c1b, (c1b[0], c1b[1] + 2.54), (c2b[0], c2b[1] + 2.54), c2b)
    e.gnd(c1b[0], c1b[1] + 2.54)
    e.texto("C1 y C2: junto a J4 (matriz)", 50.8, 96.52)

    e.simbolo("Device:R", "R4", "100k", H_R, 99.06, 66.04, "Divisor de batería, lado VBAT", *CAMPOS_R)
    e.simbolo("Device:R", "R5", "100k", H_R, 99.06, 81.28, "Divisor de batería, lado GND", *CAMPOS_R)
    e.simbolo("Device:C", "C3", "100nF", H_C, 111.76, 81.28, "Filtro de la entrada ADC (GP28)", *CAMPOS_R)
    e.a_red("R4", 1, "VBAT", largo=2.54)
    (r4b, _), (r5a, _), (c3a, _) = e.pin("R4", 2), e.pin("R5", 1), e.pin("C3", 1)
    nodo = (r4b[0], 73.66)
    e.wire(r4b, nodo)
    e.wire(nodo, r5a)
    e.wire(nodo, (c3a[0], nodo[1]))
    e.wire((c3a[0], nodo[1]), c3a)
    e.wire((c3a[0], nodo[1]), (c3a[0] + 7.62, nodo[1]))
    e.junction(*nodo)
    e.junction(c3a[0], nodo[1])
    e.label("VBAT_ADC", c3a[0] + 7.62, nodo[1])
    e.a_red("R5", 2, "GND", largo=2.54)
    e.a_red("C3", 2, "GND", largo=2.54)
    e.texto("GP28 lee VBAT/2 (4,2 V -> 2,1 V)", 86.36, 99.06)

    # 2. Raspberry Pi Pico -------------------------------------------------------------------------------------
    e.marco("2. Raspberry Pi Pico (en 2 sockets 1x20)", 147.32, 25.4, 271.78, 152.4)
    e.simbolo("MCU_Module:RaspberryPi_Pico", "U1", "RaspberryPi_Pico", H_PICO, 209.55, 97.79,
              "Raspberry Pi Pico o Pico W con pines, enchufada en 2 sockets hembra 1x20",
              (-19.05, -35.56, "left"), (7.62, -35.56, "left"),
              datasheet="https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf")
    for num in range(1, 41):
        if num in PICO:
            e.a_red("U1", num, PICO[num])
        elif num in PICO_GND:
            e.a_red("U1", num, "GND", largo=2.54)
        elif num not in (8, 13, 18, 23, 28, 38):  # GND ocultos, apilados con el pin 3
            e.nc("U1", num)
    e.texto("VBUS sin conectar: el USB es solo para programar", 186.69, 146.05)
    e.texto("AGND (pin 33) va a GND: aviso de ERC excluido a propósito", 186.69, 149.86)
    (gx, gy), _ = e.pin("U1", 3)
    EXCLUSIONES_ERC.append([f"pin_to_pin|{round(gx * 10000)}|{round(gy * 10000)}|{uid('pin/U1/3')}|"
                            f"{uid('pin/U1/33')}|/{ROOT}|/{ROOT}|/{ROOT}",
                            "AGND (pin 33) unido a GND a propósito: la hoja de datos de la Pico lo permite. "
                            "En el símbolo de KiCad ambos pines son 'power output', por eso el ERC avisa."])

    # 3. Sensor de inclinacion --------------------------------------------------------------------------------
    e.marco("3. Sensor de inclinación (módulo GY-521, MPU6050)", 279.4, 25.4, 406.4, 78.74)
    e.simbolo("Connector_Generic:Conn_01x08", "J3", "IMU_GY-521", H_SOCKET8, 340.36, 50.8,
              "Socket del módulo GY-521: " + ", ".join(f"{i + 1}={n}" for i, n in enumerate(NOMBRES_IMU)),
              *campos_conector(8))
    for num in range(1, 9):
        if num in IMU:
            e.a_red("J3", num, IMU[num], rotar_gnd=True)
        else:
            e.nc("J3", num)
    for i, n in enumerate(NOMBRES_IMU):
        e.texto(f"{i + 1} {n}", 345.44, 43.18 + i * 2.54 + 0.635)
    e.texto("El GY-521 trae regulador de 3,3 V y pull-ups de 4,7k.", 284.48, 71.12)
    e.texto("AD0 queda a GND en el módulo (dirección 0x68).", 284.48, 74.93)

    # 4. Matriz -------------------------------------------------------------------------------------------------
    e.marco("4. Matriz 8x8 WS2812B (por cable)", 279.4, 88.9, 406.4, 127.0)
    e.simbolo("Device:R", "R3", "330", H_R, 299.72, 110.49, "Resistencia serie de la línea DIN", *CAMPOS_R)
    e.a_red("R3", 1, "LED_DIN_PICO", largo=2.54)
    e.a_red("R3", 2, "LED_DIN", largo=2.54)
    e.simbolo("Connector_Generic:Conn_01x03", "J4", "MATRIZ", H_XH3, 350.52, 110.49,
              "Cable a la matriz: 1 VBAT, 2 DIN, 3 GND", *campos_conector(3))
    e.a_red("J4", 1, "VBAT")
    e.a_red("J4", 2, "LED_DIN")
    e.a_red("J4", 3, "GND")
    e.texto("J4: 1 VBAT, 2 DIN, 3 GND", 355.6, 110.49)
    e.texto("La matriz va a VBAT: con 4,2 V acepta 3,3 V como nivel alto.", 284.48, 123.19)

    # 5. Sonido ------------------------------------------------------------------------------------------------
    e.marco("5. Sonido (buzzer pasivo)", 12.7, 134.62, 139.7, 198.12)
    e.simbolo("Device:R", "R1", "1k", H_R, 33.02, 157.48, "Resistencia de base de Q1", *CAMPOS_R)
    e.a_red("R1", 1, "BUZZ_PWM", largo=2.54)
    e.simbolo("Transistor_BJT:Q_NPN_EBC", "Q1", "2N2222A", H_TO92, 55.88, 165.1,
              "NPN que maneja el buzzer (pinout E-B-C)", *CAMPOS_Q)
    (r1b, _), (q1b, _), (q1c, _) = e.pin("R1", 2), e.pin("Q1", 2), e.pin("Q1", 3)
    e.wire(r1b, (r1b[0], q1b[1]), (40.64, q1b[1]))
    e.wire((40.64, q1b[1]), q1b)
    e.label("BUZZ_B", 40.64, q1b[1])
    e.a_red("Q1", 1, "GND", largo=2.54)
    e.simbolo("Device:Buzzer", "BZ1", "Buzzer pasivo", H_BZ, 83.82, 152.4,
              "Buzzer pasivo 12 mm (patas a 7,6 mm)", (5.08, -1.27, "left"), (5.08, 1.27, "left"))
    (bzp, _), (bzn, _) = e.pin("BZ1", 1), e.pin("BZ1", 2)
    e.wire(q1c, (q1c[0], bzn[1]), (68.58, bzn[1]))
    e.wire((68.58, bzn[1]), bzn)
    e.label("BUZZ_C", 68.58, bzn[1])
    e.simbolo("Device:R", "R6", "33", H_R, 104.14, 143.51, "Limita la corriente del buzzer", *CAMPOS_R)
    e.a_red("R6", 1, "VBAT", largo=2.54)
    (r6b, _) = e.pin("R6", 2)[0], None
    e.wire(r6b, (r6b[0], bzp[1]), (93.98, bzp[1]))
    e.wire((93.98, bzp[1]), bzp)
    e.label("BUZZ_V", 93.98, bzp[1])
    e.simbolo("Device:D", "D2", "1N4148", H_DO35, 68.58, 182.88, "Rueda libre del buzzer", *CAMPOS_D)
    e.a_red("D2", 1, "BUZZ_V")
    e.a_red("D2", 2, "BUZZ_C")
    e.texto("GP22 manda un PWM con la nota. D2 protege a Q1.", 17.78, 194.31)

    # 6. Vibracion ---------------------------------------------------------------------------------------------
    e.marco("6. Vibración (motor tipo moneda)", 279.4, 134.62, 406.4, 198.12)
    e.simbolo("Device:R", "R2", "1k", H_R, 299.72, 157.48, "Resistencia de base de Q2", *CAMPOS_R)
    e.a_red("R2", 1, "VIB_PWM", largo=2.54)
    e.simbolo("Transistor_BJT:Q_NPN_EBC", "Q2", "2N2222A", H_TO92, 322.58, 165.1,
              "NPN que maneja el motor vibrador (pinout E-B-C)", *CAMPOS_Q)
    (r2b, _), (q2b, _), (q2c, _) = e.pin("R2", 2), e.pin("Q2", 2), e.pin("Q2", 3)
    e.wire(r2b, (r2b[0], q2b[1]), (307.34, q2b[1]))
    e.wire((307.34, q2b[1]), q2b)
    e.label("VIB_B", 307.34, q2b[1])
    e.a_red("Q2", 1, "GND", largo=2.54)
    e.simbolo("Connector_Generic:Conn_01x02", "J5", "MOTOR", H_XH2, 360.68, 152.4,
              "Motor vibrador 1027 de 3 V: 1 VBAT (+), 2 colector de Q2 (-)", *campos_conector(2))
    (j5b, _) = e.pin("J5", 2)[0], None
    e.wire(q2c, (q2c[0], j5b[1]), (340.36, j5b[1]))
    e.wire((340.36, j5b[1]), j5b)
    e.label("VIB_C", 340.36, j5b[1])
    e.a_red("J5", 1, "VBAT")
    e.simbolo("Device:D", "D3", "1N4148", H_DO35, 340.36, 182.88, "Rueda libre del motor", *CAMPOS_D)
    e.a_red("D3", 1, "VBAT")
    e.a_red("D3", 2, "VIB_C")
    e.texto("Motor de 3 V: PWM máximo 70 % porque VBAT llega a 4,2 V.", 284.48, 194.31)

    # 7. Botones -----------------------------------------------------------------------------------------------
    e.marco("7. Botones", 12.7, 208.28, 271.78, 248.92)
    for ref, nombre, x, red in (("SW1", "MENÚ", 45.72, "BTN_MENU"), ("SW2", "REINICIO", 106.68, "BTN_REINICIO")):
        e.simbolo("Switch:SW_Push", ref, nombre, H_SW, x, 228.6,
                  f"Pulsador táctil 12x12 mm: {nombre}. Pads 1-1 señal, pads 2-2 GND", *CAMPOS_SW)
        e.a_red(ref, 1, red)
        e.a_red(ref, 2, "GND")
    e.simbolo("Connector_Generic:Conn_01x03", "J6", "BOTONES", H_XH3, 177.8, 228.6,
              "Plan B: pulsadores de panel en paralelo a SW1 y SW2", *campos_conector(3))
    e.a_red("J6", 1, "BTN_MENU")
    e.a_red("J6", 2, "BTN_REINICIO")
    e.a_red("J6", 3, "GND")
    e.texto("Botones a GND con INPUT_PULLUP (pulsado = LOW).", 17.78, 243.84)
    e.texto("J6: plan B con pulsadores de panel.", 185.42, 236.22)

    # 8. Agujeros ----------------------------------------------------------------------------------------------
    e.marco("8. Agujeros de montaje M3", 279.4, 208.28, 406.4, 248.92)
    for i in range(4):
        ref = f"H{i + 1}"
        e.simbolo("Mechanical:MountingHole", ref, "M3", H_HOLE, 297.18 + i * 22.86, 228.6,
                  "Agujero M3 sin cobre (NPTH 3,2 mm)", (0, -3.81, None), (0, 3.81, None), in_bom=False)

    libs = [simbolo_oficial(k) for k in sorted(_CACHE)]
    return ["kicad_sch", ["version", 20250114], ["generator", Str("eeschema")], ["generator_version", Str("9.0")],
            ["uuid", ROOT], ["paper", Str("A3")],
            ["title_block", ["title", Str("INCLINA - placa base (Raspberry Pi Pico)")], ["date", Str("2026-10-14")],
             ["rev", Str("1.0")], ["company", Str("IND474 UAI - Grupo INCLINA")],
             ["comment", 1, Str("Nahiry Alfaro, Miguel Zelaya, Belén Hurtado, José Tomás Villavicencio")]],
            ["lib_symbols", *libs], *e.items,
            ["sheet_instances", ["path", Str("/"), ["page", Str("1")]]],
            ["embedded_fonts", "no"]]


# ---- PCB con solo el contorno (gen_pcb.py lo carga y le agrega todo lo demas) ----------------------------------
CAPAS = [(0, "F.Cu", "signal"), (2, "B.Cu", "signal"), (9, "F.Adhes", "user", "F.Adhesive"),
         (11, "B.Adhes", "user", "B.Adhesive"), (13, "F.Paste", "user"), (15, "B.Paste", "user"),
         (5, "F.SilkS", "user", "F.Silkscreen"), (7, "B.SilkS", "user", "B.Silkscreen"), (1, "F.Mask", "user"),
         (3, "B.Mask", "user"), (17, "Dwgs.User", "user", "User.Drawings"), (19, "Cmts.User", "user", "User.Comments"),
         (21, "Eco1.User", "user", "User.Eco1"), (23, "Eco2.User", "user", "User.Eco2"), (25, "Edge.Cuts", "user"),
         (27, "Margin", "user"), (31, "F.CrtYd", "user", "F.Courtyard"), (29, "B.CrtYd", "user", "B.Courtyard"),
         (35, "F.Fab", "user"), (33, "B.Fab", "user")]


def contorno():
    """Cuadrado ANCHO x ALTO con esquinas de radio RADIO: 4 lineas + 4 arcos (start, mid, end)."""
    w, h, rr, c = ANCHO, ALTO, RADIO, RADIO * (1 - 0.5 ** 0.5)
    tramos = [
        ("gr_line", (rr, 0), None, (w - rr, 0)), ("gr_arc", (w - rr, 0), (w - c, c), (w, rr)),
        ("gr_line", (w, rr), None, (w, h - rr)), ("gr_arc", (w, h - rr), (w - c, h - c), (w - rr, h)),
        ("gr_line", (w - rr, h), None, (rr, h)), ("gr_arc", (rr, h), (c, h - c), (0, h - rr)),
        ("gr_line", (0, h - rr), None, (0, rr)), ("gr_arc", (0, rr), (c, c), (rr, 0)),
    ]
    out = []
    for i, (tipo, a, m, b) in enumerate(tramos):
        g = [tipo, ["start", round(a[0], 6), round(a[1], 6)]]
        if m:
            g.append(["mid", round(m[0], 6), round(m[1], 6)])
        g += [["end", round(b[0], 6), round(b[1], 6)], ["stroke", ["width", 0.05], ["type", "default"]],
              ["layer", Str("Edge.Cuts")], ["uuid", uid(f"edge/{i}")]]
        out.append(g)
    return out


def pcb_vacio():
    capas = ["layers"] + [[n, Str(nom), tipo] + ([Str(alias[0])] if alias else []) for n, nom, tipo, *alias in CAPAS]
    return ["kicad_pcb", ["version", 20241229], ["generator", Str("pcbnew")], ["generator_version", Str("9.0")],
            ["general", ["thickness", 1.6], ["legacy_teardrops", "no"]], ["paper", Str("A4")], capas,
            ["setup", ["pad_to_mask_clearance", 0]], ["net", 0, Str("")], *contorno()]


def proyecto():
    return {
        "board": {"design_settings": {"rules": REGLAS_DFM,
                                      "defaults": {"silk_text_size_h": 1.0, "silk_text_size_v": 1.0,
                                                   "silk_text_thickness": 0.15}}},
        "meta": {"filename": f"{PROYECTO}.kicad_pro", "version": 3},
        "net_settings": {"classes": NET_CLASSES, "meta": {"version": 4},
                         "netclass_patterns": [{"netclass": "Potencia", "pattern": p} for p in REDES_POTENCIA]},
        "erc": {"erc_exclusions": EXCLUSIONES_ERC},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[str(ROOT), "Root"]],
        "text_variables": {},
    }


if __name__ == "__main__":
    carpeta = os.path.join(os.getcwd(), PROYECTO)
    os.makedirs(carpeta, exist_ok=True)
    base = os.path.join(carpeta, PROYECTO)
    with open(base + ".kicad_sch", "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(esquematico()) + "\n")
    with open(base + ".kicad_pro", "w", encoding="utf-8", newline="\n") as f:
        json.dump(proyecto(), f, indent=2)
    nuevo_pcb = not os.path.exists(base + ".kicad_pcb")
    if nuevo_pcb:  # no pisar un PCB ya ruteado
        with open(base + ".kicad_pcb", "w", encoding="utf-8", newline="\n") as f:
            f.write(dumps(pcb_vacio()) + "\n")
    print(f"Generado {base}.kicad_sch / .kicad_pro" + (" / .kicad_pcb" if nuevo_pcb else ""))
