import requests
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from datetime import datetime
import sqlite3
import os
import io
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def fetch(url):
    with requests.Session() as session:
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=['GET'])
        session.mount('https://', HTTPAdapter(max_retries=retry))
        response = session.get(url, timeout=(10, 30))
        response.raise_for_status()
        return response.content

URL = ('https://web.archive.org/web/20230908091635/'
       'https://en.wikipedia.org/wiki/List_of_largest_banks')
EXCHANGE_RATE_CSV = ('https://cf-courses-data.s3.us.cloud-object-storage'
                      '.appdomain.cloud/IBMSkillsNetwork-PY0221EN-Coursera'
                      '/labs/v2/exchange_rate.csv')
TABLE_ATTRIBS_EXTRACT = ['Name', 'MC_USD_Billion']
OUTPUT_CSV_PATH = './Largest_banks_data.csv'
DB_NAME = 'Banks.db'
TABLE_NAME = 'Largest_banks'
LOG_FILE = 'code_log.txt'


def log_progress(message):
    timestamp_format = '%Y-%m-%dT%H:%M:%S'
    timestamp = datetime.now().strftime(timestamp_format)
    with open(LOG_FILE, 'a') as f:
        f.write(f'{timestamp} : {message}\n')


def extract(url, table_attribs):
    page = fetch(url)
    soup = BeautifulSoup(page, 'html.parser')

    records = []

    table = next((t for t in soup.find_all('table') if 'market cap' in t.get_text(' ', strip=True).lower()[:300] and 'bank' in t.get_text(' ', strip=True).lower()[:300]), None)
    if table is None:
        raise ValueError('Market capitalization table not found')
    rows = table.find_all('tr')

    for row in rows:
        cols = row.find_all('td')
        if len(cols) > 2:
            name = cols[1].find_all('a')[1]['title']
            mc_text = cols[2].contents[0].strip().replace(',', '')
            mc_usd = float(mc_text[:-1] if not mc_text[-1].isdigit() else mc_text)
            records.append({'Name': name, 'MC_USD_Billion': mc_usd})

    df = pd.DataFrame(records, columns=table_attribs).head(10)
    if len(df) != 10 or not df['Name'].is_unique or (df['MC_USD_Billion'] <= 0).any():
        raise ValueError('Unexpected bank ranking data')
    return df


def transform(df, exchange_rate_csv):
    source = io.BytesIO(fetch(exchange_rate_csv)) if str(exchange_rate_csv).startswith('https://') else exchange_rate_csv
    exchange_rate_df = pd.read_csv(source)
    exchange_rate = exchange_rate_df.set_index('Currency').to_dict()['Rate']
    if any(c not in exchange_rate or not np.isfinite(exchange_rate[c]) or exchange_rate[c] <= 0 for c in ('GBP','EUR','INR')):
        raise ValueError('Missing or invalid exchange rate')

    df['MC_GBP_Billion'] = [np.round(x * exchange_rate['GBP'], 2)
                             for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [np.round(x * exchange_rate['EUR'], 2)
                             for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [np.round(x * exchange_rate['INR'], 2)
                             for x in df['MC_USD_Billion']]
    return df


def load_to_csv(df, output_path):
    df.to_csv(output_path, index=False)
    log_progress(f'Data saved to CSV file at {output_path}')


def load_to_db(df, sql_connection, table_name):
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)
    log_progress(f'Data loaded to Database table {table_name} successfully')


def run_query(query_statement, sql_connection):
    print(query_statement)
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)
    log_progress(f'Query executed: {query_statement}')
    return query_output


if __name__ == '__main__':
    log_progress('Preliminaries complete. Initiating ETL process')

    df = extract(URL, TABLE_ATTRIBS_EXTRACT)
    log_progress('Data extraction complete. Initiating Transformation process')
    print(df)

    df = transform(df, os.getenv('EXCHANGE_RATE_CSV', EXCHANGE_RATE_CSV))
    log_progress('Data transformation complete. Initiating Loading process')
    print(df)

    load_to_csv(df, OUTPUT_CSV_PATH)

    sql_connection = sqlite3.connect(DB_NAME)
    log_progress('SQL Connection initiated')

    load_to_db(df, sql_connection, TABLE_NAME)
    log_progress('Executing queries')

    run_query(f'SELECT * FROM {TABLE_NAME}', sql_connection)
    run_query(f'SELECT AVG(MC_GBP_Billion) FROM {TABLE_NAME}', sql_connection)
    run_query(f'SELECT Name FROM {TABLE_NAME} LIMIT 5', sql_connection)

    log_progress('Process Complete')

    sql_connection.close()
    log_progress('Server Connection closed')
