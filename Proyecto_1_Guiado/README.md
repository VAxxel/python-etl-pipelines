# Proyecto 1 (Guiado): Pipeline ETL de Ventas E-Commerce

A diferencia del laboratorio básico de IBM, aquí vas a trabajar con **datos sucios y heterogéneos** reales, usando buenas prácticas de Ingeniería de Datos en Python:

- Uso de `pathlib` en lugar de rutas frágiles.
- Uso del módulo estándar `logging` (en lugar de abrir un archivo manualmente en cada log).
- Lectura de JSON anidado (`customer.id`) y XML.
- Limpieza de datos: duplicados, nulos, precios con símbolo `$`, cantidades negativas, fechas en distintos formatos y conversión de monedas a USD.
- Enriquecimiento (`merge` con el catálogo de productos para calcular margen de ganancia).
- Carga dual: archivo CSV (`output/ventas_limpias.csv`), resumen agregado (`output/resumen_categorias.csv`) y base de datos SQLite (`output/ecommerce.db`).

---

## Estructura de carpetas

- `data/ventas_tienda.csv`: Ventas físicas (contiene duplicados, nulos, precios como `"$25.50"`, `"N/A"`, fechas mixtas y una cantidad negativa `-2`).
- `data/ventas_online.json`: Ventas en línea en formato JSON Lines con un objeto anidado `customer`.
- `data/catalogo_productos.xml`: Catálogo con nombre, categoría y costo unitario en USD.
- `etl_guiado.py`: Tu script de trabajo con la estructura lista y bloques `TODO` comentados paso a paso.

---

## Tu flujo de trabajo paso a paso

Abre `etl_guiado.py` y completa cada `TODO` en orden:

1. **Logging (`setup_logging`)**: Ya viene configurado para que veas cómo se usa `logging` en proyectos reales.
2. **Extract (`extract_csv`, `extract_json`, `extract_xml`)**:
   - En `extract_json`, aplana el campo anidado `customer` para obtener `customer_id`, y agrega la columna `channel = "online"`.
   - En `extract_xml`, parsea `catalogo_productos.xml` y devuelve un DataFrame con `product_id`, `product_name`, `category` y `unit_cost_usd`.
3. **Transform (`transform`)**:
   - Une (`pd.concat`) las ventas de tienda y online.
   - Elimina duplicados por `order_id`.
   - Limpia `unit_price` (quita `$` y `,`) y convierte `quantity` y `unit_price` a numérico (`pd.to_numeric(..., errors="coerce")`).
   - Filtra filas inválidas: elimina nulos en `quantity` o `unit_price`, y quédate solo con `quantity > 0`.
   - Estandariza `date` con `pd.to_datetime(..., format="mixed", dayfirst=True)`.
   - Convierte `unit_price` a `unit_price_usd` usando el diccionario `EXCHANGE_RATES`.
   - Haz `merge` con el catálogo por `product_id` y calcula:
     - `total_usd = round(quantity * unit_price_usd, 2)`
     - `profit_usd = round(total_usd - (quantity * unit_cost_usd), 2)`
4. **Load (`load`)**:
   - Guarda `ventas_limpias.csv` (sin índice).
   - Genera `resumen_categorias.csv` agrupando por `category` (suma de `total_usd`, `profit_usd` y conteo de órdenes).
   - Guarda el DataFrame en una tabla `sales` dentro de `output/ecommerce.db` usando `sqlite3`.

---

## Cómo ejecutarlo

Desde la carpeta `Proyecto_1_Guiado`:

```bash
python3 etl_guiado.py
```

Si quieres, pídeme que revisemos cada función conforme la vayas completando.
