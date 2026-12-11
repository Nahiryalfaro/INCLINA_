# Exporta cada pieza en su orientación de impresión (apoyada en z = 0, centrada), lista para el laminador.
import sys, os; sys.argv = ["x", "out"]
import cadquery as cq, inclina_carcasa as m
OUT = "out/STL_para_imprimir"; os.makedirs(OUT, exist_ok=True)
piezas = {
    "01_probeta_holguras": (m.probeta(), None),
    "02_base": (m.base(), None),
    "03_tapa_boca_abajo": (m.tapa(), ((1, 0, 0), 180)),
    "04_rejilla": (m.rejilla(), None),
    "04b_marco_matriz": (m.marco(), None),
    "05_tecla_menu": (m.tecla("MENU", *m.BOTONES["MENU"]), None),
    "06_tecla_start": (m.tecla("START", *m.BOTONES["START"]), None),
    "07_asa_izq": (m.asa(-1), None),
    "08_asa_der": (m.asa(1), None),
    "09_deslizador": (m.deslizador(), None),
    "10_perilla": (m.perilla(), ((0, 1, 0), 90)),
}
for n, (s, rot) in piezas.items():
    sh = s.val()
    if rot: sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(*rot[0]), rot[1])
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-(bb.xmin + bb.xmax)/2, -(bb.ymin + bb.ymax)/2, -bb.zmin))
    cq.exporters.export(cq.Workplane().add(sh), f"{OUT}/{n}.stl", tolerance=0.05, angularTolerance=0.15)
    bb = sh.BoundingBox()
    print(f"{n:28s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.1f} mm")
