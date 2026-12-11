"""Lector/escritor minimo de S-expressions de KiCad (sin dependencias).

    from sexp import loads, dumps, Str, find, find_all
    arbol = loads(open("x.kicad_sym", encoding="utf-8").read())
    open("y.kicad_sch", "w", encoding="utf-8").write(dumps(arbol))

Un nodo es una lista cuyo primer elemento es el nombre (str). Los textos entre comillas se conservan como `Str`
para volver a escribirlos entre comillas. Los numeros se dejan como texto tal cual venian (no se reformatean).
"""
import re

_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


class Str(str):
    """Texto que iba entre comillas en el archivo original."""


def loads(texto):
    pila = [[]]
    for m in _TOKEN.finditer(texto):
        abre, cierra, cadena, atomo = m.groups()
        if abre:
            pila.append([])
        elif cierra:
            nodo = pila.pop()
            pila[-1].append(nodo)
        elif cadena is not None:
            pila[-1].append(Str(cadena.replace('\\"', '"').replace("\\\\", "\\")))
        elif atomo is not None:
            pila[-1].append(atomo)
    raiz = pila[0]
    return raiz[0] if len(raiz) == 1 else raiz


def _atomo(x):
    if isinstance(x, Str):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(x, float):
        return f"{x:.6f}".rstrip("0").rstrip(".") or "0"
    return str(x)


def dumps(nodo, nivel=0):
    """Una lista por linea con tabulacion, como escribe KiCad. Listas sin sublistas van en una sola linea."""
    if not isinstance(nodo, list):
        return _atomo(nodo)
    if not any(isinstance(h, list) for h in nodo):
        return "(" + " ".join(_atomo(h) for h in nodo) + ")"
    sangria = "\t" * (nivel + 1)
    partes, linea = [], []
    for h in nodo:
        if isinstance(h, list):
            if linea:
                partes.append(" ".join(linea))
                linea = []
            partes.append(sangria + dumps(h, nivel + 1))
        else:
            linea.append(_atomo(h))
    cabeza = "(" + (partes.pop(0) if partes and not partes[0].startswith(sangria) else "")
    if linea:
        partes.append(sangria + " ".join(linea))
    return cabeza + "\n" + "\n".join(partes) + "\n" + "\t" * nivel + ")"


def find(nodo, nombre):
    """Primer hijo directo cuyo nombre es `nombre`, o None."""
    for h in nodo:
        if isinstance(h, list) and h and h[0] == nombre:
            return h
    return None


def find_all(nodo, nombre):
    return [h for h in nodo if isinstance(h, list) and h and h[0] == nombre]


if __name__ == "__main__":  # autocomprobacion
    t = loads('(a (b "x y" 1.5) (c) z "q\\"r")')
    assert t[0] == "a" and find(t, "b")[1] == "x y" and isinstance(find(t, "b")[1], Str)
    assert loads(dumps(t)) == t
    assert '"q\\"r"' in dumps(t)
    print("sexp OK")
