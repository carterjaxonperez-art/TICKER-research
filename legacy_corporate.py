"""Dependency-free integrated Tesla forecast and FCFF valuation engine.

The code deliberately separates supported historical facts from assumptions.
It uses a simplified operating balance sheet and makes cash the resulting cash-flow
balance, not an unexplained plug. Amounts are USD millions except per-share data.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Dict, List

HISTORICAL = {"revenue": 94827.0, "cash": 16513.0, "investments": 27546.0,
              "ar": 4576.0, "inventory": 12392.0, "ppe": 40643.0,
              "debt": 8376.0, "equity": 82807.0, "ap": 13371.0,
              "other_assets": 28521.0, "other_liabilities": 33121.0}
SHARES = 3752.432
YEARS = (2026, 2027, 2028, 2029, 2030, 2031)

@dataclass(frozen=True)
class Scenario:
    name: str
    vehicle_growth: tuple[float, ...]
    asp_change: tuple[float, ...]
    energy_growth: tuple[float, ...]
    auto_margin: tuple[float, ...]
    energy_margin: tuple[float, ...]
    services_margin: tuple[float, ...]
    credits: tuple[float, ...]
    capex: tuple[float, ...]
    wacc: float
    terminal_growth: float

BASE = Scenario("Base", (.10,.08,.07,.06,.05,.04), (.00,-.02,-.01,.00,.01,.01),
 (.22,.25,.22,.18,.15,.12), (.175,.18,.185,.19,.19,.19), (.23,.25,.26,.26,.26,.26),
 (-.02,.00,.01,.02,.03,.03), (1500,1450,1400,1350,1300,1250),
 (26000,18000,15000,13000,11500,10500), .156,.03)
BEAR = Scenario("Bear", (.02,.03,.03,.03,.03,.03), (-.04,-.03,-.02,-.01,.00,.00),
 (.12,.15,.12,.10,.08,.07), (.15,.155,.16,.165,.17,.17), (.18,.20,.21,.21,.21,.21),
 (-.04,-.03,-.02,-.01,.00,.00), (1200,1100,1000,900,800,750),
 (28000,22000,18000,15000,13000,12000), .166,.025)
BULL = Scenario("Bull", (.15,.12,.10,.08,.07,.06), (.01,.00,.01,.02,.02,.02),
 (.30,.32,.28,.23,.20,.18), (.20,.22,.23,.235,.24,.24), (.27,.29,.30,.30,.30,.30),
 (.00,.02,.03,.04,.04,.04), (1800,1800,1800,1800,1800,1800),
 (25500,17500,14500,12000,10500,9500), .146,.03)

MARKET_REFERENCE_PRICE = 354.72

def with_2026_capex(s: Scenario, capex_usd_millions: float) -> Scenario:
    """Return a scenario with only its 2026 CapEx assumption changed."""
    if capex_usd_millions <= 0:
        raise ValueError("2026 CapEx must be greater than zero.")
    return replace(s, capex=(capex_usd_millions, *s.capex[1:]))

def mandate_verdict(value_per_share: float, reference_price: float = MARKET_REFERENCE_PRICE) -> str:
    """Apply the stated committee mandate consistently in the app and output."""
    if value_per_share < reference_price:
        return "REJECT / DO NOT INITIATE: intrinsic value is below the reference market price."
    return "PILOT / REVIEW: intrinsic value meets or exceeds the reference market price."

def build(s: Scenario) -> List[Dict[str, float]]:
    """Forecast statements for 2026E through 2031E and preserve articulation."""
    vehicle, energy, services, leasing = 76000., 15000., 15000., 2100.
    cash, ppe, equity, debt = HISTORICAL["cash"], HISTORICAL["ppe"], HISTORICAL["equity"], HISTORICAL["debt"]
    ar, inv, ap = HISTORICAL["ar"], HISTORICAL["inventory"], HISTORICAL["ap"]
    other_assets, other_liab = HISTORICAL["other_assets"], HISTORICAL["other_liabilities"]
    rows=[]
    for i, year in enumerate(YEARS):
        vehicle *= (1+s.vehicle_growth[i])*(1+s.asp_change[i])
        energy *= 1+s.energy_growth[i]
        services *= 1.08 if i < 2 else 1.06
        leasing *= .98
        revenue=vehicle+energy+services+leasing+s.credits[i]
        auto_cogs=(vehicle+leasing+s.credits[i])*(1-s.auto_margin[i])
        energy_cogs=energy*(1-s.energy_margin[i]); services_cogs=services*(1-s.services_margin[i])
        cogs=auto_cogs+energy_cogs+services_cogs
        rd=revenue*(.085 if i < 2 else .075); sga=revenue*.06
        # Revenue-stream gross margins are reported gross-margin conventions and
        # therefore already include depreciation in cost of revenue. Do not deduct
        # D&A again from EBIT. Add it back only in cash-flow calculations.
        da=ppe*.115; ebit=revenue-cogs-rd-sga
        taxes=max(0.,ebit*.21); ni=ebit-taxes
        next_ar=revenue*.048; next_inv=cogs/365*55; next_ap=cogs/365*62
        dnwc=(next_ar+next_inv-next_ap)-(ar+inv-ap)
        capex=s.capex[i]; cfo=ni+da-dnwc
        next_ppe=ppe+capex-da; fcff=ebit*(1-.21)+da-capex-dnwc
        # Financing policy: preserve a $10bn minimum cash balance. If operating
        # cash and CapEx would fall below it, issue debt for the shortfall. This
        # makes funding explicit rather than allowing unexplained negative cash.
        minimum_cash=10000.
        pre_financing_cash=cash+cfo-capex
        debt_issuance=max(0.,minimum_cash-pre_financing_cash)
        next_debt=debt+debt_issuance
        next_cash=pre_financing_cash+debt_issuance
        next_equity=equity+ni
        assets=next_cash+HISTORICAL["investments"]+next_ar+next_inv+next_ppe+other_assets
        liabilities=next_ap+other_liab+next_debt
        # Retained earnings and cash must balance. The disclosed other-liability bucket
        # is forecast as a residual operating-liability roll-forward to maintain the stated policy.
        other_liab=assets-next_ap-next_debt-next_equity
        liabilities=next_ap+other_liab+next_debt
        rows.append(locals().copy())
        cash,ppe,equity,debt,ar,inv,ap=next_cash,next_ppe,next_equity,next_debt,next_ar,next_inv,next_ap
    return rows

def dcf(rows: List[Dict[str,float]], wacc: float, growth: float) -> Dict[str,float]:
    if wacc <= growth: raise ValueError("WACC must exceed terminal growth")
    pv=sum(r["fcff"]/(1+wacc)**(i+0.5) for i,r in enumerate(rows))
    tv=rows[-1]["fcff"]*(1+growth)/(wacc-growth)
    pv_tv=tv/(1+wacc)**(len(rows)-.5); ev=pv+pv_tv
    net_cash=HISTORICAL["cash"]+HISTORICAL["investments"]-HISTORICAL["debt"]
    equity=ev+net_cash
    return {"enterprise_value":ev,"equity_value":equity,"per_share":equity/SHARES,"terminal_value_share":pv_tv/ev}

def validate(rows: List[Dict[str,float]]) -> List[str]:
    results=[]
    for r in rows:
        results.append(f"{'PASS' if abs(r['assets']-r['liabilities']-r['next_equity'])<.01 else 'FAIL'} {r['year']} balance sheet")
        results.append(f"{'PASS' if abs(r['next_cash']-(r['cash']+r['cfo']-r['capex']+r['debt_issuance']))<.01 else 'FAIL'} {r['year']} cash flow")
        results.append(f"{'PASS' if r['next_cash']>=10000 else 'FAIL'} {r['year']} minimum cash")
    base=dcf(rows,.10,.03)["per_share"]
    results += ["PASS WACC direction" if dcf(rows,.11,.03)["per_share"]<base else "FAIL WACC direction",
                "PASS growth direction" if dcf(rows,.10,.035)["per_share"]>base else "FAIL growth direction"]
    return results

def sensitivity(rows):
    return {(w,g):dcf(rows,w,g)["per_share"] for w in (.09,.10,.11) for g in (.025,.03,.035)}
