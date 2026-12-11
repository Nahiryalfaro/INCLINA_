#!/usr/bin/env python3
"""Construye INCLINA/INCLINA.kicad_pcb completo con el API pcbnew, a partir del esquematico (fuente de verdad) y de
las posiciones de ESPECIFICACION.md seccion 6.

Ejecutar con el Python de KiCad, desde la raiz del proyecto (donde esta ESPECIFICACION.md):
    & "C:\\Program Files\\KiCad\\9.0\\bin\\python.exe" scripts/gen_pcb.py            (Windows)
    python3 scripts/gen_pcb.py                                                      (Linux con KiCad instalado)
Opcion:  --sin-ruteo   solo coloca las huellas (para revisar la colocacion)

Pasos: netlist del esquematico (kicad-cli) -> PCB vacio con contorno -> huellas oficiales en sus posiciones (pads
ampliados para soldar a mano, ver DECISIONES.md) -> redes -> ruteo A* (rutear.py): primero potencia, despues
senales, F.Cu primero y B.Cu solo si hace falta -> zona GND en B.Cu -> serigrafia -> guardar.
Re-ejecutable: regenera el PCB desde cero y da el mismo resultado (ruteo determinista).
Las reglas DFM viven en el .kicad_pro, que escribe gen_esquematico.py.
"""
import math
import os
import random
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402

import sexp  # noqa: E402
from gen_esquematico import ALTO, ANCHO, PROYECTO, RADIO, pcb_vacio  # noqa: E402
import rutear  # noqa: E402
from rutear import MIXTO, Router, largo  # noqa: E402

