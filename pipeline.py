"""Single development calculation path shared by dashboard and export."""
from datetime import date
from dataclasses import asdict
from .corporate_finance import run_scenarios
from .integration import Valuation, assess

AS_OF = date(2026, 10, 16)
PRICE = 354.72
SNAPSHOT = 'legacy-tsla-2026-10-16-provisional'


def calculate(base, weights, vt_shock, max_position, loss_budget, min_reserve):
    scenarios = run_scenarios(base)
    v = Valuation('TSLA', AS_OF, PRICE, *(scenarios[x][1]['per_share'] for x in ('bear','base','bull')),
                  SNAPSHOT, 'unverified')
    shocks = {'TSLA': v.returns()['bear'], 'BIL': 0., 'VT': vt_shock}
    portfolio = assess(v, weights, shocks, 'BIL', max_position, loss_budget, min_reserve, ('BIL',), AS_OF)
    return dict(valuation=asdict(v), scenarios=scenarios, portfolio=portfolio,
                inputs=dict(weights=weights, vt_shock=vt_shock, max_position=max_position,
                            loss_budget=loss_budget, min_reserve=min_reserve),
                system_verdict='DEFER', version='0.1-development')
