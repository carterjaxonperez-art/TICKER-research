# Validation and AI use — INCOMPLETE

OpenAI Codex assisted with source inspection, code and tests. The student must independently review the analysis and make the final decision. Educational use only; not investment advice.

## Boundary and source

This development snapshot uses FY2025 Tesla reported figures and the prior project's historical 2026-10-16 price. [Tesla's 2025 10-K](https://www.sec.gov/Archives/edgar/data/1318605/000162828026003952/tsla-20251231.htm) confirms revenue and segment figures, but the retained source register and all bridge values still require full reconciliation. The share proxy is the January 23, 2026 shares outstanding, not verified diluted shares. The original snapshot's price and retrieval evidence need independent preservation. Full-year 2026 cash flows discounted from year-end are not aligned to the October 2026 quote. These are critical failures for actual valuation use. The [portfolio data card](../data/portfolio-data-card.md) discloses the retained adjusted-price window and missing retrieval date.

The model adapts `personal-project/TESLA_FIN439_PROJECT1/model/engine.py` and uses the Project 2 stress and mandate concepts. The original engines are preserved under `src/legacy_*`; the [baseline inventory](reuse-inventory.md) records their provenance. FCFF uses EBIT × (1 − 21%) + D&A − CapEx − increase in net working capital. The tax shield is assumed immediately usable even when EBIT is negative. Terminal value is discounted at forecast year end. The bridge adds FY2025 cash and investments and subtracts debt, but other claims are not reconciled. These assumptions are provisional and require student review.

## Executed checks

| ID | Purpose and method | Actual result and evidence | Status and implication |
|---|---|---|---|
| BASE-1 | Original Project 2 tests, `py -3.13 -m pytest -q -p no:cacheprovider` | 7 passed in 7.80s on 2026-12-10; see baseline inventory | PASS for prior test suite, not proof of investment validity |
| BASE-2 | Reproduce original Tesla `build`/`dcf` | Bear/base/bull -1.9371/9.9011/30.3573 per share | PASS reproduction; original assumptions remain defective |
| CAP-1 | Run `py -3.13 -m pytest -q -p no:cacheprovider tests` | 25 passed in 0.08s on 2026-12-10; `tests/` | PASS for implemented tests only |
| DCF-1 | Hand-check one-period FCFF 10, WACC 10%, terminal growth 0%, cash 5, investments 2, debt 3, shares 4 | Terminal 100, EV 100, equity 104, value 26; `tests/test_corporate_ai.py` | PASS known-answer example |
| INT-1 | Synthetic attractive valuation constrained by stress budget | Existing portfolio loss 6%; 7% total limit restricts position to 2%; `tests/test_integration.py` | PASS; a security contribution differs from total portfolio loss |
| INT-2 | Mismatched shared TSLA shock | Raises error; `tests/test_integration.py` | PASS; no silent continuation |
| AI-1 | Invalid schema, evidence, stale inputs, prohibited mandate parameter, unit, range and injection attempt | Test cases passed; `tests/test_corporate_ai.py` | PASS for these checks only; textual truth remains a human verification task |
| UI-1 | Streamlit AppTest | Zero exceptions at startup on 2026-12-10; no visual inspection | PASS startup only |
| COLD-1 | New isolated environment in existing folder | Dependencies installed, 25 tests passed, app test harness had zero exceptions/errors; [record](cold-run-record.md) | PARTIAL; not a clean clone, independent user, or full interactive check |
| AI-LIVE | Purdue API and genuine human challenge | Not run; no model output or human disposition has been preserved | BLOCKED on genuine interaction and student review |

No student-authored prediction, human verification, API result, peer review, recorded video or final decision is implied by these tests. Missing tests include full-period timing, market-data reconstruction, portfolio look-through, turnover/liquidity, independent full-model reconciliation, detailed operating sensitivities, API failure mocks and full clean-environment execution. Software cannot prove that quoted evidence supports the AI's interpretation or that source text is authentic.

## Locked Changed-Input Record — INCOMPLETE

Before the official experiment, disable all AI assistance. Independently select the input and write your own prediction, reasoning and expected investment effect in this section. Record the timestamp and original and changed values with units. Commit and push that record to GitHub **before** running anything. Record the immutable pre-run commit link. Then, with AI still disabled, execute `python scripts/locked_run.py --parameter <your-parameter> --value <your-value> --output <new-file.json>`. This mechanism does not verify that your pre-run commit exists; you must check it. Preserve the output, actual direction, decision effect, your reconciliation, failure diagnosis or explanation for no decision change, and limitations. Do not amend or backdate the pre-run commitment.

Student-authored prediction: **INCOMPLETE**  
Prediction timestamp: **INCOMPLETE**  
Selected input and original/changed values and units: **INCOMPLETE**  
Expected direction, decision effect and reasoning: **INCOMPLETE**  
Immutable pre-run GitHub commit: **INCOMPLETE**  
Actual before/after, direction and decision effect: **INCOMPLETE**  
Student reconciliation, diagnosis and limitations: **INCOMPLETE**

## Genuine challenged AI output — INCOMPLETE

Preserve the exact prompt, original response, tool/model, interaction date, consequential claim, primary-source verification, your disposition and its decision effect. A schema-valid proposal is not proof of a true claim. The manual route is a pasted genuine response, not an API call; its original interaction date and model must be entered accurately. No such challenge has yet been documented.
