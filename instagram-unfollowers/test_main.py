import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from main import ejecutar, extraer_username  # noqa: E402


def seguidor(nombre):
    return {"title": "", "string_list_data": [{"href": f"https://www.instagram.com/{nombre}", "value": nombre}]}


def seguido(nombre):
    return {"title": nombre, "string_list_data": [{"href": f"https://www.instagram.com/_u/{nombre}"}]}


class TestUnfollowers(unittest.TestCase):
    def correr(self, **archivos):
        """Crea un export con los archivos dados (texto o JSON) y devuelve (código, salida, errores)."""
        with tempfile.TemporaryDirectory() as tmp:
            for nombre, contenido in archivos.items():
                texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
                (Path(tmp) / f"{nombre}.json").write_text(texto, encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                codigo = ejecutar(Path(tmp))
            return codigo, out.getvalue(), err.getvalue()

    def test_compara_y_une_varios_archivos_de_seguidores(self):
        codigo, out, err = self.correr(
            followers_1=[seguidor("ana")],
            followers_2=[seguidor("beto"), seguidor("caro")],
            following={"relationships_following": [seguido("ana"), seguido("beto"), seguido("dani")]},
        )
        self.assertEqual((codigo, err), (0, ""))
        self.assertIn("No te siguen de vuelta (1):\n  - dani\n", out)
        self.assertIn("Te siguen pero no los sigues (1):\n  - caro\n", out)

    def test_export_incompleto_o_desconocido_nunca_entrega_listas(self):
        bien_f, bien_g = [seguidor("ana")], {"relationships_following": [seguido("ana")]}
        casos = {
            "clave cambiada": {"followers_1": bien_f, "following": {"otra": [seguido("ana")]}},
            "seguidores vacío": {"followers_1": [], "following": bien_g},
            "seguidos vacío": {"followers_1": bien_f, "following": {"relationships_following": []}},
            "seguidores en dict": {"followers_1": {"otra": bien_f}, "following": bien_g},
            "json cortado": {"followers_1": bien_f, "following": '{"relationships_following": [{"ti'},
            "falta following": {"followers_1": bien_f},
            "faltan seguidores": {"following": bien_g},
        }
        for nombre, archivos in casos.items():
            with self.subTest(nombre):
                codigo, out, err = self.correr(**archivos)
                self.assertEqual((codigo, out), (1, ""))
                self.assertTrue(err.startswith("Error: "), err)

    def test_entrada_ilegible_avisa_y_sigue(self):
        codigo, out, err = self.correr(
            followers_1=[seguidor("ana"), {"title": "", "string_list_data": None}],
            following={"relationships_following": [seguido("ana")]},
        )
        self.assertEqual(codigo, 0)
        self.assertIn("Te siguen 1 cuentas", out)
        self.assertIn("Aviso: 1 entradas sin nombre de usuario en followers_1.json", err)

    def test_enlace_con_parametros(self):
        for href in ("https://www.instagram.com/ana?x=1", "https://www.instagram.com/_u/ana/?x=1#y"):
            self.assertEqual(extraer_username({"title": "", "string_list_data": [{"href": href}]}), "ana")


if __name__ == "__main__":
    unittest.main()
