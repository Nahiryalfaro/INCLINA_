#!/usr/bin/env python3
"""Fase 4: genera el paquete de fabricacion para JLCPCB (2 capas, sin ensamblaje) en fabricacion/.

Ejecutar desde la raiz del proyecto:   python scripts/gen_fabricacion.py
No modifica el .kicad_pcb. Ruta de kicad-cli: variable KICAD_CLI o las rutas por defecto.

Genera:
  fabricacion/gerbers/       Gerbers (F.Cu, B.Cu, F.Mask, B.Mask, F.SilkS, B.SilkS, Edge.Cuts) con extensiones
                             Protel, sin X2 ni atributos de netlist, serigrafia recortada por la mascara (como pide la
                             guia de KiCad de JLCPCB) y taladros Excellon en mm, origen absoluto, PTH y NPTH separados.
  fabricacion/INCLINA_gerbers.zip          lo que se sube a JLCPCB
  fabricacion/mapa_taladros_*.pdf          mapa de taladros (no va en el zip)
  fabricacion/INCLINA_1a1.pdf              cara superior a escala 1:1 para imprimir y probar las piezas reales
                                           (la placa queda centrada en la hoja A4 si esta instalado pypdf)
  fabricacion/INCLINA_esquematico.pdf      esquematico para tener a mano al soldar y probar
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

PROYECTO = "INCLINA"
CANDIDATOS = [os.environ.get("KICAD_CLI"), r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe",
              r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe", shutil.which("kicad-cli")]
CLI = next((c for c in CANDIDATOS if c and os.path.exists(c)), None)
CAPAS = "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"


def cli(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"kicad-cli fallo ({' '.join(args[:3])}):\n{r.stdout}\n{r.stderr}")
    return r.stdout


def centrar_1a1(ruta):
    """KiCad dibuja la placa en el origen (0, 0), pegada a la esquina de la hoja, y las impresoras no imprimen los
    bordes. Esto mueve el dibujo al centro de la hoja A4 sin cambiar la escala (usa pypdf si esta instalado)."""
    try:
        from pypdf import PdfReader, PdfWriter, Transformation
    except ImportError:
        print("  Aviso: sin pypdf la hoja 1:1 queda en la esquina (instalar con: pip install pypdf)")
        return
    mm = 72 / 25.4
    lector, escritor = PdfReader(ruta), PdfWriter()
    for pagina in lector.pages:
        alto = float(pagina.mediabox.height)
        ancho = float(pagina.mediabox.width)
        dx = (ancho - 90 * mm) / 2                 # la placa mide 90 x 90 mm
        dy = (alto - 90 * mm) / 2
        pagina.add_transformation(Transformation().translate(tx=dx, ty=-dy))
        escritor.add_page(pagina)
    with open(ruta, "wb") as f:
        escritor.write(f)
    print("  Hoja 1:1 centrada en la página")


def main():
    if not CLI:
        sys.exit("No encuentro kicad-cli (define KICAD_CLI)")
    raiz = os.getcwd()
    pcb = os.path.join(raiz, PROYECTO, PROYECTO + ".kicad_pcb")
    fab = os.path.join(raiz, "fabricacion")
    gerb = os.path.join(fab, "gerbers")
    if os.path.isdir(gerb):
        shutil.rmtree(gerb)
    os.makedirs(gerb)

    cli("pcb", "export", "gerbers", "--layers", CAPAS, "--subtract-soldermask", "--no-x2", "--no-netlist",
        "-o", gerb + os.sep, pcb)
    cli("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal", "--excellon-separate-th", "--generate-map", "--map-format", "pdf",
        "-o", gerb + os.sep, pcb)
    for mapa in glob.glob(os.path.join(gerb, "*.pdf")):   # el mapa queda fuera del zip
        tipo = "NPTH" if "NPTH" in os.path.basename(mapa) else "PTH"
        destino = os.path.join(fab, f"mapa_taladros_{tipo}.pdf")
        os.replace(mapa, destino)

    archivos = sorted(f for f in glob.glob(os.path.join(gerb, "*")) if os.path.isfile(f))
    zip_path = os.path.join(fab, f"{PROYECTO}_gerbers.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in archivos:
            z.write(f, os.path.basename(f))

    hoja = os.path.join(fab, f"{PROYECTO}_1a1.pdf")
    cli("pcb", "export", "pdf", "--mode-single", "--layers", "F.Cu,F.SilkS,Edge.Cuts", "--drill-shape-opt", "2",
        "--black-and-white", "-o", hoja, pcb)
    centrar_1a1(hoja)
    cli("sch", "export", "pdf", "-o", os.path.join(fab, f"{PROYECTO}_esquematico.pdf"),
        os.path.join(raiz, PROYECTO, PROYECTO + ".kicad_sch"))

    print(f"Paquete en {fab}")
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            print(f"  {info.filename:40} {info.file_size:>8} bytes")
        print(f"  {os.path.basename(zip_path)}: {len(z.infolist())} archivos, {os.path.getsize(zip_path)} bytes")
    for f in sorted(glob.glob(os.path.join(fab, "*.pdf"))):
        print(f"  {os.path.basename(f)}")


if __name__ == "__main__":
    main()
