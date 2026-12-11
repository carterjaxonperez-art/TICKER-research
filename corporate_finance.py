"""Repaired operating forecast adapted from the preserved Tesla coursework.

Millions of USD and millions of shares except per-share prices. The retained
snapshot is provisional; it is unsuitable for an actual investment decision.
"""
from dataclasses import replace
from math import isfinite
from .legacy_corporate import BASE, BEAR, BULL, HISTORICAL, SHARES, YEARS


def forecast(scenario):
    """Start at reported FY2025 revenue, then apply each forecast year once."""
    sequences = (scenario.vehicle_growth, scenario.asp_change, scenario.energy_growth,
                 scenario.auto_margin, scenario.energy_margin, scenario.services_margin,
                 scenario.credits, scenario.capex)
    if any(len(x) != len(YEARS) for x in sequences):
        raise ValueError("Each operating assumption needs six annual values")
    if any(not isfinite(x) for seq in sequences for x in seq):
        raise ValueError("All assumptions must be finite")
    if any(x < 0 for x in scenario.capex + scenario.credits) or any(not 0 <= x <= 1 for x in scenario.auto_margin + scenario.energy_margin) or any(not -1 <= x <= 1 for x in scenario.services_margin):
        raise ValueError("Invalid capex or gross margin")
    if any(x <= -1 for x in scenario.vehicle_growth + scenario.asp_change + scenario.energy_growth):
        raise ValueError("Growth and price changes must exceed -100%")
    vehicle, energy, services, leasing = 65821., 12771., 12530., 1712.
    ar, inventory, payable, ppe = HISTORICAL['ar'], HISTORICAL['inventory'], HISTORICAL['ap'], HISTORICAL['ppe']
    rows = []
    for i, year in enumerate(YEARS):
        vehicle *= (1+scenario.vehicle_growth[i])*(1+scenario.asp_change[i])
        energy *= 1+scenario.energy_growth[i]
        services *= 1.08 if i < 2 else 1.06
        leasing *= .98
        revenue = vehicle + energy + services + leasing + scenario.credits[i]
        cogs = (vehicle+leasing+scenario.credits[i])*(1-scenario.auto_margin[i]) + energy*(1-scenario.energy_margin[i]) + services*(1-scenario.services_margin[i])
        ebit = revenue - cogs - revenue*(.085 if i < 2 else .075) - revenue*.06
        da = ppe*.115
        next_ar, next_inventory, next_payable = revenue*.048, cogs/365*55, cogs/365*62
        delta_nwc = (next_ar+next_inventory-next_payable)-(ar+inventory-payable)
        capex = scenario.capex[i]
        # Tax shield assumes immediate usability of losses; this is provisional.
        fcff = ebit*(1-.21)+da-capex-delta_nwc
        rows.append(dict(year=year, revenue=revenue, ebit=ebit, tax_rate=.21,
                         da=da, capex=capex, delta_nwc=delta_nwc, fcff=fcff))
        ar, inventory, payable, ppe = next_ar, next_inventory, next_payable, ppe+capex-da
        if ppe < 0:
            raise ValueError("Forecast implies negative net PP&E")
    return rows


def dcf(rows, wacc, growth, cash, investments, debt, shares):
    if not rows or not all(isfinite(x) for x in (wacc, growth, cash, investments, debt, shares)):
        raise ValueError("Missing or non-finite valuation inputs")
    if wacc <= growth or wacc <= -1 or growth <= -1 or min(cash, investments, debt) < 0 or shares <= 0:
        raise ValueError("Invalid discount, terminal growth, bridge or shares")
    # End-of-year convention: terminal cash flow occurs at the end of year N.
    flows = [r['fcff'] for r in rows]
    if any(not isfinite(x) for x in flows):
        raise ValueError("Non-finite FCFF")
    terminal = flows[-1]*(1+growth)/(wacc-growth)
    pv_flows = sum(f/(1+wacc)**(i+1) for i, f in enumerate(flows))
    pv_terminal = terminal/(1+wacc)**len(flows)
    ev = pv_flows+pv_terminal
    equity = ev+cash+investments-debt
    return dict(pv_flows=pv_flows, terminal=terminal, pv_terminal=pv_terminal,
                enterprise_value=ev, cash=cash, investments=investments,
                debt=debt, equity_value=equity, shares=shares, per_share=equity/shares)


def run_scenarios(base=BASE):
    results = {}
    for s in (BEAR, base, BULL):
        rows = forecast(s)
        results[s.name.lower()] = (rows, dcf(rows, s.wacc, s.terminal_growth,
            HISTORICAL['cash'], HISTORICAL['investments'], HISTORICAL['debt'], SHARES))
    return results