CANDIDATOS_CLI = [os.environ.get("KICAD_CLI"), r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe",
                  r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe", shutil.which("kicad-cli")]
KICAD_CLI = next((c for c in CANDIDATOS_CLI if c and os.path.exists(c)), None)
CANDIDATOS_HUELLAS = [os.environ.get("KICAD9_FOOTPRINT_DIR"), r"C:\Program Files\KiCad\9.0\share\kicad\footprints",
                      r"C:\Program Files\KiCad\10.0\share\kicad\footprints", "/usr/share/kicad/footprints"]
HUELLAS = next((c for c in CANDIDATOS_HUELLAS if c and os.path.isdir(c)), None)

# Seccion 6 y colocacion del agente (DECISIONES.md). Para cada referencia: (rotacion en grados, x, y del PAD 1).
# Para los agujeros: el centro. Los pulsadores, la Pico y los agujeros son fijos (seccion 6) y van bloqueados.
COLOCACION = {
    "U1": (0, 13.11, 2.87),            # Pico: filas en x = 13.11 y 30.89, USB hacia y = 0
    "SW1": (0, 23.75, 77.5),           # MENU, centro (30, 80)
    "SW2": (0, 53.75, 77.5),           # REINICIO, centro (60, 80)
    "H1": (0, 4.5, 4.5), "H2": (0, 85.5, 4.5), "H3": (0, 4.5, 85.5), "H4": (0, 85.5, 85.5),
    # alimentacion y medicion de bateria, a la derecha de la fila derecha de la Pico
    "D1": (0, 35.5, 5.41),             # K junto a VSYS (pin 39)
    "R4": (180, 45.66, 11.0),          # pad 1 = VBAT a la derecha
    "C3": (0, 35.5, 14.55),
    "R5": (0, 35.5, 18.11),            # pad 1 = VBAT_ADC frente a GP28 (pin 34)
    # matriz
    "R3": (0, 35.5, 25.73),            # frente a GP26 (pin 31)
    "J4": (270, 83.0, 18.0),           # 1 VBAT, 2 DIN, 3 GND hacia abajo
    "C1": (270, 73.5, 17.0),
    "C2": (90, 78.0, 32.5),
    # sonido
    "R1": (0, 35.5, 30.81),            # frente a GP22 (pin 29)
    "Q1": (90, 49.5, 33.35),           # E abajo, B al medio, C arriba
    "BZ1": (180, 62.6, 28.27),         # + a la derecha
    "D2": (180, 62.62, 36.5),          # K a la derecha (BUZZ_V)
    "R6": (90, 67.5, 38.43),           # pad 1 = VBAT abajo, pad 2 = BUZZ_V arriba
    # sensor de inclinacion
    "J3": (0, 40.0, 43.51),            # socket del GY-521, el modulo queda hacia la derecha
    # vibracion
    "R2": (0, 34.0, 66.5),
    "Q2": (90, 48.0, 69.04),
    "D3": (180, 75.62, 59.5),
    "J5": (270, 83.0, 61.5),
    # bateria e interruptor
    "J1": (90, 83.0, 46.5),            # pad 1 = VBAT_IN abajo, pad 2 = GND arriba
    "J2": (270, 83.0, 52.5),           # pad 1 = VBAT_IN arriba, pad 2 = VBAT abajo
    # botones externos (plan B)
    "J6": (0, 41.5, 82.0),
}
FIJAS = {"U1", "SW1", "SW2", "H1", "H2", "H3", "H4"}

# Pads ampliados para soldar a mano (anillo >= 0.40 mm). Nombre de huella -> (ancho, alto) del pad en mm
PADS_AMPLIADOS = {
    "RaspberryPi_Pico_Common_THT": (1.8, 1.8),
    "SW_PUSH-12mm": (3.2, 2.2),
    "PinSocket_1x08_P2.54mm_Vertical": (1.9, 1.9),
    "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical": (1.9, 2.0),
    "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical": (1.9, 1.95),
    "TO-92_Inline_Wide": (1.7, 1.7),
}

ANCHOS = {"/VBAT": 0.8, "/VBAT_IN": 0.8, "/VSYS": 0.6}   # el resto 0.3 mm
ANCHO_SENAL = 0.3
REDES_POTENCIA = ["/VSYS", "/VBAT_IN", "/VBAT"]
ORIGEN = {"/VBAT": ("J2", "2"), "/VBAT_IN": ("J1", "1"), "/VSYS": ("D1", "1")}  # pad por el que parte cada red
RADIO_TORNILLO = 3.5        # mm sin pistas alrededor de cada agujero M3 (cabeza del tornillo)
# Tronco de VBAT: desde J2.2 por el borde derecho hasta arriba y luego hacia D1/R4. El resto de los pads de VBAT se
# cuelga de este tronco. Asi VBAT no hace de "muralla" entre las senales y los conectores de la derecha.
GUIAS = {"/VBAT": [(87.0, 55.0), (87.0, 9.6), (50.0, 9.6)]}
INTENTOS = 60
SOLUCIONES_A_COMPARAR = 12

mm = pcbnew.FromMM
V = pcbnew.VECTOR2I_MM


def pad_num(fp, numero):
    return [p for p in fp.Pads() if p.GetNumber() == numero]


def leer_netlist(base, carpeta):
    netfile = os.path.join(carpeta, "verificacion", "netlist.net")
    subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", netfile,
                    base + ".kicad_sch"], check=True, capture_output=True)
    with open(netfile, encoding="utf-8") as f:
        net = sexp.loads(f.read())
    componentes = []
    for c in sexp.find_all(sexp.find(net, "components"), "comp"):
        lib, nombre = sexp.find(c, "footprint")[1].split(":")
        ts = sexp.find(c, "tstamps")[1]
        props = {sexp.find(p, "name")[1]: sexp.find(p, "value")[1] for p in sexp.find_all(c, "property")
                 if sexp.find(p, "name") and sexp.find(p, "value")}
        desc = props.get("Description") or (sexp.find(c, "description") or ["", ""])[1]
        componentes.append((sexp.find(c, "ref")[1], sexp.find(c, "value")[1], lib, nombre,
                            ts if ts.startswith("/") else "/" + ts, desc))
    redes = {}
    for n in sexp.find_all(sexp.find(net, "nets"), "net"):
        redes[sexp.find(n, "name")[1]] = [(sexp.find(x, "ref")[1], sexp.find(x, "pin")[1])
                                          for x in sexp.find_all(n, "node")]
    return componentes, redes


