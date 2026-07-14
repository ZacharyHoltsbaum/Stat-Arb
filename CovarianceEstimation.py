import numpy as np
from sklearn.covariance import LedoitWolf

from Helper import *


def whiten_data(X, T):
    eigvals, P = np.linalg.eigh(T)
    D_sqrt = np.diag(np.sqrt(eigvals))
    D_inv_sqrt = np.diag(1.0 / np.sqrt(eigvals))
    T_half = P @ D_sqrt @ P.T
    T_inv_half = P @ D_inv_sqrt @ P.T

    X_whitened = X @ T_inv_half
    return X_whitened, T_half


def shrink_covariance_to_target(X_W, T):
    """
    Shrink the window covariance toward the global covariance using
    Ledoit–Wolf shrinkage in the whitened space.

    Parameters
        ----------
        Z_W : (L, m) ndarray
            Window data matrix (rows = time, columns = assets).
        Z_G : (N, m) ndarray
            Global data matrix used to estimate the target covariance.
    Returns
        -------
    Sigma_shrunk : (m, m) ndarray
        Shrunk covariance matrix in the original space.
    lambda_hat : float
        Ledoit–Wolf shrinkage intensity used.
    """
    X_W_tilde, T_half = whiten_data(X_W, T)

    lw = LedoitWolf().fit(X_W_tilde)
    Sigma_tilde_shrunk = lw.covariance_
    lambda_hat = lw.shrinkage_

    Sigma_shrunk = T_half @ Sigma_tilde_shrunk @ T_half.T

    return Sigma_shrunk, lambda_hat, 


def frobenius_cosine_similarity(A: np.ndarray, B: np.ndarray) -> float:
    """
    Compute the Frobenius cosine similarity between two matrices A and B.

    cos_F(A, B) = <A, B>_F / (||A||_F * ||B||_F)
                = trace(A^T B) / (||A||_F * ||B||_F)
    """
    inner = np.sum(A * B)                     # Frobenius inner product
    normA = np.sqrt(np.sum(A * A))            # Frobenius norm of A
    normB = np.sqrt(np.sum(B * B))            # Frobenius norm of B

    if normA == 0 or normB == 0:
        return 0.0

    return inner / (normA * normB)


def main():
    portfolio_code = "MarketSim"
    stock_codes = get_stock_codes(portfolio_code)[:-2]
    X = get_returns(stock_codes)
    m = X.mean(axis=0)
    X = X - m

    T = np.cov(X, rowvar=False)

    window_length = 60
    start_index = 0

    lambdas = []
    sims = []

    prev_shrunk = None

    while start_index + window_length <= len(X):

        X_window = X[start_index : start_index + window_length]
        sigma_shrunk, lambda_hat = shrink_covariance_to_target(X_window, T)

        # Temporal stability of shrunk covariance
        if prev_shrunk is not None:
            #sims.append(frobenius_cosine_similarity(sigma_shrunk, T))
            sims.append(frobenius_cosine_similarity(sigma_shrunk, prev_shrunk))

        prev_shrunk = sigma_shrunk
        lambdas.append(lambda_hat)

        start_index += 1

    plot_histogram(lambdas, title="Lambda Histogram", xlabel="λ")
    plot_histogram(sims, title="Cosine Similarity: Window Est. to Global", xlabel="cosine similarity")


if __name__ == "__main__":
    main()