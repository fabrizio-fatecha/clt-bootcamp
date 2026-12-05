#!/usr/bin/env python3
"""Genera la carpeta k8s/ (manifiestos planos) a partir del chart de Helm con values-prod.yaml.

La carpeta k8s/ no es una segunda configuración: es el mismo chart ya renderizado, para poder
leerlo o aplicarlo con kubectl sin Helm. Si el chart cambia, se vuelve a generar:

    python3 scripts/generar-k8s.py

Con --verificar no escribe nada: sale con código 1 si k8s/ no coincide con el chart (lo usa el CI).
Requiere helm en el PATH.
"""
import argparse
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CHART = RAIZ / "helm" / "products-cqrs"
SALIDA = RAIZ / "k8s"
ENCABEZADO = (
    "# Generado por scripts/generar-k8s.py a partir de helm/products-cqrs con values-prod.yaml.\n"
    "# No editar a mano: se cambia el chart y se vuelve a generar.\n"
)


def renderizar() -> dict[str, str]:
    salida = subprocess.run(
        ["helm", "template", "products-cqrs", str(CHART), "-f", str(CHART / "values-prod.yaml")],
        check=True, capture_output=True, text=True,
    ).stdout

    archivos = {}
    for documento in salida.split("\n---\n"):
        documento = "\n".join(linea for linea in documento.splitlines() if linea.strip() != "---").strip()
        if not documento:
            continue
        origen = re.search(r"^# Source: products-cqrs/templates/(.+)$", documento, re.M)
        if not origen:
            sys.exit("ERROR: un documento renderizado no indica su origen (# Source:)")
        cuerpo = re.sub(r"^# Source: .*\n", "", documento, count=1, flags=re.M)
        archivos[origen.group(1)] = f"{ENCABEZADO}{cuerpo}\n"
    return archivos


def existentes() -> dict[str, str]:
    return {archivo.name: archivo.read_text(encoding="utf-8") for archivo in sorted(SALIDA.glob("*.yaml"))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--verificar", action="store_true", help="solo comprueba que k8s/ esté al día")
    argumentos = parser.parse_args()

    esperados = renderizar()

    if argumentos.verificar:
        actuales = existentes()
        errores = [f"Falta k8s/{nombre}" for nombre in sorted(esperados.keys() - actuales.keys())]
        errores += [f"Sobra k8s/{nombre} (el chart ya no lo genera)" for nombre in sorted(actuales.keys() - esperados.keys())]
        errores += [f"k8s/{nombre} no coincide con el chart" for nombre in sorted(esperados.keys() & actuales.keys()) if esperados[nombre] != actuales[nombre]]
        if errores:
            print("\n".join(errores), file=sys.stderr)
            print("Solución: python3 scripts/generar-k8s.py", file=sys.stderr)
            return 1
        print(f"OK: k8s/ coincide con el chart ({len(esperados)} manifiestos).")
        return 0

    SALIDA.mkdir(exist_ok=True)
    for archivo in SALIDA.glob("*.yaml"):
        archivo.unlink()
    for nombre, contenido in esperados.items():
        (SALIDA / nombre).write_text(contenido, encoding="utf-8")
    print(f"Generados {len(esperados)} manifiestos en k8s/: {', '.join(sorted(esperados))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