def colocar(board, componentes):
    fps = {}
    for ref, val, lib, nombre, path, desc in componentes:
        fp = pcbnew.FootprintLoad(os.path.join(HUELLAS, lib + ".pretty"), nombre)
        if fp is None:
            sys.exit(f"No existe la huella {lib}:{nombre} en la libreria oficial")
        fp.SetFPIDAsString(f"{lib}:{nombre}")
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetField("Description", desc)
        fp.SetPath(pcbnew.KIID_PATH(path))
        if nombre in PADS_AMPLIADOS:
            w, h = PADS_AMPLIADOS[nombre]
            for p in fp.Pads():
                p.SetSize(pcbnew.VECTOR2I(mm(w), mm(h)))
        if nombre == "SW_PUSH-12mm":  # la libreria 3D de KiCad 9 no trae SW_PUSH-12mm.step: se usa el 12x12 de Wurth
            for k in range(len(fp.Models())):  # por indice: iterar el vector entrega copias
                fp.Models()[k].m_Filename = fp.Models()[k].m_Filename.replace(
                    "SW_PUSH-12mm.step", "SW_PUSH-12mm_Wuerth-430476085716.step")
        board.Add(fp)
        rot, x, y = COLOCACION[ref]
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(0, 0))
        p1 = pad_num(fp, "1")[0].GetPosition() if pad_num(fp, "1") else fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(mm(x) - p1.x, mm(y) - p1.y))
        fp.SetLocked(ref in FIJAS)
        fps[ref] = fp
    return fps


def pos(fp, numero, i=0):
    p = pad_num(fp, numero)[i].GetPosition()
    return round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3)


def comprobar_colocacion(fps):
    """Verifica las posiciones fijas y el sentido de los pines de las piezas giradas."""
    esperado = {("U1", "1"): (13.11, 2.87), ("U1", "20"): (13.11, 51.13), ("U1", "21"): (30.89, 51.13),
                ("U1", "40"): (30.89, 2.87), ("SW1", "2"): (23.75, 82.5), ("SW2", "1"): (53.75, 77.5),
                ("Q1", "3"): (49.5, 28.27), ("BZ1", "2"): (55.0, 28.27), ("R6", "2"): (67.5, 28.27),
                ("J4", "3"): (83.0, 23.0), ("J1", "2"): (83.0, 44.0), ("J2", "2"): (83.0, 55.0),
                ("R4", "2"): (35.5, 11.0), ("D2", "2"): (55.0, 36.5), ("J5", "2"): (83.0, 64.0),
                ("Q2", "3"): (48.0, 63.96), ("D3", "2"): (68.0, 59.5), ("J3", "8"): (40.0, 61.29)}
    malos = [(k, pos(fps[k[0]], k[1]), v) for k, v in esperado.items()
             if any(abs(a - b) > 0.02 for a, b in zip(pos(fps[k[0]], k[1]), v))]
    if malos:
        sys.exit("Colocacion inesperada: " + "; ".join(f"{k[0]}.{k[1]} en {g}, esperaba {v}" for k, g, v in malos))
    print("Colocacion OK: posiciones fijas y sentido de pines verificados")


def forma_pad(p):
    """(x, y, medio ancho, medio alto, radio de esquina) del pad en coordenadas de la placa."""
    x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
    w, h = pcbnew.ToMM(p.GetSize().x) / 2, pcbnew.ToMM(p.GetSize().y) / 2
    if round(p.GetOrientationDegrees()) % 180 == 90:
        w, h = h, w
    forma = p.GetShape()
    if forma == pcbnew.PAD_SHAPE_CUSTOM:  # pads de GND de la Pico: circulo + medio cuadrado
        bb = p.GetBoundingBox()
        r = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2 + 0.15  # cubre las esquinas
        return x, y, r, r, r
    if forma in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL):
        return x, y, w, h, min(w, h)
    if forma == pcbnew.PAD_SHAPE_ROUNDRECT:
        return x, y, w, h, pcbnew.ToMM(p.GetRoundRectCornerRadius(pcbnew.F_Cu))
    return x, y, w, h, 0.0


