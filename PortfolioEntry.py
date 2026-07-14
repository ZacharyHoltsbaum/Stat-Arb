
import sqlite3
import numpy as np
import pandas as pd
import csv
import StockEntry

import Constants as c
import Helper as h
import StockEntry


def _portfolio_insertion(portfolio_code, stock_codes, weights, cursor, conn):
    # Initial Portfolio Insertion
    cursor.execute( """ INSERT OR REPLACE INTO AssetProfile (code) VALUES (?) """, [portfolio_code] )
    cursor.execute( """ INSERT OR REPLACE INTO Portfolio (code) VALUES (?) """, [portfolio_code] )
    for stock_code, weight in zip(stock_codes, weights):
        cursor.execute( """ INSERT OR REPLACE INTO PortfolioContent (portfolio_code, stock_code, weight) 
                            VALUES (?, ?, ?) """, [portfolio_code, stock_code, weight] )
    conn.commit()


def populate_database(portfolio_code, stock_codes, weights):
    """
    Populates db tables AssetProfile, Stock, and Return
    - Takes stock_codes list and yfinance pandas dataframe
    - Returns None
    """
    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()

    #cursor.execute("DELETE FROM Return WHERE code=?", [portfolio_code])
    #cursor.execute("DELETE FROM PortfolioContent WHERE portfolio_code=?", [portfolio_code])
    #cursor.execute("DELETE FROM Portfolio WHERE code=?", [portfolio_code])
    #cursor.execute("DELETE FROM AssetProfile WHERE code=?", [portfolio_code])

    portfolio_df = h.get_returns(stock_codes)
    X = portfolio_df.to_numpy()
    portfolio_returns = X @ weights
    portfolio_returns = pd.Series(portfolio_returns, index=portfolio_df.index, name=portfolio_code)
    df = portfolio_returns.to_frame()
    df.index = pd.to_datetime(df.index)

    _portfolio_insertion(portfolio_code, stock_codes, weights, cursor, conn)

    print(df)
    
    StockEntry._returns_insertion(df, cursor, conn)

    StockEntry._CAPM_insertion([portfolio_code])

    # Commit changes and close the connection
    conn.commit()
    conn.close()
    print("DB POPULATED SUCCESSFULLY")


def main():
    stock_codes = ['ALD', 'WES', 'WOW', 'WBC', 'ANZ',
                        'ORG', 'WDS', 'TCL'] 
    stock_codes = [code + ".AX" for code in stock_codes]
    stock_codes.append('GC=F')
    stock_codes.append('SI=F')

    weights = np.array( [1, 1, 1, 1, 1,
                         1, 1, 1, 1, 1] )
    weights = weights / sum(weights)

    portfolio_code = "MarketSim"

    populate_database(portfolio_code, stock_codes, weights)
    

if __name__ == "__main__":
    main()
