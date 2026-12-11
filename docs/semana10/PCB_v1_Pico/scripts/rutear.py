"""Router A* sobre rejilla, en 2 capas (F.Cu preferente; B.Cu y vias solo si hace falta). Sin dependencias.

Basado en el router de una capa del ejemplo del curso (MANDO_SNES), con estos agregados:
  - dos capas: F.Cu (coste 1 por celda) y B.Cu (coste COSTE_CAPA[1]); cambiar de capa pone una via (COSTE_VIA);
  - ancho de pista por red (las redes de potencia van mas anchas);
  - pads con forma real (circulo, ovalo, rectangulo redondeado), no solo circulos;
  - zonas prohibidas (por ejemplo, alrededor de los tornillos M3);
  - una red puede empalmar en cualquier punto de su propia pista (uniones en T), no solo en los pads.

Modelo: rejilla de PASO mm por capa. Cada celda guarda el "dueno" del cobre que la bloquea: LIBRE (-1), un numero de
red (>= 0) o MIXTO (-2: borde, agujero, zona prohibida o dos redes distintas). La rejilla se construye para un ancho de
pista dado (preparar): los obstaculos se inflan en clearance + medio ancho. Una red puede pasar por celdas LIBRE o de
su propia red.

    r = Router(ancho_mm, alto_mm, radio_esquina_mm)
    r.pad(x, y, mx, my, radio_esquina, red)   # pad THT (ambas capas). mx, my = medio ancho y medio alto
    r.agujero(x, y, radio)                    # NPTH
    r.prohibida(x, y, radio)                  # zona sin cobre (ambas capas)
    r.preparar(ancho_pista)                   # (re)construye la rejilla para ese ancho; respeta las rutas fijas
    r.congelar()                              # guarda el estado para reintentar (reiniciar)
    ruta = r.rutear(red, ancho, capas=(0,))   # une todos los pads de la red; None si falla
    r.fijar()                                 # las rutas actuales pasan a ser fijas (no las borra reiniciar)
    r.reiniciar()                             # borra las rutas no fijas y vuelve al estado congelado
Una ruta es {"segs": [((x1, y1), (x2, y2), capa, ancho)], "vias": [(x, y)], "celdas": [(i, j, capa)]}.
"""
import heapq
import math

PASO = 0.2            # mm por celda
CLEARANCE = 0.2       # mm, cobre-cobre
BORDE = 0.3           # mm, cobre a Edge.Cuts
SEP_AGUJERO = 0.25    # mm, cobre a agujero sin cobre
MARGEN = 0.05         # mm extra para que el redondeo a rejilla nunca viole el DRC
VIA_DIAM, VIA_TALADRO = 0.8, 0.4
COSTE_CAPA = (1.0, 4.0)    # coste por celda en F.Cu y en B.Cu (B.Cu es el plano de GND: se usa poco)
COSTE_VIA = 30.0           # en celdas: una via "cuesta" como 6 mm de pista
PENALIZACION_GIRO = 0.05   # en celdas; solo desempata para que salgan tramos largos y no escaleras
MAX_EXPANSIONES = 400_000  # corta una busqueda que no va a ninguna parte
LIBRE, MIXTO = -1, -2


def largo(ruta):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b, *_ in ruta["segs"])


def dist_pad(px, py, pad):
    """Distancia de (px, py) al borde de un pad rectangular redondeado (negativa si esta dentro)."""
    x, y, mx, my, rr = pad[:5]
    dx = max(abs(px - x) - (mx - rr), 0.0)
    dy = max(abs(py - y) - (my - rr), 0.0)
    if dx == 0.0 and dy == 0.0:
        return -min(mx - abs(px - x), my - abs(py - y))
    return math.hypot(dx, dy) - rr


