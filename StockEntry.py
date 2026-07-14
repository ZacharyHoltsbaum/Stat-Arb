import sqlite3
import csv
import numpy as np
import yfinance as yf
import pandas as pd
import datetime

from Helper import *
from Constants import *


def _stock_insertion(stock_codes, cursor, conn):
    # Initial Stock Insertion
    for code in stock_codes:
        cursor.execute( """ INSERT OR REPLACE INTO AssetProfile (code) VALUES (?) """, [code] )
        cursor.execute( """ INSERT OR REPLACE INTO Stock (code) VALUES (?) """, [code] )
    conn.commit()


def _returns_insertion(df, cursor, conn):
    # Returns Insertion
    for date, row in df.iterrows():
        date_str = date
        date_str = date.strftime("%Y-%m-%d")

        for stock_code, ret in row.items():
            cursor.execute(
                """
                INSERT OR REPLACE INTO Return (code, period, return)
                VALUES (?, ?, ?)
                """,
                (stock_code, date_str, float(ret))
        )
    conn.commit()


def _price_insertion(df, cursor, conn):
    # price Insertion
    for date, row in df.iterrows():
        date_str = date
        date_str = date.strftime("%Y-%m-%d")   # or whatever format your DB uses

        for stock_code, price in row.items():
            cursor.execute(
                """
                INSERT OR REPLACE INTO Price (code, period, price)
                VALUES (?, ?, ?)
                """,
                (stock_code, date_str, float(price))
        )
    conn.commit()


def _CAPM_insertion(stock_codes:list[str]) -> None:
    """
    Updates the CAPM regression in the DB for all stocks with given csv codes
    - Takes csv codes
    - Returns None
    """
    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()
    for code in stock_codes:
        alpha, beta, residual_stdev, r_value = regression(code)
        cursor.execute("""UPDATE AssetProfile SET 
                       alpha=?,
                       beta=?,
                       residual_stdev=?
                        WHERE code=?""", [alpha, beta, residual_stdev, code])

    # Commit changes and close the connection
    conn.commit()
    conn.close()


def populate_database(stock_codes) -> None:
    """
    Populates db tables AssetProfile, Stock, and Return
    - Takes stock_codes list and yfinance pandas dataframe
    - Returns None
    """
    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()

    df = download_returns(stock_codes)

    _stock_insertion(stock_codes, cursor, conn)

    _returns_insertion(df, cursor, conn)

    df = download_prices(stock_codes)

    _price_insertion(df, cursor, conn)
    
    _CAPM_insertion(stock_codes)

    # Commit changes and close the connection
    conn.commit()
    conn.close()
    print("DB POPULATED SUCCESSFULLY")


def main():
    stock_codes = ["CBA", "BHP", "APA",
                  "FMG", "NST", "WBC", "WDS", 
                  "WOW", "WES", "TLS", "GMG", 
                  "XRO", "TCL", "SHL", "QBE", 
                  "ORG", "CSL", "STO", "AGL", 
                  "MTS", "IAG", "RHC", "ALD",
                  "SEK", "MQG", "NAB", "SUN",
                  "CPU", "RIO", "ANZ"]
    stock_codes = [code + ".AX" for code in stock_codes]
    stock_codes.insert(0, "^AXJO")

    stock_codes.append("GC=F") # gold
    stock_codes.append("SI=F") # silver

    stock_codes.append("ZC=F") # Corn
    stock_codes.append("ZW=F") # Wheat

    stock_codes.append("HG=F") # Heating Oil
    stock_codes.append("ALI=F") # gas

    stock_codes.append("HO=F") # Copper
    stock_codes.append("RB=F")# Aluminium

    stock_codes.append("PL=F") # platinum
    stock_codes.append("PA=F") # paladium

    populate_database(stock_codes)


if __name__ == "__main__":
    main()