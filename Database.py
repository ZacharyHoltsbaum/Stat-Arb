
import sqlite3

import Constants as c

def rebuild():
    x = input("WARNING: DO YOU WISH TO DROP AND RE-CREATE ALL TABLES IN THE DATABASE? Y/N... ")
    if x != 'Y':
        print("Database Not Re-created")
        return


    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()


    #Drop Old Tables
    tables = ['Return', 'Price', 'PortfolioContent', 'Stock', 'Portfolio', 'AssetProfile']
    print("Dropping Tables")
    for table in tables:
        cursor.execute(f'DROP TABLE IF EXISTS {table}')

    #Instantiate Database
    print("Creating AssetProfile")
    cursor.execute("""
        CREATE TABLE AssetProfile (
            code TEXT PRIMARY KEY,
            alpha REAL,
            beta REAL,
            residual_stdev REAL);
    """)

    print("Creating Stock")
    cursor.execute("""
        CREATE TABLE Stock(
            code TEXT PRIMARY KEY,
            FOREIGN KEY (code) REFERENCES AssetProfile(code));
    """)

    print("Creating Portfolio")
    cursor.execute("""
        CREATE TABLE Portfolio(
            code TEXT PRIMARY KEY,
            FOREIGN KEY (code) REFERENCES AssetProfile(code));
    """)

    print("Creating Return")
    cursor.execute("""
        CREATE TABLE Return(
            code TEXT,
            period TEXT,
            return REAL,
            PRIMARY KEY (code, period),
            FOREIGN KEY (code) REFERENCES AssetProfile(code));
    """)

    print("Creating Price")
    cursor.execute("""
        CREATE TABLE Price(
            code TEXT,
            period TEXT,
            price REAL,
            PRIMARY KEY (code, period),
            FOREIGN KEY (code) REFERENCES AssetProfile(code));
    """)

    print("Creating PortfolioContent")
    cursor.execute("""
        CREATE TABLE PortfolioContent(
            portfolio_code TEXT,
            stock_code TEXT,
            weight REAL,
            PRIMARY KEY (portfolio_code, stock_code),
            FOREIGN KEY (portfolio_code) REFERENCES Portfolio(code),
            FOREIGN KEY (stock_code) REFERENCES Stock(code));
    """)
    print("REBUILD SUCCESSFUL")

    # Commit changes and close the connection
    conn.commit()
    conn.close()


def main():
    rebuild()


if __name__ == "__main__":
    main()

