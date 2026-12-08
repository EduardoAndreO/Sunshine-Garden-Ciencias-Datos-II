"""Inserta dashboard/datos.json dentro de dashboard/plantilla.html → dashboard/index.html.

El resultado es un único archivo HTML que funciona sin servidor (doble clic) y se puede
publicar en GitHub Pages, Vercel o cualquier hosting estático.
"""
from pathlib import Path


def construir(base: Path = Path("dashboard")) -> Path:
    datos = (base / "datos.json").read_text(encoding="utf-8").replace("</", "<\\/")
    html = (base / "plantilla.html").read_text(encoding="utf-8").replace("__DATOS__", datos)
    salida = base / "index.html"
    salida.write_text(html, encoding="utf-8")
    return salida


if __name__ == "__main__":
    print("Dashboard →", construir())
