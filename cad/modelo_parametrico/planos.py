import sys; sys.argv = ["x", "out"]
import numpy as np, cadquery as cq, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.backends.backend_pdf import PdfPages
import inclina_carcasa as m
plt.rcParams["font.family"] = "DejaVu Sans"
NAVY = "#1E2140"; CORAL = "#C2410C"; GRIS = "#6B7080"

P = {"base": m.base(), "tapa": m.tapa(), "rejilla": m.rejilla(), "marco": m.marco(),
     "tecla_menu": m.tecla("MENU", *m.BOTONES["MENU"]), "tecla_start": m.tecla("START", *m.BOTONES["START"]),
     "asa_izq": m.asa(-1), "asa_der": m.asa(1)}
REF = {k: v[0] for k, v in m.componentes().items()}
COL = {"marco": "#55575F", "asa_izq": "#F2C28E", "asa_der": "#F2C28E", "base": "#8D97BF", "tapa": "#E9E4D8", "rejilla": "#55575F", "tecla_menu": "#F2A65A", "tecla_start": "#7CC48F"}

def loops(face, plano):
    out = []
    for w in [face.outerWire()] + face.innerWires():
        pts = []
        n = max(60, int(w.Length() * 3))
        for p in w.positions(list(np.linspace(0, 1, n))):
            pts.append((p.x, p.z) if plano == "XZ" else (p.y, p.z) if plano == "YZ" else (p.x, p.y))
        out.append(np.array(pts))
    return out

def seccion(shape, plano, v):
    eps = 0.004
    if plano == "XZ": caja = cq.Workplane("XY").box(400, eps, 400).translate((60, v, 25))
    elif plano == "YZ": caja = cq.Workplane("XY").box(eps, 400, 400).translate((v, 60, 25))
    else: caja = cq.Workplane("XY").box(400, 400, eps).translate((60, 60, v))
    try: s = shape.intersect(caja)
    except Exception: return []
    sel = {"XZ": ">Y", "YZ": ">X", "XY": ">Z"}[plano]
    try: caras = s.faces(sel).vals()
    except Exception: return []
    return [loops(f, plano) for f in caras]

def dibujar(ax, shape, plano, v, color, hatch=None, lw=0.9, alpha=1, ec=NAVY):
    for lps in seccion(shape, plano, v):
        verts, codes = [], []
        for i, l in enumerate(lps):
            a = 0.5 * np.sum(l[:-1, 0] * l[1:, 1] - l[1:, 0] * l[:-1, 1])
            if (i == 0 and a < 0) or (i > 0 and a > 0): l = l[::-1]
            verts += list(l) + [l[0]]; codes += [Path.MOVETO] + [Path.LINETO] * (len(l) - 1) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec=ec, lw=lw, hatch=hatch, alpha=alpha))

def cota(ax, p1, p2, txt, off=6, horiz=True, col=CORAL, fs=7.5):
    (x1, y1), (x2, y2) = p1, p2
    if horiz:
        y = y1 + off
        ax.plot([x1, x1], [y1, y], color=col, lw=0.5); ax.plot([x2, x2], [y2, y], color=col, lw=0.5)
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", color=col, lw=0.7, shrinkA=0, shrinkB=0))
        ax.text((x1 + x2) / 2, y + 0.8, txt, ha="center", va="bottom", fontsize=fs, color=col)
    else:
        x = x1 + off
        ax.plot([x1, x], [y1, y1], color=col, lw=0.5); ax.plot([x2, x], [y2, y2], color=col, lw=0.5)
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", color=col, lw=0.7, shrinkA=0, shrinkB=0))
        ax.text(x + 0.8, (y1 + y2) / 2, txt, ha="left", va="center", fontsize=fs, color=col, rotation=90)

def hoja(pdf, titulo, sub):
    fig = plt.figure(figsize=(16.54, 11.69))
    fig.text(0.04, 0.955, titulo, fontsize=17, weight="bold", color=NAVY)
    fig.text(0.04, 0.93, sub, fontsize=10, color=GRIS)
    fig.text(0.04, 0.025, "INCLINA · IND474 UAI · Cuerpo 120 × 120 × 50 mm, con asas 200 × 172 · cotas en mm · modelo: inclina_carcasa.py (CadQuery → STEP para Fusion 360)",
             fontsize=8, color=GRIS)
    return fig

def ejes(fig, rect, xl, yl, titulo):
    ax = fig.add_axes(rect); ax.set_aspect("equal"); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.axis("off")
    ax.set_title(titulo, fontsize=10.5, color=NAVY, loc="left", weight="bold"); return ax

