import sys, itertools; sys.argv=["x","out"]
import inclina_carcasa as m
P={"base":m.base(),"tapa":m.tapa(),"rejilla":m.rejilla(),"tecla_menu":m.tecla("MENU",*m.BOTONES["MENU"]),"tecla_start":m.tecla("START",*m.BOTONES["START"])}
for a,b in itertools.combinations(P,2):
    v=P[a].intersect(P[b]).val().Volume()
    print(f"{a:12s} x {b:12s}: {v:8.3f} mm3")
# holguras clave
print("USB centro z", m.Z_USB, "y", m.USB_Y, " rocker y", m.ROCKER_Y)
print("botones", m.BOTONES)
print("RP2350 top", m.Z_PCB_TOP+12, "matriz inf", m.Z_MAT, "-> holgura", m.Z_MAT-(m.Z_PCB_TOP+12))
print("bateria top", m.PISO+10, "PCB inf", m.Z_PCB, "-> holgura", m.Z_PCB-(m.PISO+10))