def preparar_router(fps, redes):
    red_id = {n: i for i, n in enumerate(redes)}
    router = Router(ANCHO, ALTO, RADIO)
    pads_por_red = {}
    for ref, fp in sorted(fps.items()):
        for p in fp.Pads():
            x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                router.agujero(x, y, pcbnew.ToMM(p.GetDrillSize().x) / 2)
                router.prohibida(x, y, RADIO_TORNILLO)
                continue
            nombre = p.GetNetname()
            ruteable = nombre in red_id and not nombre.startswith("unconnected") and nombre != "GND"
            pads_por_red.setdefault(nombre, []).append((ref, p.GetNumber()))
            router.pad(*forma_pad(p), red_id[nombre] if ruteable or nombre == "GND" else MIXTO)
    # cada red parte de su pad "origen" (la fuente): se reordena la lista de pads del router
    for nombre, (ref, num) in ORIGEN.items():
        x, y = pos(fps[ref], num)
        rid = red_id[nombre]
        router.pads.sort(key=lambda q: 0 if q[5] == rid and abs(q[0] - x) < 1e-3 and abs(q[1] - y) < 1e-3 else 1)
    for p in fps["U1"].Pads():  # las senales parten de la Pico
        nombre = p.GetNetname()
        if nombre in red_id and nombre not in ORIGEN and nombre != "GND" and not nombre.startswith("unconn"):
            x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
            rid = red_id[nombre]
            router.pads.sort(key=lambda q: 0 if q[5] == rid and abs(q[0] - x) < 1e-3 and abs(q[1] - y) < 1e-3
                             else 1)
    return router, red_id


def cota_inferior(router, rid):
    """Arbol de expansion minimo (Prim) de los pads de la red: cota inferior euclidea de su ruteo."""
    pts = [(p[0], p[1]) for p in router.pads if p[5] == rid]
    if len(pts) < 2:
        return 0.0
    dentro, total = [pts.pop(0)], 0.0
    while pts:
        p = min(pts, key=lambda q: min(math.hypot(q[0] - d[0], q[1] - d[1]) for d in dentro))
        total += min(math.hypot(p[0] - d[0], p[1] - d[1]) for d in dentro)
        dentro.append(p)
        pts.remove(p)
    return total


def puntaje(rutas):
    """Largo total + 6 mm por via + 3 veces el largo en B.Cu (cortar el plano de GND se castiga)."""
    total = 0.0
    for r in rutas.values():
        total += largo(r) + 6.0 * len(r["vias"])
        total += 3.0 * sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b, capa, _ in r["segs"] if capa == 1)
    return total


def rutear_todo(router, red_id, redes):
    # 1. Potencia (pistas anchas), en orden fijo
    router.preparar(max(ANCHOS.values()))
    for red in REDES_POTENCIA:
        ruta = router.rutear(red_id[red], ANCHOS[red], capas=(0,), guia=GUIAS.get(red)) or \
            router.rutear(red_id[red], ANCHOS[red], capas=(0, 1), guia=GUIAS.get(red))
        if ruta is None:
            sys.exit(f"No se pudo rutear la red de potencia {red}")
        print(f"  {red}: {largo(ruta):.0f} mm, {len(ruta['vias'])} vias")
    router.fijar()

    # 2. Senales: rejilla para 0.3 mm; rip-up por orden (la red que falla o se desvia mas va primero)
    router.preparar(ANCHO_SENAL)
    router.congelar()
    senales = [n for n in redes if n not in REDES_POTENCIA and n != "GND" and not n.startswith("unconnected")
               and len(redes[n]) > 1]
    nombre_de = {v: k for k, v in red_id.items()}
    cota = {n: cota_inferior(router, red_id[n]) for n in senales}
    azar = random.Random(1)  # semilla fija: resultado reproducible
    mejor, mejor_pts = None, None
    for capas in ((0,), (0, 1)):
        orden, vistos, completas = sorted(senales, key=cota.get), set(), 0
        for intento in range(INTENTOS):
            vistos.add(tuple(orden))
            router.reiniciar()
            fallo = None
            for red in orden:
                if router.rutear(red_id[red], ANCHO_SENAL, capas=capas) is None:
                    fallo = red
                    break
            if fallo:
                orden.remove(fallo)
                orden.insert(0, fallo)
                if tuple(orden) in vistos:
                    azar.shuffle(orden)
                continue
            completas += 1
            rutas = {nombre_de[k]: v for k, v in router.rutas.items()}
            pts = puntaje(rutas)
            exceso = {n: largo(rutas[n]) - cota[n] for n in senales}
            peor = max(exceso, key=exceso.get)
            print(f"  solucion {completas} (capas {capas}, intento {intento + 1}): puntaje {pts:.0f}; "
                  f"peor red {peor} +{exceso[peor]:.0f} mm")
            if mejor is None or pts < mejor_pts:
                mejor, mejor_pts = dict(router.rutas), pts
            if completas >= SOLUCIONES_A_COMPARAR or exceso[peor] < 2.0:
                break
            orden.remove(peor)
            orden.insert(0, peor)
            if tuple(orden) in vistos:
                azar.shuffle(orden)
        if mejor:
            break
    if not mejor:
        sys.exit("No se pudo rutear. Opciones: mover componentes no fijos o reasignar pines (seccion 8).")
    return {nombre_de[k]: v for k, v in mejor.items()}


