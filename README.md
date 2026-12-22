# Indicadores de desempeño 2027 · Prestaciones Sociales

Repositorio de consulta de las fichas de indicador 2027 (anexo del Boletín 09) de los 35 OOAD.

**Consulta en línea:** https://gestionsocialcbs.github.io/tc_servicios_ps27/

## Acceso

**Acceso libre (vigente):** la página no pide usuario ni contraseña; cualquier persona consulta las fichas de los 35 OOAD. Los datos se publican sin cifrar.

Para reactivar el inicio de sesión, ejecutar `python3 scripts/cifrar.py` (sin `--libre`) y subir `index.html`. Con el inicio de sesión activo, cada cuenta de OOAD consulta solo las fichas de su OOAD y la cuenta Nacional consulta las de los 35 OOAD.

Con el inicio de sesión activo, los datos de cada OOAD se publican **cifrados** (AES-256-GCM) con una llave que solo se obtiene con la contraseña de ese OOAD (PBKDF2-SHA256, 600 000 iteraciones). La página publicada no contiene contraseñas ni datos legibles. Como el sitio no tiene servidor, la seguridad depende de la fortaleza de las contraseñas: se recomiendan contraseñas de 12 caracteres o más.

## Contenido

| Ruta | Descripción |
|---|---|
| `index.html` | Página de consulta: Fichas por OOAD y Criterios de evaluación (inicio de sesión opcional). No requiere compilación. |
| `img/` | Logotipos institucionales. |
| `scripts/extraer_fichas.py` | Lee los PDF de fichas y genera `datos/<ooad>.json`. |
| `scripts/cifrar.py` | Cifra los datos de cada OOAD con las contraseñas y los inserta en `index.html`. |

Las carpetas `datos/`, `fichas/` y `privado/` son de trabajo local y **nunca se suben** al repositorio (ver `.gitignore`).

## Actualizar datos o contraseñas

Requisitos: Python 3 con `openpyxl` y `cryptography`.

1. Colocar en `privado/`:
   - `usuarios.xlsx` con las columnas CVE_OOAD, DES_OOAD, Usuario y contraseña (incluida la fila Nacional);
   - `drive.json` con el identificador en Google Drive del PDF de cada OOAD: `{"Aguascalientes": "<id>", ...}`.
2. Si cambian las fichas, copiar los PDF en `fichas/` y extraer sus datos:
   `python3 scripts/extraer_fichas.py fichas/*.pdf`
3. Cifrar e insertar en la página: `python3 scripts/cifrar.py --libre` (acceso libre) o `python3 scripts/cifrar.py` (con inicio de sesión)
4. Subir `index.html` a la rama `main`; GitHub Pages actualiza el sitio en uno o dos minutos.

Cada vez que se cambie una contraseña en `usuarios.xlsx` hay que repetir los pasos 3 y 4.
