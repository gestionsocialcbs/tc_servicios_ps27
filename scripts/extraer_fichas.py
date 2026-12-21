"""Extrae de cada PDF de fichas (uno por OOAD) los valores propios del OOAD:
línea basal y metas mensuales por indicador. Escribe datos/<ooad>.json.

Uso:  python3 scripts/extraer_fichas.py fichas/*.pdf
Requiere pdftotext (poppler-utils).
"""
import json, re, subprocess, sys, unicodedata
from pathlib import Path

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
RAIZ = Path(__file__).resolve().parent.parent


def clave(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def numero(s):
    return int(s.replace(",", ""))


def extraer(pdf):
    texto = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                           capture_output=True, text=True, check=True).stdout
    ooad = re.search(r"OOAD\s+([A-ZÁÉÍÓÚÑ][^\n]*?)\s{2,}|OOAD\s+(.+)", texto)
    nombre = (ooad.group(1) or ooad.group(2)).strip()
    indicadores = {}
    # Cada ficha inicia con su número y nombre, p. ej. "1.1 Eficiencia en ..."
    inicios = list(re.finditer(r"^\s*(\d\.\d)\s+[A-ZÁÉÍÓÚ]", texto, re.M))
    for i, m in enumerate(inicios):
        fin = inicios[i + 1].start() if i + 1 < len(inicios) else len(texto)
        bloque = texto[m.start():fin]
        ind = {"puntos": None, "basal": None, "metas": None}
        pt = re.search(r"Valor:\s*([\d.]+)\s*puntos", bloque)
        if pt:
            ind["puntos"] = float(pt.group(1))
        basal = re.search(r"Periodo:\s*\n\s*(?:\d\)\s+)?([\d,]+)\s+2027", bloque)
        if basal:
            ind["basal"] = numero(basal.group(1))
        metas = []
        for mes in MESES:
            mm = re.search(rf"^\s*{mes}\s+([\d,]+)\s", bloque, re.M)
            metas.append(numero(mm.group(1)) if mm else None)
        if all(v is not None for v in metas):
            ind["metas"] = metas
        indicadores[m.group(1)] = ind
    return {"ooad": nombre, "clave": clave(nombre),
            "teatro": "5.3" in indicadores, "indicadores": indicadores}


if __name__ == "__main__":
    salida = RAIZ / "datos"
    salida.mkdir(exist_ok=True)
    for ruta in sys.argv[1:]:
        d = extraer(ruta)
        (salida / f"{d['clave']}.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        total = sum(1 for v in d["indicadores"].values())
        print(f"{d['ooad']}: {total} fichas")