with PdfPages("out/INCLINA_planos.pdf") as pdf:
    # ---------- Hoja 1: tapa vista superior + base planta ----------
    fig = hoja(pdf, "Plano 1 · Plantas", "Tapa difusora vista desde arriba y base en planta (corte a 10 mm del piso). Origen: esquina delantera izquierda.")
    ax = ejes(fig, [0.03, 0.08, 0.46, 0.8], (-52, 172), (-48, 162), "Vista superior: tapa encajada, teclas y asas (asas cortadas a z = 17)")
    for k in ("asa_izq", "asa_der"): dibujar(ax, P[k], "XY", m.ASA_Z, COL[k])
    dibujar(ax, P["tapa"], "XY", 46.8, COL["tapa"])
    dibujar(ax, P["base"], "XY", 49.0, COL["base"], lw=0.6)
    dibujar(ax, P["rejilla"], "XY", 45.5, "#9A9CA3", lw=0.4)
    for k in ("tecla_menu", "tecla_start"): dibujar(ax, P[k], "XY", 48.0, COL[k])
    cota(ax, (0, 120), (120, 120), "120", off=8); cota(ax, (120, 0), (120, 120), "120", off=8, horiz=False)
    cota(ax, (-40, 146), (160, 146), "200 con asas", off=6)
    cota(ax, (160, -26), (160, 146), "172 con asas", off=5, horiz=False)
    cota(ax, (-20, 60), (0, 60), "20 dedos", off=0)
    ax.text(-30, 155, "asa 20 × 18, chaflán 45° (z = 8 a 26)", fontsize=7.5, color=NAVY)
    ax.text(60, 117, "borde 3 sobre la tapa", ha="center", fontsize=7, color=CORAL)
    cota(ax, (28, 92), (92, 92), "ventana 64 (difusor 0,8)", off=16)
    cota(ax, (0, 15.5), (45, 15.5), "45", off=-20); cota(ax, (45, 15.5), (75, 15.5), "30 entre ejes", off=-20)
    cota(ax, (0, 0), (0, 15.5), "15,5", off=-12, horiz=False)
    cota(ax, (0, 112), (8, 112), "8", off=14)
    ax.text(45, 4, "MENÚ Ø12,2", ha="center", fontsize=7.5, color=NAVY); ax.text(75, 4, "START Ø12,2", ha="center", fontsize=7.5, color=NAVY)
    ax.text(124, 4, "4 × M2 avellanado\nR esquinas 10", fontsize=7.5, color=NAVY)
    ax.text(60, -16, "▼ lado del usuario (frente)", ha="center", fontsize=8.5, color=GRIS)
    ax2 = ejes(fig, [0.52, 0.08, 0.46, 0.8], (-52, 172), (-48, 162), "Base en planta (corte a z = 10) con PCB y módulos")
    dibujar(ax2, P["base"], "XY", 10, COL["base"])
    for n in ["Batería LiPo 3000 mAh", "HW-668 (elevador)", "Vibrador"]:
        dibujar(ax2, REF[n], "XY", 4, "#BFD7EA", lw=0.5, ec=GRIS)
    pcb = REF["PCB v2.0"]; dibujar(ax2, pcb, "XY", m.Z_PCB + 0.8, "#2E8B4E", alpha=0.18, lw=0.6, ec="#2E8B4E")
    cota(ax2, (0, 120), (120, 120), "120", off=8)
    cota(ax2, (0, 60), (15, 60), "15", off=0.0)
    cota(ax2, (15, 7.5), (105, 7.5), "PCB 90", off=-14)
    cota(ax2, (120, 7.5), (120, 97.5), "PCB 90", off=8, horiz=False)
    cota(ax2, (120, 0), (120, 7.5), "7,5", off=16, horiz=False)
    for (px, py) in m.AGUJEROS_PCB:
        x, y = m.E(px, py); ax2.plot(x, y, "+", color=CORAL, ms=8)
    ax2.text(19, 101, "4 postes Ø7,5 × 14\ninserto M3 (Ø4 × 6,5)", fontsize=7, color=NAVY)
    bx, by = m.BAT_C; ax2.text(bx, by, "bolsillo batería\n52 × 66 × 3", ha="center", va="center", fontsize=7.5, color=NAVY)
    ax2.text(m.HW668_C[0], m.HW668_C[1], "HW-668", ha="center", va="center", fontsize=7, color=NAVY)
    ax2.text(m.VIB_C[0], m.VIB_C[1], "vibrador", ha="center", va="center", fontsize=7, color=NAVY)
    ax2.annotate("USB-C 14 × 9\n(z = 32,2)", (0, m.USB_Y), (-21, m.USB_Y + 14), fontsize=7.5, color=CORAL, arrowprops=dict(arrowstyle="->", color=CORAL))
    ax2.annotate("ranura del deslizador\n8,6 × 5,4 (z = 26,1)", (120, m.SW_C[1]), (88, 133), fontsize=7.5, color=CORAL, arrowprops=dict(arrowstyle="->", color=CORAL))
    ax2.annotate("5 ranuras de sonido 30 × 1,8", (m.E(29.5, 25)[0], 120), (-10, 133), fontsize=7.5, color=CORAL, arrowprops=dict(arrowstyle="->", color=CORAL))
    pdf.savefig(fig); plt.close(fig)

    # ---------- Hoja 2: cortes ----------
    fig = hoja(pdf, "Plano 2 · Cortes", "A–A por el USB-C (y = 53) y B–B por las teclas (y = 15,5). Se ve desde el frente.")
    for i, (nom, yv, xl) in enumerate([("A–A (y = 53, por el USB-C, la placa y la batería)", m.USB_Y, (-48, 200)),
                                       ("B–B (y = 15,5, por las teclas MENÚ y START)", m.BOTONES["MENU"][1], (-48, 200))]):
        ax = ejes(fig, [0.04, 0.50 - i * 0.43, 0.92, 0.40], xl, (-6, 62), nom)
        for n, s in REF.items():
            dibujar(ax, s, "XZ", yv, "#CFE3D6" if "PCB" in n else "#D9DCE6", lw=0.5, ec=GRIS)
        for n, s in P.items(): dibujar(ax, s, "XZ", yv, COL[n], hatch="////" if n in ("base", "tapa") else None)
        zs = [(0, "0"), (m.PISO, "3 piso"), (m.Z_PCB, "17 PCB"), (m.Z_PCB_TOP, "18,6"), (m.Z_MAT, "33,6 matriz"),
              (m.Z_MAT - m.MARCO_T, "32 marco"), (m.Z_TAPA, "44 tapa"), (m.Z_TAPA_TOP, "47"), (m.H, "50 borde")]
        if i == 1: zs = [(m.Z_TACT_TOP, "23,6 pulsador"), (m.Z_TAPA - 8, "36 tubo guía"), (m.Z_TAPA_TOP, "47 tapa"), (m.Z_TAPA_TOP + 2.5, "49 tecla · 50 borde")]
        for z, t in zs:
            ax.plot([176, 180], [z, z], color=CORAL, lw=0.6); ax.text(181, z, t, va="center", fontsize=7.5, color=CORAL)
        if i == 0:
            cota(ax, (0, 0), (120, 0), "120", off=-5)
            ax.text(-11, m.Z_USB + 7, "USB-C", fontsize=7.5, color=CORAL, va="center")
            ax.text(-30, 30, "asa 20 × 18", ha="center", fontsize=7.5, color=NAVY)
            ax.text(60, 55, "rejilla 10,8 + matriz + marco atornillados a la tapa · difusor 1,0", ha="center", fontsize=7.5, color=NAVY)
            ax.text(42, 24.5, "RP2350-Plus en zócalos (≈ 12)", ha="center", fontsize=7, color=NAVY)
            ax.text(87, 7.5, "batería 10", ha="center", fontsize=7, color=NAVY)
        else:
            ax.text(45, 30, "MENÚ", ha="center", fontsize=7.5, color=NAVY); ax.text(75, 30, "START", ha="center", fontsize=7.5, color=NAVY)
            cota(ax, (45, 52), (75, 52), "30", off=3)
    pdf.savefig(fig); plt.close(fig)

    # ---------- Hoja 3: piezas ----------
    fig = hoja(pdf, "Plano 3 · Rejilla y teclas", "Rejilla con orejas M2 (PLA negro) y teclas con cono a 45° bajo el tope (sin soportes).")
    ax = ejes(fig, [0.03, 0.12, 0.5, 0.75], (14, 106), (14, 108), "Rejilla vista inferior (corte a 36: orejas M2 en las esquinas)")
    dibujar(ax, P["rejilla"], "XY", 36.0, COL["rejilla"])
    cota(ax, (26.8, 93.2), (93.2, 93.2), "66,4 exterior", off=6)
    cota(ax, (28, 28), (36, 28), "paso 8", off=-6)
    ax.text(60, 16, "muros 1,2 · 4 orejas M2 a ±38,5 · la matriz va en el marco, debajo", ha="center", fontsize=7.5, color=NAVY)
    ax2 = ejes(fig, [0.56, 0.12, 0.4, 0.75], (30, 62), (18, 54), "Tecla MENÚ en corte (START es igual, con triángulo)")
    dibujar(ax2, P["tecla_menu"], "XZ", m.BOTONES["MENU"][1], COL["tecla_menu"])
    dibujar(ax2, P["tapa"], "XZ", m.BOTONES["MENU"][1], COL["tapa"], hatch="////")
    dibujar(ax2, REF["Pulsador MENU"], "XZ", m.BOTONES["MENU"][1], "#D9DCE6", lw=0.5, ec=GRIS)
    for z, t in [(23.6, "23,6 apoyo en el pulsador"), (30.0, "30 cono a 45°"), (34.0, "34–35,5 tope Ø16"), (36.0, "36 fondo del tubo"), (47.0, "47 tapa"), (49.0, "49 (sobresale 2)")]:
        ax2.plot([52, 54], [z, z], color=CORAL, lw=0.6); ax2.text(54.5, z, t, va="center", fontsize=7.5, color=CORAL)
    ax2.text(40, 30, "vástago\nØ8", ha="center", fontsize=7.5, color=NAVY)
    ax2.text(40, 44, "Ø11,8", ha="center", fontsize=7.5, color=NAVY)
    pdf.savefig(fig); plt.close(fig)
print("ok")
