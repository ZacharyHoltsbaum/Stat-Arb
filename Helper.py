
import sqlite3
import csv
import numpy as np
import yfinance as yf
from scipy.stats import linregress
import matplotlib.pyplot as plt
from scipy import stats
import pandas as pd

import Constants as c


def get_stock_codes(portfolio_code:str) -> list[str]:
    """
    Get a list of the stock codes that make up a portfolio. 
     - Takes portfolio code
     - Returns list of stock codes
    """
    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()

    stock_codes = [i[0] for i in cursor.execute(""" SELECT stock_code FROM 
                                 PortfolioContent WHERE portfolio_code=? """, [portfolio_code]).fetchall()]
    
    return stock_codes


def get_dates():
    """
    Gets the dates in the order they exist in the DB (Earliest to most recent)
    - Takes Nothing
    - Returns a list with the dates in earliest to most recent order
    """
    conn = sqlite3.connect(c.DB_NAME)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()
    
    periods = cursor.execute( "SELECT period FROM Return" ).fetchall()
    periods = [date[0] for date in periods]

    conn.close()
    return periods


def download_prices(stock_codes: list[str], start="2000-01-01") -> pd.DataFrame:
    """
    Downloads the log-price levels of the given codes
    """

    prices = yf.download(
        stock_codes,
        start=start,
        interval="1d",
        auto_adjust=False
    )["Close"]

    prices = prices.ffill().dropna()
    log_prices = np.log(prices).dropna()

    return log_prices


def download_returns(stock_codes:list[str], start="2000-01-01") -> pd.DataFrame:
    """
    Downloads daily adjusted prices, forward fills missing data, the computes returns
    - Takes stock codes and a start date
    - Returns a pandas dataframe with data
    """
    # Download adjusted close prices
    prices = yf.download(
        stock_codes,
        start=start,
        interval="1d",
        auto_adjust=False  # keep Adj Close if available
    )["Adj Close"]
    prices = prices.ffill()
    returns = prices.pct_change().dropna()
    
    return returns


def get_returns(codes:list[str]) -> pd.DataFrame:
    """
    Gets the returns for stocks and XJO within their common period range
    - Takes stock codes
    - Returns returns table, XJO returns, and periods
    """
    conn = sqlite3.connect(c.DB_NAME)

    # Load entire table at once
    df = pd.read_sql_query(
        "SELECT code, period, return FROM Return ORDER BY period, code",
        conn
    )

    conn.close()

    # Pivot into wide format: rows = periods, columns = codes
    df = df.pivot(index="period", columns="code", values="return")

    # Ensure sorted by date
    df = df.sort_index()

    subset = df[ codes ]

    return subset


def get_prices(codes:list[str]) -> pd.DataFrame:
    """
    Gets the prices for stocks and XJO within their common period range
    - Takes stock codes
    - Returns returns table, XJO prices, and periods
    """
    conn = sqlite3.connect(c.DB_NAME)

    # Load entire table at once
    df = pd.read_sql_query(
        "SELECT code, period, price FROM Price ORDER BY period, code",
        conn
    )

    conn.close()

    # Pivot into wide format: rows = periods, columns = codes
    df = df.pivot(index="period", columns="code", values="price")

    # Ensure sorted by date
    df = df.sort_index()

    subset = df[ codes ]

    return subset


def regression(code_y, code_x="^AXJO", on_prices=False) -> tuple[str, str, float, float, float]:
    """
    Calculates AssetProfile DB table info
    - Takes stock or portfolio code
    - Returns start_date_max, end_date_min, Alpha, Beta, Residual_stdev
    """
    codes = [code_x, code_y]
    if not on_prices:
        df = get_returns(codes)
    else:
        df = get_prices(codes)

    x = df.iloc[:, 0]
    y = df.iloc[:, 1]
    beta, alpha, r_value, p_value, std_err = linregress(x, y)

    residuals = []
    for i in range(len(x)):
        pred = alpha + beta*x.iloc[i]
        residual = y.iloc[i] - pred
        residuals.append(residual)
    residual_stdev = np.std(residuals, ddof=1)

    return round(alpha, 5), round(beta, 5), round(residual_stdev, 5), r_value


