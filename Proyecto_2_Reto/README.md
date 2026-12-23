# Proyecto 2 (Reto Independiente): Pipeline ETL Financiero

Aquí **no hay código resuelto**: tienes los datos crudos, las reglas de negocio y un script de verificación automática (`verificar_reto.py`) que validará tu solución.

---

## Objetivo

Construir un pipeline ETL en `etl_reto.py` que procese transacciones bancarias de dos sucursales, las limpie, convierta los montos a USD usando las tasas de cambio del XML y guarde el resultado en CSV y SQLite.

---

## Fuentes de datos (`data/`)

1. `transacciones_sucursal_a.csv`: Transacciones en CSV (incluye duplicados, comas en montos, espacios y minúsculas en `currency`, montos negativos, nulos y transacciones `FAILED`).
2. `transacciones_sucursal_b.json`: Transacciones en formato **JSON estándar (lista de objetos)**, con duplicados y transacciones `FAILED`.
3. `tasas_cambio.xml`: Tasas de conversión a USD (`USD`, `MXN`, `EUR`).

---

## Reglas de negocio (Especificación)

Tu script `etl_reto.py` debe cumplir exactamente con lo siguiente:

1. **Extracción**:
   - Leer ambos archivos de transacciones y agregar una columna `branch` con valor `"A"` para la sucursal A y `"B"` para la sucursal B.
   - Leer las tasas de cambio desde `tasas_cambio.xml` (no las hardcodees).
2. **Limpieza y Transformación**:
   - Unir ambas sucursales en un solo DataFrame.
   - Eliminar duplicados usando `tx_id`.
   - Limpiar `currency`: quitar espacios y pasar a mayúsculas (ej. `" eur "` -> `"EUR"`).
   - Limpiar `amount`: quitar comas (`","`), convertir a numérico (`float`), eliminar nulos y descartar filas con `amount <= 0`.
   - Filtrar solo transacciones con `status == "COMPLETED"`.
   - Convertir `timestamp` a formato datetime (`format="mixed"`, `dayfirst=True`).
   - Calcular `amount_usd` = `round(amount * to_usd, 2)` usando las tasas leídas del XML.
   - Ordenar por `tx_id` de forma ascendente.
3. **Carga y Logging**:
   - Guardar el resultado final en `output/transacciones_consolidadas.csv` (sin índice).
   - Guardar el mismo resultado en la base de datos SQLite `output/finanzas.db`, dentro de la tabla `transactions` (`if_exists="replace"`, `index=False`).
   - Registrar el progreso del pipeline en `output/etl_reto.log` usando `logging`.

---

## Cómo probar tu solución

1. Implementa tu código en `etl_reto.py`.
2. Ejecuta tu pipeline:
   ```bash
   python3 etl_reto.py
   ```
3. Verifica automáticamente si cumpliste todas las reglas:
   ```bash
   python3 verificar_reto.py
   ```