def main():
    sys.stdout.reconfigure(line_buffering=True)
    if not KICAD_CLI or not HUELLAS:
        sys.exit("No encuentro kicad-cli o las huellas de KiCad (define KICAD_CLI y KICAD9_FOOTPRINT_DIR).")
    sin_ruteo = "--sin-ruteo" in sys.argv
    carpeta = os.path.join(os.getcwd(), PROYECTO)
    base = os.path.join(carpeta, PROYECTO)
    os.makedirs(os.path.join(carpeta, "verificacion"), exist_ok=True)

    componentes, redes = leer_netlist(base, carpeta)
    print(f"Netlist: {len(componentes)} componentes, {len(redes)} redes")
    with open(base + ".kicad_pcb", "w", encoding="utf-8", newline="\n") as f:
        f.write(sexp.dumps(pcb_vacio()) + "\n")
    board = pcbnew.LoadBoard(base + ".kicad_pcb")

    fps = colocar(board, componentes)
    comprobar_colocacion(fps)

    netinfo = {}
    for nombre, nodos in redes.items():
        ni = pcbnew.NETINFO_ITEM(board, nombre)
        board.Add(ni)
        netinfo[nombre] = ni
        for ref, pin in nodos:
            for p in pad_num(fps[ref], pin):
                p.SetNet(ni)

    if not sin_ruteo:
        router, red_id = preparar_router(fps, redes)
        rutas = rutear_todo(router, red_id, redes)
        n_seg = n_via = 0
        total = total_b = 0.0
        for red, ruta in rutas.items():
            for a, b, capa, ancho in ruta["segs"]:
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(V(*a))
                t.SetEnd(V(*b))
                t.SetWidth(mm(ancho))
                t.SetLayer(pcbnew.F_Cu if capa == 0 else pcbnew.B_Cu)
                t.SetNet(netinfo[red])
                board.Add(t)
                n_seg += 1
                d = math.hypot(b[0] - a[0], b[1] - a[1])
                total += d
                total_b += d if capa == 1 else 0.0
            for x, y in ruta["vias"]:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(V(x, y))
                v.SetWidth(mm(rutear.VIA_DIAM))
                v.SetDrill(mm(rutear.VIA_TALADRO))
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetNet(netinfo[red])
                board.Add(v)
                n_via += 1
        print(f"Pistas: {n_seg} tramos, {total:.0f} mm (en B.Cu: {total_b:.1f} mm), {n_via} vias")

        # Zona GND en B.Cu
        z = pcbnew.ZONE(board)
        z.SetLayer(pcbnew.B_Cu)
        z.SetNet(netinfo["GND"])
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.5))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetZoneName("GND_B")
        poly = z.Outline()
        poly.NewOutline()
        for x, y in ((0.3, 0.3), (ANCHO - 0.3, 0.3), (ANCHO - 0.3, ALTO - 0.3), (0.3, ALTO - 0.3)):
            poly.Append(mm(x), mm(y))
        board.Add(z)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    serigrafia(board, fps)
    pcbnew.SaveBoard(base + ".kicad_pcb", board)
    print(f"Guardado {base}.kicad_pcb")


