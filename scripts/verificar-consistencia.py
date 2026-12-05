#!/usr/bin/env python3
"""Comprueba que el repositorio describe un único entorno.

1. La versión de la imagen es la misma en Chart.yaml (appVersion), values.yaml (api.image.tag)
   y docker-compose.yaml. Con --version también debe coincidir con la que se quiere publicar.
2. Los manifiestos que renderiza el chart con values-dev.yaml y con values-prod.yaml son
   idénticos, salvo el host del Ingress (y el Secret, que en prod se crea a mano).

Requiere helm en el PATH. Sale con código 1 si algo no coincide.
"""
import argparse
import difflib
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CHART = RAIZ / "helm" / "products-cqrs"
IMAGEN = "fabriziogiovannifatechavera/bootcamp-clt-api"

# Líneas que pueden diferir entre dev y prod.
DIFERENCIAS_PERMITIDAS = [re.compile(r"^\s*- host: ")]


def buscar(patron: str, archivo: pathlib.Path, flags: int = 0) -> str:
    coincidencia = re.search(patron, archivo.read_text(encoding="utf-8"), flags)
    if not coincidencia:
        sys.exit(f"ERROR: no se encontró la versión en {archivo.relative_to(RAIZ)}")
    return coincidencia.group(1)


def versiones() -> dict[str, str]:
    return {
        "helm/products-cqrs/Chart.yaml (appVersion)": buscar(r'^appVersion:\s*"?([^"\s]+)"?', CHART / "Chart.yaml", re.M),
        "helm/products-cqrs/values.yaml (api.image.tag)": buscar(
            r'^api:\n  image:\n    repository: .*\n    tag: "?([^"\s]+)"?', CHART / "values.yaml", re.M
        ),
        "docker-compose.yaml (imagen de api)": buscar(rf"image: {re.escape(IMAGEN)}:(\S+)", RAIZ / "docker-compose.yaml"),
    }


def renderizar(values: str) -> dict[str, str]:
    salida = subprocess.run(
        ["helm", "template", "products-cqrs", str(CHART), "-f", str(CHART / values)],
        check=True, capture_output=True, text=True,
    ).stdout
    documentos = {}
    for documento in salida.split("\n---\n"):
        # Se quitan los separadores que quedan sueltos en el primer y el último documento.
        documento = "\n".join(linea for linea in documento.splitlines() if linea.strip() != "---").strip()
        if not documento or "\nkind: Secret\n" in documento:
            continue
        origen = re.search(r"^# Source: (.+)$", documento, re.M)
        documentos[origen.group(1) if origen else documento[:40]] = documento
    return documentos


def verificar_versiones(esperada: str | None) -> list[str]:
    errores = []
    encontradas = versiones()
    if len(set(encontradas.values())) > 1:
        errores.append("La versión de la imagen no es la misma en todos los archivos:")
        errores += [f"  - {archivo}: {version}" for archivo, version in encontradas.items()]
    if esperada:
        errores += [
            f"{archivo} tiene la versión {version} y se quiere publicar {esperada}. "
            "Hay que actualizarla en un commit antes de crear el tag."
            for archivo, version in encontradas.items()
            if version != esperada
        ]
    return errores


def verificar_paridad() -> list[str]:
    dev, prod = renderizar("values-dev.yaml"), renderizar("values-prod.yaml")
    errores = []
    if dev.keys() != prod.keys():
        errores.append(f"Dev y prod no renderizan los mismos recursos: {sorted(dev.keys() ^ prod.keys())}")
    for origen in sorted(dev.keys() & prod.keys()):
        cambios = [
            linea for linea in difflib.unified_diff(dev[origen].splitlines(), prod[origen].splitlines(), lineterm="", n=0)
            if linea[:1] in "+-" and not linea.startswith(("+++", "---"))
        ]
        prohibidos = [c for c in cambios if not any(p.match(c[1:]) for p in DIFERENCIAS_PERMITIDAS)]
        if prohibidos:
            errores.append(f"{origen} difiere entre dev y prod (solo puede cambiar el host del Ingress):")
            errores += [f"  {c}" for c in prohibidos]
    return errores


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", help="versión que se quiere publicar, sin la v (ej. 1.1.0)")
    argumentos = parser.parse_args()

    errores = verificar_versiones(argumentos.version) + verificar_paridad()

    if errores:
        print("\n".join(errores), file=sys.stderr)
        return 1

    print(f"OK: versión {next(iter(versiones().values()))} en todos los archivos y dev == prod (salvo el host).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
