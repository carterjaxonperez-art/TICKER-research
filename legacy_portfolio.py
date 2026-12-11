"""Price the Meridian Foundation Reserve's three baseline portfolios.

Run with: python portfolio.py
All returns, volatilities, correlations, and weights are decimals internally.
"""

import csv
import os
from io import StringIO
from math import sqrt
from statistics import mean, stdev
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


# Editable inputs
SLEEVES = {
    "Treasury bills": {"expected_return": 0.035, "volatility": 0.005},
    "Treasury 10-year note": {"expected_return": 0.043, "volatility": 0.070},
    "Investment-grade bond fund": {"expected_return": 0.050, "volatility": 0.060},
    "Global equity index fund": {"expected_return": 0.080, "volatility": 0.160},
}

CORRELATIONS = {
    "Treasury bills": {
        "Treasury bills": 1.00, "Treasury 10-year note": 0.10,
        "Investment-grade bond fund": 0.05, "Global equity index fund": 0.00,
    },
    "Treasury 10-year note": {
        "Treasury bills": 0.10, "Treasury 10-year note": 1.00,
        "Investment-grade bond fund": 0.80, "Global equity index fund": -0.10,
    },
    "Investment-grade bond fund": {
        "Treasury bills": 0.05, "Treasury 10-year note": 0.80,
        "Investment-grade bond fund": 1.00, "Global equity index fund": 0.25,
    },
    "Global equity index fund": {
        "Treasury bills": 0.00, "Treasury 10-year note": -0.10,
        "Investment-grade bond fund": 0.25, "Global equity index fund": 1.00,
    },
}

OBJECTIVE_RETURN = 0.065  # CPI estimate (2.5%) + 4.0%
RESERVE_ELIGIBLE = {"Treasury bills", "Treasury 10-year note"}


def validate_correlations(correlations, sleeves):
    """Reject missing, out-of-range, or non-symmetric correlations."""
    names = list(sleeves)
    for first in names:
        if first not in correlations:
            raise ValueError(f"Correlation table is missing row: {first}")
        for second in names:
            if second not in correlations[first]:
                raise ValueError(f"Correlation table is missing {first}/{second}")
            value = correlations[first][second]
            if not -1.0 <= value <= 1.0:
                raise ValueError(
                    f"Correlation for {first} and {second} must be between -1 and 1; got {value}."
                )
            if value != correlations[second][first]:
                raise ValueError(
                    f"Correlation table is not symmetric for {first} and {second}."
                )


def covariance_matrix(sleeves, correlations):
    """Return covariance[first][second] = correlation * vol_first * vol_second."""
    return {
        first: {
            second: correlations[first][second]
            * sleeves[first]["volatility"]
            * sleeves[second]["volatility"]
            for second in sleeves
        }
        for first in sleeves
    }


def benchmark_weights(sleeves):
    """Return the 40% IG bond fund / 60% global equity benchmark."""
    return {
        name: 0.40 if name == "Investment-grade bond fund"
        else 0.60 if name == "Global equity index fund" else 0.0
        for name in sleeves
    }


def equal_weight_weights(sleeves):
    """Return equal weights across all sleeves."""
    return {name: 1.0 / len(sleeves) for name in sleeves}


def inverse_volatility_weights(sleeves):
    """Return 1 / volatility weights scaled to sum to 100%."""
    inverse_volatilities = {
        name: 1.0 / values["volatility"] for name, values in sleeves.items()
    }
    total = sum(inverse_volatilities.values())
    return {name: value / total for name, value in inverse_volatilities.items()}


def portfolio_return(weights, sleeves):
    """Return the weighted expected return."""
    return sum(weights[name] * sleeves[name]["expected_return"] for name in sleeves)


def portfolio_variance(weights, covariance):
    """Return w' * covariance * w, including every covariance term."""
    return sum(
        weights[first] * weights[second] * covariance[first][second]
        for first in weights for second in weights
    )


def portfolio_volatility(weights, covariance):
    """Return the square root of portfolio variance."""
    return sqrt(portfolio_variance(weights, covariance))


def reserve_eligible_weight(weights, eligible_sleeves):
    """Return the total weight assigned to reserve-eligible sleeves."""
    return sum(weights[name] for name in eligible_sleeves)


def meets_objective(expected_return, objective_return):
    """Return whether expected return reaches the objective."""
    return expected_return >= objective_return


