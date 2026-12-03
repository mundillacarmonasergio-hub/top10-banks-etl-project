# Banks ETL — Top 10 bancos del mundo por capitalización de mercado

Script de ETL en Python que extrae la tabla de los 10 bancos más grandes del mundo por capitalización de mercado (USD) desde una página archivada de Wikipedia, convierte los valores a GBP, EUR e INR usando un CSV de tasas de cambio, y carga el resultado a un CSV y a una base de datos SQLite. Ejercicio de IBM Skills Network adaptado como proyecto de fundamentos ETL. Usa una fuente histórica, no cotizaciones actuales.

## Qué hace

1. **Extract** — descarga la tabla "By market capitalization" desde una snapshot de Wikipedia en Wayback Machine y la parsea con BeautifulSoup.
2. **Transform** — añade `MC_GBP_Billion`, `MC_EUR_Billion` y `MC_INR_Billion` usando las tasas de `exchange_rate.csv`.
3. **Load** — guarda el resultado en `Largest_banks_data.csv` y en la tabla `Largest_banks` de `Banks.db` (SQLite).
4. **Query** — corre 3 consultas de ejemplo sobre la base de datos y las imprime.
5. **Log** — cada etapa queda registrada con timestamp en `code_log.txt`.

## Requisitos

- Python 3.9+
- Dependencias en `requirements.txt`

```bash
pip install -r requirements.txt
```

## Uso

```bash
python banks_project.py
```

El script descarga las tasas de cambio (o usa el path local indicado en la variable de entorno `EXCHANGE_RATE_CSV`) y genera automáticamente:

- `Largest_banks_data.csv`
- `Banks.db`
- `code_log.txt`

Estos tres archivos están en `.gitignore` porque se regeneran en cada ejecución.

## Estructura

```
.
├── banks_project.py     # script principal (extract, transform, load, query, log)
├── requirements.txt
├── .gitignore
└── README.md
```

## Funciones principales

| Función | Descripción |
|---|---|
| `log_progress(message)` | Escribe una línea con timestamp en `code_log.txt` |
| `extract(url, table_attribs)` | Extrae la tabla de bancos y devuelve un DataFrame `Name`, `MC_USD_Billion` |
| `transform(df, exchange_rate_csv)` | Añade las columnas en GBP, EUR e INR |
| `load_to_csv(df, output_path)` | Guarda el DataFrame como CSV |
| `load_to_db(df, sql_connection, table_name)` | Guarda el DataFrame como tabla SQLite |
| `run_query(query_statement, sql_connection)` | Ejecuta y muestra el resultado de una query SQL |

## Notas

- La descarga verifica certificados TLS, aplica timeout y reintentos HTTP. La extracción valida el número de bancos, nombres únicos y valores positivos. Si la página archivada cambia o no responde, se produce un error explícito; no se desactiva la seguridad TLS. La ejecución contra la fuente externa queda pendiente de validar.
- La fuente es una snapshot fija de Wikipedia (08/09/2023), así que los datos extraídos no cambian entre ejecuciones — solo las conversiones de moneda si se actualiza `exchange_rate.csv`.

## Licencia

Proyecto de práctica / portafolio. Contenido bajo licencia Apache 2.0 (curso IBM Skills Network).
