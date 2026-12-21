"""Cifra los datos de cada OOAD y los inserta en index.html.

Cada OOAD se cifra con su propia llave (AES-256-GCM). Esa llave se guarda a su
vez cifrada con una llave derivada de la contraseña del OOAD (PBKDF2-SHA256).
La cuenta Nacional recibe las llaves de todos los OOAD. Así, la página pública
no contiene ningún dato legible ni ninguna contraseña: solo quien conoce la
contraseña de un OOAD puede descifrar sus fichas.

Entradas (no se suben al repositorio):
  privado/usuarios.xlsx  columnas CVE_OOAD, DES_OOAD, Usuario, contraseña
  privado/drive.json     {"Nombre OOAD": "id del PDF en Google Drive"}
  datos/<ooad>.json      generados con scripts/extraer_fichas.py

Uso:  python3 scripts/cifrar.py
"""
import base64, hashlib, json, os, re, sys, unicodedata
from pathlib import Path

import openpyxl
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

RAIZ = Path(__file__).resolve().parent.parent
ITERACIONES = 600_000
b64 = lambda b: base64.b64encode(b).decode()


def clave(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def cifrar(llave, datos):
    iv = os.urandom(12)
    return {"iv": b64(iv), "c": b64(AESGCM(llave).encrypt(iv, datos, None))}


def id_cuenta(usuario):
    return hashlib.sha256(("ind27:" + usuario.strip().lower()).encode()).hexdigest()


# Datos de cada OOAD, con el identificador de su PDF en Drive
drive = json.loads((RAIZ / "privado" / "drive.json").read_text(encoding="utf-8"))
datos = {}
for ruta in sorted((RAIZ / "datos").glob("*.json")):
    d = json.loads(ruta.read_text(encoding="utf-8"))
    d["drive"] = drive.get(d["ooad"])
    datos[d["clave"]] = d

llaves = {k: os.urandom(32) for k in datos}
bloque_datos = {k: cifrar(llaves[k], json.dumps(d, ensure_ascii=False).encode()) for k, d in datos.items()}

# Cuentas
hoja = openpyxl.load_workbook(RAIZ / "privado" / "usuarios.xlsx", read_only=True).worksheets[0]
cuentas, sin_datos = {}, []
for fila in list(hoja.iter_rows(values_only=True))[1:]:
    if not fila or fila[1] is None or fila[2] is None or fila[3] is None:
        continue
    nombre, usuario, contrasena = str(fila[1]).strip(), str(fila[2]), str(fila[3])
    nacional = clave(nombre) == "nacional"
    permitidas = list(datos) if nacional else [clave(nombre)]
    if not nacional and clave(nombre) not in datos:
        sin_datos.append(nombre)
        continue
    sal = os.urandom(16)
    llave_cuenta = hashlib.pbkdf2_hmac("sha256", contrasena.encode(), sal, ITERACIONES, 32)
    contenido = {"nombre": nombre, "nacional": nacional, "llaves": {k: b64(llaves[k]) for k in permitidas}}
    cuentas[id_cuenta(usuario)] = {"sal": b64(sal), **cifrar(llave_cuenta, json.dumps(contenido, ensure_ascii=False).encode())}

assert not sin_datos, f"Cuentas sin datos de OOAD: {sin_datos}"
carga = json.dumps({"v": 1, "it": ITERACIONES, "cuentas": cuentas, "datos": bloque_datos}, separators=(",", ":"))

html = (RAIZ / "index.html").read_text(encoding="utf-8")
html, n = re.subn(r'(<script id="acceso" type="application/json">).*?(</script>)',
                  lambda m: m.group(1) + carga + m.group(2), html, count=1, flags=re.S)
assert n == 1, "No se encontró el bloque de acceso en index.html"
# --libre: quita el inicio de sesión publicando los datos sin cifrar; sin la opción, el bloque queda vacío.
LIBRE = "--libre" in sys.argv
libre = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") if LIBRE else ""
html, n = re.subn(r'(<script id="libre" type="application/json">).*?(</script>)',
                  lambda m: m.group(1) + libre + m.group(2), html, count=1, flags=re.S)
assert n == 1, "No se encontró el bloque libre en index.html"
(RAIZ / "index.html").write_text(html, encoding="utf-8")
print(f"index.html actualizado: {len(bloque_datos)} OOAD cifrados y {len(cuentas)} cuentas de acceso.")
print("Acceso libre: sin inicio de sesión, se ven todos los OOAD." if LIBRE else "Inicio de sesión activo.")
