# AGENTS.md — mini-tools

Colección de scripts utilitarios independientes en Python.

## Stack y Estructura

- **Stack:** Python 3.8+ (exclusivamente biblioteca estándar, sin dependencias externas).
- **Estructura:**
  - `bugreport-analyzer/`: `main.py`, `discovery.py`, `dumpstate_parser.py`, `history.py`, `html_report.py`, `test_analyzer.py`, `README.md`.
  - `instagram-unfollowers/`: `main.py`, `test_main.py`, `README.md`.
  - `README.md`: índice general del repositorio.

## Comandos

- **Instalación:** no requiere dependencias externas (`Python 3.8+`).
- **Ejecución:**
  - `python3 bugreport-analyzer/main.py` (admite `--date`, `--all`, `--diff`, `--adb`)
  - `python3 instagram-unfollowers/main.py`
- **Tests** (uno por herramienta):
  - `python3 -m unittest discover -s bugreport-analyzer -p 'test_*.py' -v`
  - `python3 -m unittest discover -s instagram-unfollowers -p 'test_*.py' -v`
- **Linter:** sin linter configurado en el repositorio.
- **CI:** `.github/workflows/verify.yml` corre las pruebas en cada push a `main` y en cada pull request.

## Reglas de bugreport-analyzer

- Un dato ausente es `None` y se muestra como «N/D» o «Sin datos», nunca como «bien» ni como «no».
- Al cambiar cómo se calcula una métrica guardada, subir `SCHEMA_VERSION` en `history.py`.
- Todo texto libre del dumpstate pasa por `sanitizar_texto` antes de guardarse, y por `_esc` en el HTML.
- `report/` contiene datos personales: nunca se sube, y las pruebas usan solo datos ficticios.
- El informe HTML se revisa en 390 px y en escritorio antes de darlo por terminado.

## Protocolo Multi-Agente (Hilo Conductor)

- Antes de empezar cualquier tarea, lee `PLAN.md` y `HANDOFF.md` (si existen) junto con `git status` para conocer el estado actual.
- `AGENTS.md` es la fuente única de verdad de arquitectura y convenciones; `CLAUDE.md` debe mantenerse como enlace simbólico a `AGENTS.md`.
- No modifiques archivos fuera del alcance del hito activo sin confirmarlo primero.
- Al finalizar tu turno o antes de detenerte por límite de cuota, actualiza `HANDOFF.md` con: (1) qué completaste, (2) qué archivos modificaste y (3) cuál es el siguiente paso exacto, dejando un `git commit` limpio si el código compila y pasa los tests.