class Router:
    def __init__(self, ancho, alto, radio_esquina):
        self.w, self.h, self.r = ancho, alto, radio_esquina
        self.nx, self.ny = int(round(ancho / PASO)) + 1, int(round(alto / PASO)) + 1
        self.pads, self.agujeros, self.prohibidas = [], [], []
        self.rutas, self.fijas = {}, set()
        self.hw = None
        self.occ = None
        self._base = None

    # ---- obstaculos -----------------------------------------------------------------------------------------
    def pad(self, x, y, mx, my, rr, red):
        self.pads.append((x, y, mx, my, min(rr, mx, my), red))

    def agujero(self, x, y, radio):
        self.agujeros.append((x, y, radio))

    def prohibida(self, x, y, radio):
        self.prohibidas.append((x, y, radio))

    def _dist_al_borde(self, x, y):
        r = self.r
        cx = min(max(x, r), self.w - r)
        cy = min(max(y, r), self.h - r)
        return r - math.hypot(x - cx, y - cy)

    def _celdas_cerca(self, x, y, alcance):
        n = int(alcance / PASO) + 1
        ci, cj = int(round(x / PASO)), int(round(y / PASO))
        for j in range(max(0, cj - n), min(self.ny, cj + n + 1)):
            for i in range(max(0, ci - n), min(self.nx, ci + n + 1)):
                yield i, j

    def _poner(self, capa, k, red):
        o = self.occ[capa]
        if o[k] == LIBRE:
            o[k] = red
        elif o[k] != red:
            o[k] = MIXTO

    def _marcar_disco(self, x, y, radio, red, capas=(0, 1)):
        r2 = radio * radio
        for i, j in self._celdas_cerca(x, y, radio):
            if (i * PASO - x) ** 2 + (j * PASO - y) ** 2 <= r2:
                for c in capas:
                    self._poner(c, j * self.nx + i, red)

    def _marcar_pad(self, pad, inflado):
        x, y, mx, my, rr, red = pad
        for i, j in self._celdas_cerca(x, y, max(mx, my) + inflado):
            if dist_pad(i * PASO, j * PASO, pad) < inflado:
                for c in (0, 1):
                    self._poner(c, j * self.nx + i, red)

    def _marcar_segmento(self, a, b, capa, ancho, red):
        radio = ancho / 2 + CLEARANCE + self.hw
        pasos = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (PASO / 2)))
        for s in range(pasos + 1):
            t = s / pasos
            self._marcar_disco(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, radio, red, (capa,))

    def _marcar_ruta(self, red, ruta):
        for a, b, capa, ancho in ruta["segs"]:
            self._marcar_segmento(a, b, capa, ancho, red)
        for x, y in ruta["vias"]:
            self._marcar_disco(x, y, VIA_DIAM / 2 + CLEARANCE + self.hw, red)

    def preparar(self, ancho_pista):
        """Construye la rejilla para pistas de ese ancho. Las rutas ya hechas se vuelven a marcar."""
        self.hw = ancho_pista / 2
        self.occ = [[LIBRE] * (self.nx * self.ny) for _ in range(2)]
        margen_borde = BORDE + self.hw + MARGEN
        for j in range(self.ny):
            for i in range(self.nx):
                if self._dist_al_borde(i * PASO, j * PASO) < margen_borde:
                    self.occ[0][j * self.nx + i] = self.occ[1][j * self.nx + i] = MIXTO
        for x, y, radio in self.prohibidas:
            self._marcar_disco(x, y, radio + self.hw, MIXTO)
        for x, y, radio in self.agujeros:
            self._marcar_disco(x, y, radio + SEP_AGUJERO + self.hw + MARGEN, MIXTO)
        for p in self.pads:
            self._marcar_pad(p, CLEARANCE + self.hw + MARGEN)
        for red, ruta in self.rutas.items():
            self._marcar_ruta(red, ruta)
        self._base = None

    def congelar(self):
        self._base = ([list(self.occ[0]), list(self.occ[1])], dict(self.rutas))

    def fijar(self):
        self.fijas |= set(self.rutas)

    def reiniciar(self):
        occ, rutas = self._base
        self.occ = [list(occ[0]), list(occ[1])]
        self.rutas = dict(rutas)

    # ---- busqueda -------------------------------------------------------------------------------------------
    def _celdas_pad(self, pad):
        """Celdas cuyo centro cae dentro del pad (0.1 mm hacia dentro); al menos la celda del centro."""
        x, y, mx, my = pad[:4]
        out = [(i, j) for i, j in self._celdas_cerca(x, y, max(mx, my))
               if dist_pad(i * PASO, j * PASO, pad) <= -0.1]
        return out or [(int(round(x / PASO)), int(round(y / PASO)))]

    def _via_cabe(self, i, j, red):
        alcance = max(VIA_DIAM / 2 - self.hw, 0.0) + PASO
        for ii, jj in self._celdas_cerca(i * PASO, j * PASO, alcance):
            if (ii - i) ** 2 + (jj - j) ** 2 <= (alcance / PASO) ** 2:
                k = jj * self.nx + ii
                for c in (0, 1):
                    o = self.occ[c][k]
                    if o != LIBRE and o != red:
                        return False
        return True

    def _astar(self, red, origenes, destinos, centro, capas):
        nx, ny, occ = self.nx, self.ny, self.occ
        tx, ty, tr = centro[0] / PASO, centro[1] / PASO, centro[2] / PASO

        def h(i, j):  # distancia octil hasta el borde del pad destino (admisible)
            a, b = abs(tx - i), abs(ty - j)
            return max(0.0, max(a, b) + 0.41421356 * min(a, b) - tr)

        g, padre, abiertos = {}, {}, []
        for o in origenes:
            g[o] = 0.0
            heapq.heappush(abiertos, (h(o[0], o[1]), 0.0, o, None, (0, 0)))
        vecinos = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                   (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142))
        cerrados, expansiones = set(), 0
        while abiertos and expansiones < MAX_EXPANSIONES:
            f, gc, c, p, dir_llegada = heapq.heappop(abiertos)
            if c in cerrados:
                continue
            cerrados.add(c)
            padre[c] = p
            expansiones += 1
            if c in destinos:
                camino = []
                while c is not None:
                    camino.append(c)
                    c = padre[c]
                return camino[::-1]
            i, j, capa = c
            o_capa = occ[capa]
            coste_capa = COSTE_CAPA[capa]
            for di, dj, coste in vecinos:
                ni, nj = i + di, j + dj
                if not (0 <= ni < nx and 0 <= nj < ny):
                    continue
                o = o_capa[nj * nx + ni]
                if o != LIBRE and o != red:
                    continue
                if di and dj:  # en diagonal no se cortan esquinas ocupadas
                    o1, o2 = o_capa[j * nx + ni], o_capa[nj * nx + i]
                    if (o1 != LIBRE and o1 != red) or (o2 != LIBRE and o2 != red):
                        continue
                v = (ni, nj, capa)
                giro = PENALIZACION_GIRO if dir_llegada != (0, 0) and dir_llegada != (di, dj) else 0.0
                ng = gc + coste * coste_capa + giro
                if ng < g.get(v, 1e18):
                    g[v] = ng
                    heapq.heappush(abiertos, (ng + h(ni, nj), ng, v, c, (di, dj)))
            if len(capas) > 1:  # via: cambio de capa en la misma celda
                otra = 1 - capa
                v = (i, j, otra)
                ng = gc + COSTE_VIA
                if otra in capas and ng < g.get(v, 1e18) and self._via_cabe(i, j, red):
                    g[v] = ng
                    heapq.heappush(abiertos, (ng + h(i, j), ng, v, c, (0, 0)))
        return None

    @staticmethod
    def _tramos(camino):
        """Corta el camino de celdas en tramos por capa y deja solo los vertices donde cambia la direccion."""
        tramos, actual = [], [camino[0]]
        for a, b in zip(camino, camino[1:]):
            if b[2] != a[2]:
                tramos.append(actual)
                actual = [b]
            else:
                actual.append(b)
        tramos.append(actual)
        out = []
        for t in tramos:
            if len(t) >= 3:
                s = [t[0]]
                for a, b, c in zip(t, t[1:], t[2:]):
                    if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
                        s.append(b)
                s.append(t[-1])
                t = s
            out.append(t)
        return out

    def _unir(self, red, ancho, capas, ruta, conectados, destino, solo_celdas=None):
        """A* desde los pads conectados y la pista propia (o desde solo_celdas) hasta el pad destino."""
        origenes = {}
        if solo_celdas:
            for i, j in solo_celdas:
                for c in capas:
                    origenes[(i, j, c)] = (round(i * PASO, 3), round(j * PASO, 3))
        else:
            for p in conectados:
                for i, j in self._celdas_pad(p):
                    for c in capas:
                        origenes[(i, j, c)] = (p[0], p[1])
            for i, j, c in ruta["celdas"]:
                if c in capas:
                    origenes.setdefault((i, j, c), (round(i * PASO, 3), round(j * PASO, 3)))
        destinos = {(i, j, c) for i, j in self._celdas_pad(destino) for c in capas}
        camino = self._astar(red, origenes, destinos, (destino[0], destino[1], min(destino[2], destino[3])), capas)
        if camino is None:
            return False
        nuevos = []
        tramos = self._tramos(camino)
        for n, t in enumerate(tramos):
            pts = [(round(i * PASO, 3), round(j * PASO, 3)) for i, j, _ in t]
            capa = t[0][2]
            if n == 0 and origenes[camino[0]] != pts[0]:
                pts = [origenes[camino[0]]] + pts       # tramo exacto desde el centro del pad de origen
            if n == len(tramos) - 1 and (destino[0], destino[1]) != pts[-1]:
                pts = pts + [(destino[0], destino[1])]  # tramo exacto hasta el centro del pad destino
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    nuevos.append((a, b, capa, ancho))
        for a, b in zip(camino, camino[1:]):
            if a[2] != b[2]:
                ruta["vias"].append((round(a[0] * PASO, 3), round(a[1] * PASO, 3)))
                self._marcar_disco(a[0] * PASO, a[1] * PASO, VIA_DIAM / 2 + CLEARANCE + self.hw, red)
        for sg in nuevos:
            self._marcar_segmento(sg[0], sg[1], sg[2], ancho, red)
        ruta["segs"] += nuevos
        ruta["celdas"] += camino
        return True

    def rutear(self, red, ancho, capas=(0,), guia=None):
        """Une todos los pads de la red (y empalma en su propia pista). Devuelve la ruta o None.

        guia: lista opcional de puntos (x, y) que la pista debe seguir, desde el primer pad de la red hasta el pad
        mas cercano al ultimo punto. Sirve para trazar un "tronco" (por ejemplo VBAT por el borde) y colgar de el
        el resto de los pads.
        """
        pads = [p for p in self.pads if p[5] == red]
        if len(pads) < 2:
            self.rutas[red] = {"segs": [], "vias": [], "celdas": []}
            return self.rutas[red]
        conectados, pendientes = [pads[0]], pads[1:]
        ruta = {"segs": [], "vias": [], "celdas": []}
        if guia:
            fin = min(pendientes, key=lambda p: math.hypot(p[0] - guia[-1][0], p[1] - guia[-1][1]))
            previo = None
            for x, y in list(guia) + [(fin[0], fin[1])]:
                if (x, y) == (fin[0], fin[1]):
                    destino = fin
                else:
                    i, j = int(round(x / PASO)), int(round(y / PASO))
                    destino = (round(i * PASO, 3), round(j * PASO, 3), 0.1, 0.1, 0.1, red)
                ok = self._unir(red, ancho, capas, ruta, conectados, destino,
                                solo_celdas=[previo] if previo else None)
                if not ok:
                    return None
                previo = (int(round(destino[0] / PASO)), int(round(destino[1] / PASO)))
                if destino is fin:
                    break
            conectados.append(fin)
            pendientes.remove(fin)
        while pendientes:
            puntos = [(p[0], p[1]) for p in conectados] + [(i * PASO, j * PASO) for i, j, _ in ruta["celdas"]]
            pendientes.sort(key=lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in puntos))
            destino = pendientes.pop(0)
            if not self._unir(red, ancho, capas, ruta, conectados, destino):
                return None
            conectados.append(destino)
        self.rutas[red] = ruta
        return ruta

    def quitar(self, red):
        self.rutas.pop(red, None)


if __name__ == "__main__":  # autocomprobacion: una pista ajena corta F.Cu; la segunda red debe pasar por B.Cu
    r = Router(12, 12, 0.5)
    r.pad(2, 6, 0.8, 0.8, 0.8, 0)
    r.pad(10, 6, 0.8, 0.8, 0.8, 0)
    r.pad(6, 1.2, 0.6, 0.6, 0.6, 1)
    r.pad(6, 10.8, 0.6, 0.6, 0.6, 1)
    r.preparar(0.3)
    assert r.rutear(1, 0.3, capas=(0,))
    r.congelar()
    assert r.rutear(0, 0.3, capas=(0,)) is None
    r.reiniciar()
    ruta = r.rutear(0, 0.3, capas=(0, 1))
    assert ruta and 1 in {s[2] for s in ruta["segs"]}, ruta  # salta la pista ajena por B.Cu (puente corto con vias)
    print("rutear OK:", len(ruta["segs"]), "tramos,", round(largo(ruta), 2), "mm, vias:", len(ruta["vias"]))
