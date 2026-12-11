#!/usr/bin/env python3
"""Genera BOM.csv y netlist.csv a partir del esquematico (exporta la netlist con kicad-cli).

Ejecutar desde la raiz del proyecto:   python scripts/gen_listas.py
Ruta de kicad-cli: variable KICAD_CLI o las rutas por defecto (igual que verificar.py).
"""
import csv
import os
import shutil
import subprocess
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import find, find_all, loads  # noqa: E402

PROYECTO = "INCLINA"
CANDIDATOS = [os.environ.get("KICAD_CLI"), r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe",
              r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe", shutil.which("kicad-cli")]
CLI = next((c for c in CANDIDATOS if c and os.path.exists(c)), None)

NOTAS = {  # notas de montaje por referencia (seccion 4 de la especificacion); lo que dice el simbolo no se repite
    "U1": "Los 2 sockets hembra 1x20 se compran aparte. Pads ampliados a 1.8 mm",
    "J3": "Pads ampliados a 1.9 mm",
    "J1": "Pads ampliados a 1.9 x 2.0 mm", "J2": "Pads ampliados a 1.9 x 2.0 mm", "J5": "Pads ampliados a 1.9 x 2.0 mm",
    "J4": "Pads ampliados a 1.9 x 1.95 mm", "J6": "Pads ampliados a 1.9 x 1.95 mm",
    "SW1": "Pads ampliados a 3.2 x 2.2 mm", "SW2": "Pads ampliados a 3.2 x 2.2 mm",
    "Q1": "Verificar pinout E-B-C. Pads ampliados a 1.7 mm", "Q2": "Verificar pinout E-B-C. Pads ampliados a 1.7 mm",
    "C1": "Respetar polaridad (+ al pad cuadrado)", "D1": "Banda del diodo = cátodo (pad cuadrado)",
    "D2": "Banda = cátodo", "D3": "Banda = cátodo", "BZ1": "+ al pad cuadrado",
}


DESC_COMPRA = {  # descripcion para comprar, por valor del simbolo
    "Buzzer pasivo": "Buzzer pasivo 12 mm, patas a 7,6 mm",
    "470uF 10V": "Condensador electrolítico 470 uF 10 V (o 16 V), 8 mm, paso 3,5 mm",
    "100nF": "Condensador cerámico 100 nF (104), paso 5 mm",
    "1N5817": "Diodo Schottky 1N5817 (1 A, 20 V)",
    "1N4148": "Diodo de señal 1N4148",
    "BAT": "Conector JST XH 2 pines vertical (macho para placa)",
    "SWITCH": "Conector JST XH 2 pines vertical (macho para placa)",
    "MOTOR": "Conector JST XH 2 pines vertical (macho para placa)",
    "MATRIZ": "Conector JST XH 3 pines vertical (macho para placa)",
    "BOTONES": "Conector JST XH 3 pines vertical (macho para placa)",
    "IMU_GY-521": "Socket hembra 1x08, 2,54 mm (para el módulo GY-521)",
    "2N2222A": "Transistor NPN 2N2222A o P2N2222A, TO-92",
    "1k": "Resistencia 1 kOhm 1/4 W", "330": "Resistencia 330 Ohm 1/4 W",
    "100k": "Resistencia 100 kOhm 1/4 W", "33": "Resistencia 33 Ohm 1/4 W",
    "MENÚ": "Pulsador táctil 12 x 12 mm, 4 patas", "REINICIO": "Pulsador táctil 12 x 12 mm, 4 patas",
    "RaspberryPi_Pico": "Raspberry Pi Pico o Pico W, con pines soldados",
}
FUNCION_PIN = {  # nombres utiles para los pines de conectores genericos
    ("J1", "1"): "+ (OUT+ del TP4056)", ("J1", "2"): "- (OUT- del TP4056)",
    ("J2", "1"): "entrada del interruptor", ("J2", "2"): "salida del interruptor",
    ("J5", "1"): "+ del motor", ("J5", "2"): "- del motor",
    ("J4", "1"): "VBAT de la matriz", ("J4", "2"): "DIN de la matriz", ("J4", "3"): "GND de la matriz",
    ("J6", "1"): "botón MENÚ externo", ("J6", "2"): "botón REINICIO externo", ("J6", "3"): "GND",
    ("SW1", "1"): "señal", ("SW1", "2"): "GND", ("SW2", "1"): "señal", ("SW2", "2"): "GND",
    **{("J3", str(i + 1)): n for i, n in enumerate("VCC GND SCL SDA XDA XCL AD0 INT".split())},
}


def main():
    raiz = os.getcwd()
    sch = os.path.join(raiz, PROYECTO, PROYECTO + ".kicad_sch")
    tmp = os.path.join(raiz, PROYECTO, "verificacion", "netlist.net")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    if not CLI:
        sys.exit("No encuentro kicad-cli (define KICAD_CLI)")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", tmp, sch], check=True,
                   capture_output=True)
    with open(tmp, encoding="utf-8") as f:
        net = loads(f.read())

    # nombres de pines por libreria (para la columna Funcion)
    nombres_pin = {}
    for lp in find_all(find(net, "libparts"), "libpart"):
        clave = f"{find(lp, 'lib')[1]}:{find(lp, 'part')[1]}"
        pins = find(lp, "pins")
        nombres_pin[clave] = {find(p, "num")[1]: find(p, "name")[1] for p in find_all(pins, "pin")} if pins else {}

    comps = OrderedDict()
    for c in find_all(find(net, "components"), "comp"):
        ref = find(c, "ref")[1]
        ls = find(c, "libsource")
        props = {find(p, "name")[1]: find(p, "value")[1] for p in find_all(c, "property")
                 if find(p, "name") and find(p, "value")}
        comps[ref] = {"valor": find(c, "value")[1], "huella": find(c, "footprint")[1],
                      "desc": props.get("Description") or (find(c, "description") or ["", ""])[1],
                      "lib": f"{find(ls, 'lib')[1]}:{find(ls, 'part')[1]}"}

    # BOM agrupada por valor + huella (los agujeros no van: no se compran)
    grupos = OrderedDict()
    for ref, c in comps.items():
        if ref.startswith("H"):
            continue
        grupos.setdefault((DESC_COMPRA.get(c["valor"], c["valor"]), c["huella"]), []).append(ref)

    def orden(ref):
        letras = "".join(ch for ch in ref if ch.isalpha())
        return letras, int("".join(ch for ch in ref if ch.isdigit()) or 0)

    with open(os.path.join(raiz, "BOM.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Referencia", "Cantidad", "Valor", "Descripción", "Huella KiCad", "THT/SMD", "Cara", "Notas"])
        for (desc, huella), refs in sorted(grupos.items(), key=lambda kv: orden(sorted(kv[1], key=orden)[0])):
            refs = sorted(refs, key=orden)
            valores = ", ".join(dict.fromkeys(comps[r]["valor"] for r in refs))
            if len(refs) == 1:
                notas = "; ".join(x for x in (comps[refs[0]]["desc"], NOTAS.get(refs[0])) if x)
            else:
                notas = "; ".join([f"{r}: {comps[r]['desc']}" for r in refs] +
                                  sorted({NOTAS[r] for r in refs if r in NOTAS}))
            w.writerow([", ".join(refs), len(refs), valores, desc, huella, "THT", "Top", notas])

    with open(os.path.join(raiz, "netlist.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Red", "Componente", "Pin", "Función"])
        for n in find_all(find(net, "nets"), "net"):
            nombre = find(n, "name")[1]
            if nombre.startswith("unconnected"):
                continue
            for x in find_all(n, "node"):
                ref, pin = find(x, "ref")[1], find(x, "pin")[1]
                funcion = FUNCION_PIN.get((ref, pin)) or nombres_pin.get(comps[ref]["lib"], {}).get(pin, "")
                if funcion in ("~", "") or funcion.startswith("Pin_"):
                    funcion = (find(x, "pinfunction") or ["", ""])[1] or f"pin {pin}"
                w.writerow([nombre.lstrip("/"), ref, pin, funcion])
    print(f"BOM.csv ({len(grupos)} líneas) y netlist.csv escritos")


if __name__ == "__main__":
    main()
