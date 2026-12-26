# instagram-unfollowers

Script en Python que compara tus seguidores con las cuentas que sigues y te muestra:

- 🔻 Quién no te sigue de vuelta
- 🔺 A quién no sigues de vuelta

Usa **solo el export oficial de Instagram**. No inicia sesión, no usa scraping y no necesita credenciales, así que no arriesga tu cuenta.

## Requisitos

- Python 3.8 o superior
- Sin dependencias externas (solo la biblioteca estándar)

## Cómo usarlo

1. Descarga tus datos desde Instagram:
   **Configuración → Centro de cuentas → Tu información y permisos → Descargar tu información**
   - Elige formato **JSON**
   - En el rango de fechas, elige **todo el período disponible**. Con un rango corto faltarían seguidores antiguos y aparecerían como si no te siguieran
   - Selecciona solo *Seguidores y seguidos*
2. Del archivo descargado, copia la carpeta `followers_and_following` a la misma carpeta que `main.py`. Solo hacen falta `followers_*.json` y `following.json`; puedes borrar el resto.
3. Ejecuta:

   ```bash
   python3 main.py
   ```

## Ejemplo de salida

```
Sigues a 210 cuentas.
Te siguen 90 cuentas.

🔻 No te siguen de vuelta (135):
  - usuario_ejemplo1
  - usuario_ejemplo2

🔺 Te siguen pero no los sigues (15):
  - usuario_ejemplo3
```

Si el export falta, está dañado, viene vacío o cambió de formato, muestra un error y no entrega listas, para no dar resultados falsos.

## Pruebas

```bash
python3 -m unittest discover -s instagram-unfollowers -p 'test_*.py'
```

## Privacidad

Los archivos `followers_*.json` y `following.json` contienen nombres de usuario de otras personas. Están incluidos en el `.gitignore` para que no se suban por accidente.

## Cómo funciona

- Lee todos los `followers_*.json` y `following.json` dentro de `followers_and_following/`, extrayendo los usernames (en orden: `title` → `value` → final de la ruta de `href`).
- Los guarda en `set` de Python.
- Calcula las diferencias con operaciones de conjuntos: `following - followers` y `followers - following`.