def find_lowest_risk_mix(sleeves, correlations, objective_return,
                         eligible_sleeves, reserve_minimum, step=0.05):
    """Search long-only weight mixes and return the lowest-risk feasible result.

    The search evaluates allocations in equal ``step`` increments.  It returns
    a dictionary with weights and calculated measures, or ``None`` when no
    allocation reaches both the return objective and reserve minimum.
    """
    validate_correlations(correlations, sleeves)
    if not 0 < step <= 1:
        raise ValueError("Search step must be greater than 0 and no more than 1.")
    units = round(1.0 / step)
    if abs(units * step - 1.0) > 1e-9:
        raise ValueError("Search step must divide 100% exactly.")
    if not 0 <= reserve_minimum <= 1:
        raise ValueError("Reserve minimum must be between 0 and 1.")

    names = list(sleeves)
    unknown_eligible = set(eligible_sleeves) - set(names)
    if unknown_eligible:
        raise ValueError(f"Unknown reserve-eligible sleeve(s): {unknown_eligible}")
    covariance = covariance_matrix(sleeves, correlations)
    best = None

    def search(index, remaining, weight_units):
        nonlocal best
        if index == len(names) - 1:
            weight_units.append(remaining)
            weights = {
                name: units_for_name * step
                for name, units_for_name in zip(names, weight_units)
            }
            weight_units.pop()
            expected_return = portfolio_return(weights, sleeves)
            reserve_weight = reserve_eligible_weight(weights, eligible_sleeves)
            if expected_return + 1e-12 < objective_return:
                return
            if reserve_weight + 1e-12 < reserve_minimum:
                return
            volatility = portfolio_volatility(weights, covariance)
            if best is None or volatility < best["volatility"] - 1e-12:
                best = {
                    "weights": weights,
                    "expected_return": expected_return,
                    "volatility": volatility,
                    "reserve_weight": reserve_weight,
                }
            return
        for allocation in range(remaining + 1):
            weight_units.append(allocation)
            search(index + 1, remaining - allocation, weight_units)
            weight_units.pop()

    search(0, units, [])
    return best


def estimate_from_prices(source, last_36_months=False):
    """Estimate annualized return, volatility, and correlations from monthly prices.

    ``source`` may be a CSV path or a text file object.  The CSV must put
    ``Date`` first, use oldest observations first, and provide one positive
    price column per ticker.  Selecting ``last_36_months`` uses the last 36
    monthly returns (and therefore the final 37 price observations).
    """
    close_when_done = False
    if isinstance(source, (str, os.PathLike)):
        handle = open(source, newline="", encoding="utf-8")
        close_when_done = True
    else:
        handle = source
    try:
        rows = list(csv.DictReader(handle))
    finally:
        if close_when_done:
            handle.close()

    if not rows or not rows[0]:
        raise ValueError("Price CSV must contain a header and price rows.")
    headers = list(rows[0])
    if len(headers) < 3 or headers[0] != "Date":
        raise ValueError("Price CSV must have Date first and at least two ticker columns.")
    tickers = headers[1:]
    if len(tickers) > 6:
        raise ValueError("Use no more than six ticker columns for the 5-point search.")
    prices = {ticker: [] for ticker in tickers}
    for row_number, row in enumerate(rows, start=2):
        for ticker in tickers:
            try:
                price = float(row[ticker])
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"Invalid {ticker} price on CSV row {row_number}.") from error
            if price <= 0:
                raise ValueError(f"{ticker} price on CSV row {row_number} must be positive.")
            prices[ticker].append(price)
    if len(rows) < 3:
        raise ValueError("Price CSV needs at least three monthly prices.")

    monthly_returns = {
        ticker: [
            prices[ticker][index] / prices[ticker][index - 1] - 1.0
            for index in range(1, len(prices[ticker]))
        ]
        for ticker in tickers
    }
    if last_36_months:
        monthly_returns = {
            ticker: returns[-36:] for ticker, returns in monthly_returns.items()
        }
    observations = len(next(iter(monthly_returns.values())))
    if observations < 2:
        raise ValueError("Price CSV needs at least two monthly returns.")

    sleeves = {
        ticker: {
            "expected_return": mean(returns) * 12,
            "volatility": stdev(returns) * sqrt(12),
        }
        for ticker, returns in monthly_returns.items()
    }
    correlations = {}
    for first in tickers:
        correlations[first] = {}
        first_returns = monthly_returns[first]
        first_mean = mean(first_returns)
        first_deviation = sqrt(sum((value - first_mean) ** 2 for value in first_returns))
        for second in tickers:
            second_returns = monthly_returns[second]
            second_mean = mean(second_returns)
            second_deviation = sqrt(sum((value - second_mean) ** 2 for value in second_returns))
            if first == second:
                correlation = 1.0
            elif first_deviation == 0 or second_deviation == 0:
                correlation = 0.0
            else:
                numerator = sum(
                    (first_value - first_mean) * (second_value - second_mean)
                    for first_value, second_value in zip(first_returns, second_returns)
                )
                correlation = numerator / (first_deviation * second_deviation)
                correlation = max(-1.0, min(1.0, correlation))
            correlations[first][second] = correlation
    return sleeves, correlations


