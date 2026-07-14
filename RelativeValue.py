import numpy as np

from Helper import *
from Constants import *


class Ornstein_Uhlenbeck:
    def fit_model(S):
        S = np.asarray(S)  # spreads S_0,...,S_N
        S_t   = S[:-1]
        S_tp1 = S[1:]

        phi_hat = np.sum(S_t * S_tp1) / np.sum(S_t**2)
        eps_hat = S_tp1 - phi_hat * S_t
        var_eps = np.mean(eps_hat**2)

        dt = 1.0  # daily
        theta_hat = -np.log(phi_hat) / dt
        sigma2_hat = 2 * theta_hat * var_eps / (1 - phi_hat**2)
        sigma_hat = np.sqrt(sigma2_hat)
        return theta_hat, sigma_hat


def log_log_regression(codes, period=1):
    df = get_prices(codes)

    # Downsample
    if period > 1:
        df = df.iloc[::period]

    x = df.iloc[:, 1]
    y = df.iloc[:, 0]

    alpha, beta, residual_stdev, r_value = regression(codes[0], codes[1], on_prices=True)
    residuals = y - (alpha + beta * x)
    residuals = np.array(residuals)

    return residuals, alpha, beta, r_value, x, y


def simulate_strategy(prices, S, theta, sigma, alpha, beta, phi, initial_cash=1_000_000):
    """
    Simulate daily rebalanced OU spread strategy with entropic-risk optimal sizing.
    
    prices: DataFrame with columns ['GC=F','SI=F']
    S: array of spread values S_t
    theta, sigma, alpha, beta: model parameters
    phi: risk aversion parameter
    initial_cash: starting cash
    
    Returns:
        cash_history: np.array
        value_history: np.array
        a_history: np.array
        b_history: np.array
    """

    Y1 = prices.iloc[:, 1]
    Y2 = prices.iloc[:, 0]
    Y1 = np.array(Y1)
    Y2 = np.array(Y2)
    N = len(Y1)

    # Storage arrays
    cash_history = np.zeros(N)
    value_history = np.zeros(N)
    expected_value_history = np.zeros(N)
    return_history = np.zeros(N)
    notional_history = np.zeros(N)
    a_history = np.zeros(N)
    b_history = np.zeros(N)

    # Initial conditions
    cash = initial_cash
    a_prev = 0.0
    b_prev = 0.0
    for t in range(N):
        # --- 1. Optimal positions ---
        b_star = -(theta * S[t]) / (phi * Y2[t] * sigma**2)
        a_star = -b_star * np.exp(alpha) * beta * (Y1[t]**(beta - 1)) * np.exp(S[t])

        # --- 2. Required trades ---
        delta_a = a_star - a_prev
        delta_b = b_star - b_prev

        # --- 3. Cash update ---
        pnl = -(delta_a * Y1[t] + delta_b * Y2[t])
        cash += pnl

        # --- 4. Portfolio value ---
        portfolio_value = cash + a_star * Y1[t] + b_star * Y2[t]
        expected_portfolio_value = portfolio_value - b_star * Y2[t] * S[t]

        # --- 5. Store results ---
        cash_history[t] = cash
        value_history[t] = portfolio_value
        notional_history[t] = abs(a_star*Y1[t]) + abs(b_star*Y2[t])
        a_history[t] = a_star
        b_history[t] = b_star

        # Update previous positions
        a_prev = a_star
        b_prev = b_star

    return cash_history, value_history, notional_history, a_history, b_history


def simulate_threshold_strategy(
        prices, S, theta, sigma, alpha, beta, phi,
        S_enter, S_exit,
        initial_cash=1_000_000):

    Y1 = np.array(prices.iloc[:, 1])   # Silver
    Y2 = np.array(prices.iloc[:, 0])   # Gold
    N  = len(Y1)

    # Storage
    cash_history     = np.zeros(N)
    value_history    = np.zeros(N)
    notional_history = np.zeros(N)
    a_history        = np.zeros(N)
    b_history        = np.zeros(N)

    # State
    cash       = initial_cash
    a_prev     = 0.0
    b_prev     = 0.0
    in_position = False

    for t in range(N):

        # --- 1. Determine desired position ---
        if in_position:
            # Check exit condition
            if S[t] <= S_exit:
                # Close position
                a_star = 0.0
                b_star = 0.0
                in_position = False
            else:
                # Maintain position using entropic-risk sizing
                b_star = -(theta * S[t]) / (phi * Y2[t] * sigma**2)
                a_star = -b_star * np.exp(alpha) * beta * (Y1[t]**(beta - 1)) * np.exp(S[t])
        else:
            # Not in position: check entry condition
            if S[t] >= S_enter:
                in_position = True
                b_star = -(theta * S[t]) / (phi * Y2[t] * sigma**2)
                a_star = -b_star * np.exp(alpha) * beta * (Y1[t]**(beta - 1)) * np.exp(S[t])
            else:
                a_star = 0.0
                b_star = 0.0

        # --- 2. Required trades ---
        delta_a = a_star - a_prev
        delta_b = b_star - b_prev

        # --- 3. Cash update ---
        pnl = -(delta_a * Y1[t] + delta_b * Y2[t])
        cash += pnl

        # --- 4. Portfolio value ---
        portfolio_value = cash + a_star * Y1[t] + b_star * Y2[t]

        # --- 5. Store ---
        cash_history[t]     = cash
        value_history[t]    = portfolio_value
        notional_history[t] = abs(a_star * Y1[t]) + abs(b_star * Y2[t])
        a_history[t]        = a_star
        b_history[t]        = b_star

        # --- 6. Update previous ---
        a_prev = a_star
        b_prev = b_star

    return cash_history, value_history, notional_history, a_history, b_history


def main():
    codes = ['GC=F', 'SI=F'] # gold, silver
    #codes = ['PL=F', 'PA=F']
    #codes = ['ZC=F', 'ZW=F']
    log_prices = get_prices(codes)
    prices = np.exp(log_prices)

    #print(prices)

    ## Step 1: Estimate alpha, beta, and get spreads
    spreads, alpha, beta, r_value, x, y = log_log_regression(codes)
    plot_series([spreads], title="Gold-Silver Spread", xlabel="Time Index", ylabel="Spread")

    ## Step 2: Estimate OU Process
    theta, sigma = Ornstein_Uhlenbeck.fit_model(spreads)

    ## Step 3: Simulate Entropic Risk version
    capital = 1_000_000
    phi = 0.000006
    cash_history, value_history, notional_history, a_history, b_history = simulate_strategy(prices, spreads, theta, sigma, alpha, beta, phi, capital)
    plot_series([value_history])
    print(max(value_history))


    ## Step 4: Simulate Threshold version
    capital = 1_000_000
    phi = 0.000006
    entry = 0.2
    exit = 0.05
    cashes, values, notionals, a_stars, b_stars = simulate_threshold_strategy(prices, spreads, theta, sigma, alpha, beta, phi, entry, exit, capital)
    plot_series([values])
    print(max(values))
    print(f"""Alpha: {alpha}, Beta: {beta}, theta: {theta}, sigma: {sigma}, 
          phi: {phi}, entry-threshold: {entry}, exit-threshold: {exit}""")


if __name__ == "__main__":
    main()