def caja_mm(bb, margen=0.0):
    return (pcbnew.ToMM(bb.GetLeft()) - margen, pcbnew.ToMM(bb.GetTop()) - margen,
            pcbnew.ToMM(bb.GetRight()) + margen, pcbnew.ToMM(bb.GetBottom()) + margen)


def se_tocan(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def serigrafia(board, fps):
    """Serigrafia sin choques: recorta la serigrafia de las huellas que toca los pads ampliados, escribe los textos
    fijos y busca para cada referencia y cada nombre de conector una posicion libre (arriba, abajo, izquierda,
    derecha) que no pise pads, otras lineas de serigrafia ni el borde."""
    def texto(s, x, y, capa=pcbnew.F_SilkS, alto=1.0, grosor=0.15, angulo=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(V(x, y))
        t.SetLayer(capa)
        t.SetTextSize(pcbnew.VECTOR2I(mm(alto), mm(alto)))
        t.SetTextThickness(mm(grosor))
        if angulo:
            t.SetTextAngleDegrees(angulo)
        board.Add(t)
        return t

    def rect(x1, y1, x2, y2, capa=pcbnew.F_SilkS, ancho=0.15):
        r = pcbnew.PCB_SHAPE(board)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(V(x1, y1))
        r.SetEnd(V(x2, y2))
        r.SetLayer(capa)
        r.SetWidth(mm(ancho))
        board.Add(r)

    # 1. Serigrafia de las huellas que quedo encima de los pads ampliados: se borra ese tramo
    borrados = []
    for ref, fp in sorted(fps.items()):
        if fp.GetFPID().GetLibItemName().wx_str() not in PADS_AMPLIADOS:
            continue  # la serigrafia oficial ya respeta los pads originales
        # (las formas se piden cada vez: el SHAPE que devuelve pcbnew no sobrevive si se guarda en una lista)
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE" and \
                    any(p.GetEffectiveShape(pcbnew.F_Cu).Collide(g.GetEffectiveShape(), mm(0.05)) for p in fp.Pads()):
                fp.Remove(g)
                borrados.append(ref)
    print(f"Serigrafia: {len(borrados)} trazos de las huellas borrados porque tocaban pads ampliados "
          f"({', '.join(sorted(set(borrados)))})")

    # 2. Textos y dibujos fijos
    for x, y, s, alto, grosor, ang in SILK_FIJA:
        texto(s, x, y, alto=alto, grosor=grosor, angulo=ang)
    rect(*CONTORNO_GY521)
    texto("IMU GY-521", (CONTORNO_GY521[0] + CONTORNO_GY521[2]) / 2, (CONTORNO_GY521[1] + CONTORNO_GY521[3]) / 2,
          angulo=90)
    rect(12.5, 3.0, 77.5, 68.0, pcbnew.Dwgs_User, 0.1)     # zona de la matriz (no se fabrica)
    texto("Zona de la matriz 65 x 65 mm (altura max. 15 mm)", 45.0, 2.0, pcbnew.Dwgs_User)

    # 3. Obstaculos para los textos que se acomodan solos (formas reales, no cajas)
    obst = []   # (objeto de pcbnew, separacion en mm); la forma se pide al momento de comparar
    for fp in fps.values():
        for p in fp.Pads():
            obst.append((p, 0.3))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE":
                obst.append((g, 0.2))
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            obst.append((d, 0.2))

    def forma(o):
        return o.GetEffectiveShape(pcbnew.F_Cu) if o.GetClass() == "PAD" else o.GetEffectiveShape()
    for ref in ("H1", "H2", "H3", "H4"):
        fps[ref].Reference().SetVisible(False)   # los agujeros no necesitan nombre

    def libre(t):
        caja = caja_mm(t.GetBoundingBox())
        if not (caja[0] > 0.8 and caja[1] > 0.8 and caja[2] < ANCHO - 0.8 and caja[3] < ALTO - 0.8):
            return False
        return not any(forma(o).Collide(t.GetEffectiveShape(), mm(sep)) for o, sep in obst if o is not t)

    def acomodar(t, caja_ref, lados, seps=(0.35, 0.8, 1.4)):
        """Prueba posiciones alrededor de caja_ref; deja el texto en la primera libre. Devuelve True si pudo."""
        x1, y1, x2, y2 = caja_ref
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        for lado in lados:
            for sep in seps:
                ang = 90 if lado in ("izq90", "der90") else 0
                t.SetTextAngleDegrees(ang)
                t.SetPosition(V(cx, cy))
                w, h = [pcbnew.ToMM(v) for v in (t.GetBoundingBox().GetWidth(), t.GetBoundingBox().GetHeight())]
                pos_ = {"arriba": (cx, y1 - h / 2 - sep), "abajo": (cx, y2 + h / 2 + sep),
                        "izq": (x1 - w / 2 - sep, cy), "der": (x2 + w / 2 + sep, cy),
                        "izq90": (x1 - w / 2 - sep, cy), "der90": (x2 + w / 2 + sep, cy)}[lado]
                t.SetPosition(V(*pos_))
                if libre(t):
                    obst.append((t, 0.2))
                    return True
        return False

    def caja_huella(fp):
        cajas = [caja_mm(p.GetBoundingBox()) for p in fp.Pads()]
        cajas += [caja_mm(g.GetBoundingBox()) for g in fp.GraphicalItems()
                  if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE"]
        return (min(c[0] for c in cajas), min(c[1] for c in cajas), max(c[2] for c in cajas),
                max(c[3] for c in cajas))

    x, y = pos(fps["J1"], "1")   # "+" junto al pin 1 de la bateria (la polaridad importa)
    t = texto("+", 0, 0, alto=1.2, grosor=0.2)
    if not acomodar(t, (x - 1.0, y - 1.0, x + 1.0, y + 1.0), ["der", "izq", "abajo"], (0.35, 0.8, 1.4, 2.0, 2.6)):
        board.Remove(t)
        print("  aviso: no cupo el + de J1")

    # 4. Nombres de conectores (antes que las referencias: importan mas)
    for ref, s, lados in ETIQUETAS:
        t = texto(s, 0, 0)
        if not acomodar(t, caja_huella(fps[ref]), lados):
            board.Remove(t)
            print(f"  aviso: no cupo la etiqueta {s} junto a {ref}")
    # 5. Referencias
    ocultas = []
    for ref, fp in sorted(fps.items(), key=lambda kv: (kv[1].GetPosition().y, kv[1].GetPosition().x)):
        if ref.startswith("H"):
            continue
        campo = fp.Reference()
        campo.SetKeepUpright(True)
        lados = ["arriba", "abajo", "izq", "der", "izq90", "der90"]
        if not acomodar(campo, caja_huella(fp), lados):
            campo.SetVisible(False)
            ocultas.append(ref)
    if ocultas:
        print("  referencias ocultas por falta de espacio:", ", ".join(ocultas))


# Textos fijos de serigrafia: (x, y, texto, alto, trazo)
SILK_FIJA = [
    (22.0, 5.2, "USB", 1.0, 0.15, 0),            # entre las filas de la Pico, junto al conector USB
    (30.0, 88.2, "MENÚ", 1.2, 0.18, 0),
    (60.0, 88.2, "REINICIO", 1.2, 0.18, 0),
    (5.8, 38.0, "INCLINA v1.0 2026", 1.6, 0.25, 90),   # a lo largo del borde izquierdo
    (75.0, 79.0, "IND474 UAI", 1.0, 0.15, 0),
    (75.0, 81.2, "Grupo INCLINA", 1.0, 0.15, 0),
]
# Nombres de conectores: (huella, texto, lados preferidos)
ETIQUETAS = [
    ("J1", "BAT", ["izq", "arriba"]),
    ("J2", "SWITCH", ["izq", "abajo"]),
    ("J4", "MATRIZ", ["abajo", "izq"]),
    ("J5", "MOTOR", ["izq", "abajo"]),
    ("J6", "BOTONES", ["abajo", "arriba"]),
]
CONTORNO_GY521 = (41.8, 41.9, 54.4, 62.6)   # donde queda el modulo GY-521 (21 x 16 mm aprox.; medir el nuestro)


if __name__ == "__main__":
    main()