def construct_matrix(stock_codes) -> np.ndarray:
    """
    Constructs a matrix containing returns of given stock codes
    - Takes list of stock codes
    - Returns a matrix of returns data
    """

    data = get_returns(stock_codes)
    X = np.array(data)

    return X


def norm(v, inner_product):
    return inner_product(v, v)**0.5


def plot_series(series_list,
                     labels=None,
                     title="Series",
                     colors=None,
                     linewidth=2.0,
                     xlabel="Index",
                     ylabel="Value",
                     show_axes=True,
                     figsize=(10, 4)):

    plt.figure(figsize=figsize)

    for i, series in enumerate(series_list):
        arr = np.asarray(series)
        t = np.arange(len(arr))

        label = labels[i] if labels is not None else None
        color = colors[i] if colors is not None else None

        plt.plot(t, arr, linewidth=linewidth, label=label, color=color)

    if show_axes:
        plt.axhline(0, color="black", linewidth=0.8)
        plt.axvline(0, color="black", linewidth=0.8)

    if labels is not None:
        plt.legend()

    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)

    plt.tight_layout()
    plt.show()


def qq_plot(series, title="Standardised Q-Q Plot", ax=None):
    """
    Displays a Q-Q plot of the standardised series against a standard normal.
    Standardising makes the plot visually intuitive: centered at 0, slope ~1.
    """
    x = np.asarray(series)
    z = (x - x.mean()) / x.std(ddof=1)   # standardise

    if ax is None:
        fig, ax = plt.subplots(figsize=(6, 6))

    # Compute theoretical vs sample quantiles
    (theoretical_q, sample_q), _ = stats.probplot(z, dist="norm")

    # Scatter
    ax.scatter(theoretical_q, sample_q, s=20, alpha=0.7, label="Data")

    # 45-degree reference line
    ax.plot(theoretical_q, theoretical_q, color="red", lw=2, label="45° line")

    ax.set_title(title)
    ax.set_xlabel("Theoretical Quantiles (Standard Normal)")
    ax.set_ylabel("Sample Quantiles (Standardised)")
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.show()


def plot_histogram(
    data,
    bins=30,
    title=None,
    xlabel=None,
    ylabel="Frequency",
    color="#4C72B0",
    edgecolor="white",
    figsize=(8, 5),
    alpha=0.85,
    density=False,
    grid=False
):
    """
    Plot a clean, publication-ready histogram from a list of floats.

    Parameters
    ----------
    data : list or array-like
        Numeric data to histogram.
    bins : int
        Number of histogram bins.
    title : str
        Plot title.
    xlabel : str
        Label for x-axis.
    ylabel : str
        Label for y-axis (default 'Frequency').
    color : str
        Fill color for bars.
    edgecolor : str
        Edge color for bars.
    figsize : tuple
        Figure size.
    alpha : float
        Opacity of bars.
    density : bool
        If True, plot a probability density instead of counts.
    grid : bool
        If True, show a light grid.
    """

    data = np.asarray(data)

    fig, ax = plt.subplots(figsize=figsize)

    ax.hist(
        data,
        bins=bins,
        color=color,
        edgecolor=edgecolor,
        alpha=alpha,
        density=density
    )

    # Titles and labels
    if title:
        ax.set_title(title, fontsize=14)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)

    # Clean aesthetic: thin spines, no top/right
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)

    # Optional grid
    if grid:
        ax.grid(alpha=0.25)

    plt.tight_layout()
    plt.show()


def main():
    print("Hello World")
    #get_dates()
    #df = get_returns()


if __name__ == "__main__":
    main()