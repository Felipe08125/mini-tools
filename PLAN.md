# PLAN.md — mini-tools

Las reglas y convenciones viven en `AGENTS.md`; el estado de la última sesión, en `HANDOFF.md` (solo local).

## Hito 1 — Auditoría de bugreport-analyzer (2026-12-26)

- [x] Falta de datos separada de «bien» (secciones, veredicto, HTML y consola).
- [x] Knox alterado como hallazgo crítico.
- [x] Tolerancia a informes cortados y rechazo de archivos inválidos con un mensaje claro.
- [x] Conteos corregidos: fin de throttling y ANR duplicados.
- [x] `--adb` no pierde ni sobrescribe capturas; `--diff` no pisa el informe principal.
- [x] Resúmenes de versiones anteriores regenerados según `SCHEMA_VERSION`.
- [x] Informe HTML legible en 390 px, con foco visible y botones con estado accesible.
- [x] Compatible de verdad con Python 3.8 y 3.9 (`parser.py` chocaba con un módulo interno de Python).
- [x] Apagados por batería agotada: restan puntos solo durante 30 días.
- [x] CI con las pruebas.

## Hito 2 — Auditoría de instagram-unfollowers (2026-12-26)

- [x] Un export vacío, dañado o con otra estructura se rechaza en vez de dar listas falsas.
- [x] Errores en una línea y aviso de entradas sin nombre de usuario.
- [x] Enlaces con parámetros leídos correctamente.
- [x] Pruebas, incluidas en la CI, y rango de fechas explicado en el README.

## Pendiente de decidir

- [ ] Dividir `analizar_dumpstate` (unas 1.300 líneas) en un manejador por sección. Conviene hacerlo cuando se
  agregue la próxima sección, comparando la salida con informes reales antes y después.
- [ ] Limitar por fecha los reinicios por fallo: hoy cuenta todo el historial del teléfono.