def alpha_vantage_monthly_prices(tickers, api_key, years=5):
    """Return a Lab-15-compatible CSV string from Alpha Vantage monthly data.

    The caller supplies an API key at runtime; this function never saves it.
    It keeps the most recent ``years * 12`` shared month-end observations,
    ordered oldest first, and uses Alpha Vantage's adjusted-close field.
    """
    normalized_tickers = [ticker.strip().upper() for ticker in tickers if ticker.strip()]
    if not 3 <= len(normalized_tickers) <= 6:
        raise ValueError("Enter from three to six comma-separated tickers.")
    if len(set(normalized_tickers)) != len(normalized_tickers):
        raise ValueError("Each ticker must appear only once.")
    if not api_key.strip():
        raise ValueError("Enter an Alpha Vantage API key.")
    if years < 3:
        raise ValueError("Request at least three years of monthly prices.")

    monthly_prices = {}
    for ticker in normalized_tickers:
        query = urlencode({
            "function": "TIME_SERIES_MONTHLY_ADJUSTED",
            "symbol": ticker,
            "apikey": api_key.strip(),
        })
        url = f"https://www.alphavantage.co/query?{query}"
        try:
            with urlopen(url, timeout=20) as response:
                payload = response.read().decode("utf-8")
        except (HTTPError, URLError, TimeoutError) as error:
            raise ValueError(f"Could not download {ticker} from Alpha Vantage: {error}") from error
        try:
            import json
            data = json.loads(payload)
        except ValueError as error:
            raise ValueError(f"Alpha Vantage returned unreadable data for {ticker}.") from error
        if "Error Message" in data:
            raise ValueError(f"Alpha Vantage does not recognize ticker {ticker}.")
        if "Note" in data or "Information" in data:
            message = data.get("Note", data.get("Information"))
            raise ValueError(f"Alpha Vantage request limit or plan restriction: {message}")
        series = data.get("Monthly Adjusted Time Series")
        if not series:
            raise ValueError(f"Alpha Vantage returned no monthly adjusted prices for {ticker}.")
        try:
            monthly_prices[ticker] = {
                date: float(values["5. adjusted close"])
                for date, values in series.items()
            }
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Alpha Vantage data for {ticker} lacks adjusted-close prices.") from error

    common_dates = set.intersection(*(set(prices) for prices in monthly_prices.values()))
    requested_months = years * 12
    dates = sorted(common_dates)[-requested_months:]
    if len(dates) < 37:
        raise ValueError("The selected tickers need at least 37 shared monthly observations.")
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["Date", *normalized_tickers])
    for date in dates:
        writer.writerow([date, *(monthly_prices[ticker][date] for ticker in normalized_tickers)])
    return output.getvalue()


def print_portfolio(name, weights, sleeves, covariance, objective_return):
    """Print a portfolio's requested performance and mandate information."""
    ordered_weights = " / ".join(f"{weights[sleeve] * 100:.1f}" for sleeve in sleeves)
    expected_return = portfolio_return(weights, sleeves)
    volatility = portfolio_volatility(weights, covariance)
    reserve_weight = reserve_eligible_weight(weights, RESERVE_ELIGIBLE)
    objective_result = "yes" if meets_objective(expected_return, objective_return) else "no"

    print(f"\n{name}")
    print(f"Weights (bills / 10-year / IG / equity): {ordered_weights}%")
    print(f"Expected return: {expected_return * 100:.2f}%")
    print(f"Volatility: {volatility * 100:.2f}%")
    print(f"Reserve-eligible: {reserve_weight * 100:.1f}%")
    print(f"Meets {objective_return * 100:.1f}% objective: {objective_result}")


def main():
    try:
        validate_correlations(CORRELATIONS, SLEEVES)
    except ValueError as error:
        print(f"Input error: {error}")
        return
    covariance = covariance_matrix(SLEEVES, CORRELATIONS)
    portfolios = {
        "Benchmark": benchmark_weights(SLEEVES),
        "Equal weight": equal_weight_weights(SLEEVES),
        "Inverse volatility": inverse_volatility_weights(SLEEVES),
    }
    for name, weights in portfolios.items():
        print_portfolio(name, weights, SLEEVES, covariance, OBJECTIVE_RETURN)


if __name__ == "__main__":
    main()
