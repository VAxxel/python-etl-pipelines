"""
Proyecto 2 (Reto Independiente): Pipeline ETL Financiero.
Lee las reglas de negocio en README.md e implementa tu solucion aqui.
Cuando termines, ejecuta:
    python3 etl_reto.py
    python3 verificar_reto.py
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"


def main() -> None:
    # TODO: Implementa aqui tu pipeline ETL completo (Extract, Transform, Load + logging)
    raise NotImplementedError("Implementa el pipeline en etl_reto.py")


if __name__ == "__main__":
    main()
