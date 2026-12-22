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
        ind = {"puntos": None, "basal": None, "metas": None, "rangos": None}
        pt = re.search(r"Valor:\s*([\d.]+)\s*puntos", bloque)
        if pt:
            ind["puntos"] = float(pt.group(1))
        if True:
            # Formato 2027 v2: los puntos aparecen bajo el semáforo; el de Verde es el valor total y prevalece
            sem = re.search(r"^(.*\bVerde\b.*\bRojo\b.*)\n(?:.*\n){0,3}?(.*\bpuntos\b.*)$", bloque, re.M)
            if sem:
                colores = re.findall(r"Morado|Verde|Amarillo|Rojo", sem.group(1))
                valores = re.split(r"\s{3,}", sem.group(2).strip())
                if "Verde" in colores and len(valores) == len(colores):
                    ind["puntos"] = float(re.match(r"[\d.]+", valores[colores.index("Verde")]).group())
                    # Puntos de cada color tal como los publica la ficha, p. ej. {"amarillo": "3 a 3.999"}
                    ind["rangos"] = {c.lower(): re.sub(r"\s*puntos?$", "", v).strip()
                                     for c, v in zip(colores, valores)}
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
        previo = salida / f"{d['clave']}.json"
        if previo.exists():
            # Si una ficha no trae sus puntos, se conserva el valor de la versión anterior
            ant = json.loads(previo.read_text(encoding="utf-8"))["indicadores"]
            for i, ind in d["indicadores"].items():
                if ind["puntos"] is None and ant.get(i, {}).get("puntos") is not None:
                    ind["puntos"] = ant[i]["puntos"]
                    print(f"{d['ooad']} {i}: la ficha no trae puntos; se conserva {ind['puntos']}")
        (salida / f"{d['clave']}.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        total = sum(1 for v in d["indicadores"].values())
        print(f"{d['ooad']}: {total} fichas")
