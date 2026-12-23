"""
Pipeline ETL de Ventas E-Commerce (Proyecto 1).

Extrae datos heterogéneos desde CSV, JSON Lines y XML, los limpia y estandariza
con pandas, los enriquece con costos de catálogo en USD y carga los resultados en
archivos CSV y una base de datos SQLite, dejando trazabilidad en log.
"""

import logging
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

# Rutas base resueltas dinámicamente con pathlib para portabilidad entre OS
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

# Tasas de conversión hacia dólar estadounidense (USD)
EXCHANGE_RATES = {
    "USD": 1.0,
    "MXN": 0.058,
    "EUR": 1.08,
}


def setup_logging() -> logging.Logger:
    """
    Configura el sistema de logging dual (archivo + consola).

    - Crea la carpeta `output/` si no existe (`parents=True, exist_ok=True`).
    - Registra eventos de nivel INFO o superior con timestamp, nivel y mensaje.
    - Escribe simultáneamente en `output/etl.log` (UTF-8) y en stdout.

    Returns:
        logging.Logger: Instancia configurada para el pipeline.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    log_path = OUTPUT_DIR / "etl.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger("etl_ecommerce")


# ---------------------------------------------------------------------------
# 1. EXTRACT (Extracción de múltiples fuentes)
# ---------------------------------------------------------------------------

def extract_csv(file_path: Path) -> pd.DataFrame:
    """
    Lee el archivo CSV de ventas en tienda física.

    Args:
        file_path (Path): Ruta al archivo `ventas_tienda.csv`.

    Returns:
        pd.DataFrame: Datos crudos de ventas en tienda.
    """
    dataframe_csv = pd.read_csv(file_path)
    return dataframe_csv


def extract_json(file_path: Path) -> pd.DataFrame:
    """
    Lee el archivo JSON Lines de ventas online y normaliza su estructura.

    Reglas aplicadas:
    - `lines=True`: indica que el archivo tiene un objeto JSON independiente
      por cada línea (formato NDJSON/JSON Lines) en lugar de una lista única.
    - `.apply(lambda c: c["id"])`: extrae la llave `'id'` del diccionario anidado
      `'customer'` hacia una columna plana `'customer_id'`.
    - `.drop(columns=["customer"])`: descarta el objeto anidado original.
    - Agrega `'channel' = "online"` para homologar el esquema con el CSV de tienda.

    Args:
        file_path (Path): Ruta al archivo `ventas_online.json`.

    Returns:
        pd.DataFrame: Datos de ventas online con esquema homologado.
    """
    dataframe_json = pd.read_json(file_path, lines=True)
    dataframe_json["customer_id"] = dataframe_json["customer"].apply(lambda c: c["id"])
    dataframe_json = dataframe_json.drop(columns=["customer"])
    dataframe_json["channel"] = "online"
    return dataframe_json


def extract_xml(file_path: Path) -> pd.DataFrame:
    """
    Parsea el catálogo de productos desde XML hacia un DataFrame.

    Buenas prácticas aplicadas:
    - Usa `xml.etree.ElementTree` para recorrer cada nodo `<product>`.
    - Acumula diccionarios en una lista `rows` y construye el DataFrame una sola
      vez al final (evita el costo cuadrático de `pd.concat` dentro de un bucle).
    - Convierte `<unit_cost_usd>` explícitamente a `float`.

    Args:
        file_path (Path): Ruta al archivo `catalogo_productos.xml`.

    Returns:
        pd.DataFrame: Catálogo con columnas `product_id`, `product_name`,
        `category` y `unit_cost_usd`.
    """
    tree = ET.parse(file_path)
    root = tree.getroot()
    rows = []

    for product in root:
        rows.append(
            {
                "product_id": product.find("product_id").text,
                "product_name": product.find("name").text,
                "category": product.find("category").text,
                "unit_cost_usd": float(product.find("unit_cost_usd").text),
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 2. TRANSFORM (Limpieza, estandarización y enriquecimiento)
# ---------------------------------------------------------------------------

def transform(
    df_store: pd.DataFrame,
    df_online: pd.DataFrame,
    df_catalog: pd.DataFrame,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Combina las fuentes de ventas, aplica reglas de calidad y calcula métricas en USD.

    Reglas y parámetros aplicados paso a paso:
    1. Unión (`pd.concat(..., ignore_index=True)`):
       Apila tienda y online reiniciando el índice para evitar índices repetidos.
    2. Deduplicación (`.drop_duplicates(subset=["order_id"])`):
       Conserva la primera aparición de cada `order_id` y descarta duplicados.
    3. Limpieza de texto y conversión numérica:
       - `.astype(str)` homogeniza tipos mixtos (floats del JSON + strings del CSV).
       - `.str.replace("$", "", regex=False)` y `.str.replace(",", "", regex=False)`:
         eliminan símbolos monetarios y separadores de miles de forma literal
         (`regex=False` evita interpretar `$` como fin de línea en regex).
       - `pd.to_numeric(..., errors="coerce")`: convierte valores inválidos como
         `"N/A"` en `NaN` en lugar de lanzar excepción.
    4. Filtrado de calidad:
       - `.dropna(subset=["quantity", "unit_price"])`: descarta filas sin cantidad o precio.
       - `df[df["quantity"] > 0]`: elimina devoluciones o registros negativos inválidos.
       - `.astype(int)`: convierte `quantity` a entero una vez libre de nulos.
    5. Estandarización de fechas (`pd.to_datetime(..., format="mixed", dayfirst=True)`):
       Permite parsear formatos heterogéneos (`YYYY-MM-DD`, `DD/MM/YYYY`, etc.)
       priorizando día/mes cuando hay ambigüedad.
    6. Conversión monetaria (`.map(EXCHANGE_RATES)`):
       Traduce cada moneda a su factor en USD y redondea a 2 decimales.
    7. Enriquecimiento (`df.merge(..., on="product_id", how="left")`):
       Equivalente a un `LEFT JOIN` en SQL para traer `product_name`, `category`
       y `unit_cost_usd`, y calcular `total_usd` y `profit_usd` a 2 decimales.
    8. Ordenamiento (`.sort_values(...).reset_index(drop=True)`):
       Ordena cronológicamente por `date` y `order_id`, y renumera el índice
       descartando el índice anterior (`drop=True`).

    Args:
        df_store (pd.DataFrame): Ventas en tienda física.
        df_online (pd.DataFrame): Ventas en canal online.
        df_catalog (pd.DataFrame): Catálogo de productos con costo unitario.
        logger (logging.Logger): Logger para registrar métricas de descarte.

    Returns:
        pd.DataFrame: Tabla limpia, validada y enriquecida lista para carga.
    """
    # Paso 1: Unificar ventas de tienda y online
    df = pd.concat([df_store, df_online], ignore_index=True)
    total_inicial = len(df)

    # Paso 2: Eliminar órdenes duplicadas por ID
    df = df.drop_duplicates(subset=["order_id"])
    logger.info("Duplicados eliminados: %d", total_inicial - len(df))

    # Paso 3: Limpiar caracteres monetarios y convertir a numérico
    df["unit_price"] = (
        df["unit_price"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
    )
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")

    # Paso 4: Filtrar nulos, cantidades <= 0 y tipar quantity como entero
    df = df.dropna(subset=["quantity", "unit_price"])
    df = df[df["quantity"] > 0]
    df["quantity"] = df["quantity"].astype(int)
    logger.info("Filas descartadas totales: %d", total_inicial - len(df))

    # Paso 5: Normalizar fechas con formatos mixtos
    df["date"] = pd.to_datetime(df["date"], format="mixed", dayfirst=True)

    # Paso 6: Calcular precio unitario equivalente en USD
    df["unit_price_usd"] = round(df["unit_price"] * df["currency"].map(EXCHANGE_RATES), 2)

    # Paso 7: Cruzar con catálogo (LEFT JOIN) y calcular ingresos y ganancia
    df = df.merge(df_catalog, on="product_id", how="left")
    df["total_usd"] = round(df["quantity"] * df["unit_price_usd"], 2)
    df["profit_usd"] = round(df["total_usd"] - (df["quantity"] * df["unit_cost_usd"]), 2)

    # Paso 8: Ordenar y limpiar índice
    df = df.sort_values(by=["date", "order_id"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# 3. LOAD (Carga a CSV y SQLite)
# ---------------------------------------------------------------------------

def load(df_clean: pd.DataFrame, logger: logging.Logger) -> None:
    """
    Persiste los datos transformados y un resumen agregado en CSV y SQLite.

    Reglas y parámetros aplicados:
    - `index=False` en `.to_csv()` y `.to_sql()`: evita escribir el índice numérico
      interno de pandas (`0, 1, 2...`) como una columna innecesaria en disco/BD.
    - `groupby("category", as_index=False).agg(...)`: equivale a `GROUP BY category`
      en SQL; `as_index=False` mantiene `'category'` como columna normal.
    - `if_exists="replace"` en `.to_sql()`: reemplaza la tabla `'sales'` en cada
      ejecución para garantizar idempotencia (re-ejecutar no duplica registros).

    Args:
        df_clean (pd.DataFrame): DataFrame final validado.
        logger (logging.Logger): Logger para confirmar la generación de archivos.
    """
    # 1. Guardar detalle completo de ventas limpias
    df_clean.to_csv(OUTPUT_DIR / "ventas_limpias.csv", index=False)

    # 2. Generar tabla agregada de métricas por categoría
    resumen = (
        df_clean.groupby("category", as_index=False)
        .agg(
            total_sales_usd=("total_usd", "sum"),
            total_profit_usd=("profit_usd", "sum"),
            orders_count=("order_id", "count"),
        )
    )
    resumen.to_csv(OUTPUT_DIR / "resumen_categorias.csv", index=False)

    # 3. Cargar tabla en base de datos relacional SQLite
    with sqlite3.connect(OUTPUT_DIR / "ecommerce.db") as conn:
        df_clean.to_sql("sales", conn, if_exists="replace", index=False)

    logger.info(
        "Archivos generados en output/: ventas_limpias.csv, resumen_categorias.csv y ecommerce.db"
    )


def run_pipeline() -> None:
    """Orquesta la ejecución completa del flujo Extract -> Transform -> Load."""
    logger = setup_logging()
    logger.info("Iniciando Pipeline ETL E-Commerce")

    df_store = extract_csv(DATA_DIR / "ventas_tienda.csv")
    df_online = extract_json(DATA_DIR / "ventas_online.json")
    df_catalog = extract_xml(DATA_DIR / "catalogo_productos.xml")
    logger.info(
        "Extracción completa | tienda=%d, online=%d, catalogo=%d",
        len(df_store),
        len(df_online),
        len(df_catalog),
    )

    df_clean = transform(df_store, df_online, df_catalog, logger)
    logger.info("Transformación completa | filas válidas=%d", len(df_clean))

    load(df_clean, logger)
    logger.info("Pipeline ETL finalizado con éxito")


if __name__ == "__main__":
    run_pipeline()
