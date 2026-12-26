import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


CARPETA_EXPORT = Path(__file__).resolve().parent / "followers_and_following"


class ExportInvalido(ValueError):
    """El export falta, está dañado o no tiene la estructura esperada."""


def extraer_username(item):
    """
    Obtiene el username de un elemento del JSON de Instagram.
    Prueba en orden: title -> value -> href.
    - following.json trae el nombre en 'title' y solo 'href' en string_list_data.
    - followers_X.json trae 'title' vacío y el nombre en 'value'.
    """
    username = (item.get("title") or "").strip()
    if username:
        return username

    for entrada in item.get("string_list_data") or []:
        if not isinstance(entrada, dict):
            continue

        username = entrada.get("value")
        if not username:
            username = urlsplit(entrada.get("href") or "").path.rstrip("/").split("/")[-1]

        if username:
            return username

    return ""


def cargar_usernames(ruta_archivo, clave_relacion=None):
    """Carga los usernames desde un archivo JSON exportado por Instagram."""
    ruta_archivo = Path(ruta_archivo)
    if not ruta_archivo.exists():
        raise ExportInvalido(f"No se encontró el archivo: {ruta_archivo}")

    try:
        datos = json.loads(ruta_archivo.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ExportInvalido(f"{ruta_archivo.name} está dañado o incompleto ({exc}).") from exc

    if clave_relacion and isinstance(datos, dict):
        datos = datos.get(clave_relacion)

    # Seguir con una lista vacía daría resultados falsos («nadie te sigue»)
    if not isinstance(datos, list):
        raise ExportInvalido(
            f"No reconozco la estructura de {ruta_archivo.name}. Puede que Instagram haya cambiado el formato."
        )

    nombres = [extraer_username(item) if isinstance(item, dict) else "" for item in datos]
    if "" in nombres:
        print(
            f"Aviso: {nombres.count('')} entradas sin nombre de usuario en {ruta_archivo.name}.",
            file=sys.stderr,
        )
    return set(nombres) - {""}


def cargar_followers(carpeta):
    """Une followers_1.json, followers_2.json, etc. (Instagram divide archivos grandes)."""
    archivos = sorted(carpeta.glob("followers_*.json"))
    if not archivos:
        raise ExportInvalido(f"No encontré archivos followers_*.json en: {carpeta}")

    followers = set()
    for archivo in archivos:
        followers |= cargar_usernames(archivo)
    return followers


def main(carpeta=CARPETA_EXPORT):
    if not carpeta.exists():
        raise ExportInvalido(f"No existe la carpeta: {carpeta}")

    followers = cargar_followers(carpeta)
    following = cargar_usernames(
        carpeta / "following.json", clave_relacion="relationships_following"
    )

    for nombre, usuarios in (("seguidores", followers), ("cuentas que sigues", following)):
        if not usuarios:
            raise ExportInvalido(f"El export no trae {nombre}. Descárgalo de nuevo, sin limitar las fechas.")

    no_te_siguen = following - followers
    no_sigues = followers - following

    print(f"Sigues a {len(following)} cuentas.")
    print(f"Te siguen {len(followers)} cuentas.\n")

    print(f"🔻 No te siguen de vuelta ({len(no_te_siguen)}):")
    for user in sorted(no_te_siguen):
        print(f"  - {user}")

    print(f"\n🔺 Te siguen pero no los sigues ({len(no_sigues)}):")
    for user in sorted(no_sigues):
        print(f"  - {user}")


def ejecutar(carpeta=CARPETA_EXPORT):
    """Punto de entrada: muestra los errores esperables en una línea, sin traza de Python."""
    try:
        main(carpeta)
    except (ExportInvalido, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(ejecutar())
