import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
CSV_PATH = OUTPUT_DIR / "transacciones_consolidadas.csv"
DB_PATH = OUTPUT_DIR / "finanzas.db"
LOG_PATH = OUTPUT_DIR / "etl_reto.log"


def check() -> None:
    errors: list[str] = []

    # 1. Verificar archivos de salida
    for path in (CSV_PATH, DB_PATH, LOG_PATH):
        if not path.exists():
            errors.append(f"Falta el archivo esperado: {path.relative_to(BASE_DIR)}")

    if LOG_PATH.exists() and LOG_PATH.stat().st_size == 0:
        errors.append("output/etl_reto.log existe pero está vacío.")

    if not CSV_PATH.exists():
        _report(errors)
        return

    df = pd.read_csv(CSV_PATH)

    # 2. Verificar columnas requeridas
    required_cols = {
        "tx_id",
        "timestamp",
        "account_id",
        "tx_type",
        "amount",
        "currency",
        "status",
        "branch",
        "amount_usd",
    }
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        errors.append(f"Faltan columnas en el CSV: {sorted(missing_cols)}")
        _report(errors)
        return

    # 3. Verificar filas exactas esperadas
    expected_ids = ["TX101", "TX102", "TX103", "TX201", "TX203"]
    actual_ids = df["tx_id"].tolist()
    if actual_ids != expected_ids:
        errors.append(
            f"tx_id esperados (ordenados): {expected_ids}, pero se obtuvo: {actual_ids}"
        )

    # 4. Verificar reglas de limpieza y calculos
    if (df["status"] != "COMPLETED").any():
        errors.append("Hay filas con status distinto de COMPLETED.")

    if (df["amount"] <= 0).any() or df["amount"].isna().any():
        errors.append("Hay montos nulos o <= 0.")

    if not df["currency"].isin(["USD", "MXN", "EUR"]).all():
        errors.append("La columna currency contiene valores no normalizados.")

    if not set(df["branch"]).issubset({"A", "B"}):
        errors.append("La columna branch debe contener solo 'A' o 'B'.")

    expected_usd = {
        "TX101": 1500.00,
        "TX102": 185.63,
        "TX103": 540.00,
        "TX201": 145.00,
        "TX203": 432.00,
    }
    for _, row in df.iterrows():
        tx_id = row["tx_id"]
        if tx_id in expected_usd:
            actual = round(float(row["amount_usd"]), 2)
            if actual != expected_usd[tx_id]:
                errors.append(
                    f"amount_usd incorrecto para {tx_id}: esperado {expected_usd[tx_id]}, obtenido {actual}"
                )

    # 5. Verificar SQLite
    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as conn:
            tables = pd.read_sql_query(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='transactions';",
                conn,
            )
            if tables.empty:
                errors.append("No existe la tabla 'transactions' en output/finanzas.db.")
            else:
                df_db = pd.read_sql_query("SELECT * FROM transactions;", conn)
                if len(df_db) != len(df):
                    errors.append(
                        f"La tabla 'transactions' tiene {len(df_db)} filas, pero el CSV tiene {len(df)}."
                    )

    _report(errors)


def _report(errors: list[str]) -> None:
    if errors:
        print("❌ Se encontraron errores en tu solución:")
        for err in errors:
            print(f"  - {err}")
        raise SystemExit(1)
    print("✅ ¡Reto completado! Todas las validaciones pasaron correctamente.")


if __name__ == "__main__":
    check()
