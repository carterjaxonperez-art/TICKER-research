from datetime import date
import pytest
from src.integration import Valuation, assess

D = date(2026, 10, 16)


def example(quality="verified"):
    return Valuation("TSLA", D, 100, 50, 150, 200, "synthetic-test", quality)


def evaluate(v, **overrides):
    args = dict(weights={"TSLA": 0, "BIL": .4, "VT": .6},
                shocks={"TSLA": -.5, "BIL": 0, "VT": -.1}, funding="BIL",
                max_position=.08, loss_budget=.07, min_reserve=.03,
                reserve_assets=("BIL",), valuation_date=D)
    args.update(overrides)
    return assess(v, **args)


def test_cross_component_constraint():
    # Existing stress loss 6%; only 1% risk remains. Each 1% TSLA costs
    # 0.5% of portfolio value in the scenario: 2% maximum position.
    result = evaluate(example())
    assert result["binding"] == "stress budget"
    assert result["maximum_weight"] == pytest.approx(.02)
    assert result["candidate_loss"] == pytest.approx(.07)
    assert result["security_contribution"] == pytest.approx(-.01)


def test_shared_input_mismatch_fails_closed():
    with pytest.raises(ValueError, match="does not match"):
        evaluate(example(), shocks={"TSLA": -.4, "BIL": 0, "VT": -.1})


def test_unverified_data_blocks_action():
    assert evaluate(example("unverified"))["action"] == "DEFER"


def test_attractive_valuation_cannot_override_position_limit():
    result = evaluate(example(), max_position=0)
    assert result["action"] == "WATCH / MANDATE RESTRICTED"
    assert result["maximum_weight"] == 0


def test_negative_equity_value_is_capped_at_total_equity_loss():
    assert Valuation("TSLA", D, 100, -10, 20, 30, "x", "verified").returns()["bear"] == -1


@pytest.mark.parametrize("bad", [-1, 0, float("nan")])
def test_bad_price_rejected(bad):
    with pytest.raises(ValueError):
        Valuation("TSLA", D, bad, 50, 150, 200, "x", "verified")


def test_bad_weights_rejected():
    with pytest.raises(ValueError):
        evaluate(example(), weights={"TSLA": 0, "BIL": .4, "VT": .5})


def test_duplicate_reserve_assets_are_rejected():
    with pytest.raises(ValueError):
        evaluate(example(), reserve_assets=('BIL','BIL'))
