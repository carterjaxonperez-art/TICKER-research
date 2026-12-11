OpenAI Codex assisted with source inspection, code, tests and this draft.

The student owns the analysis and final decision after independent review. This project is educational, not investment advice.

# Capital Decision Lab: connecting a valuation to a portfolio decision

*Draft for student review. The prototype is incomplete and is not ready for investment decisions or publication as a finished product.*

A valuation is a starting point for a portfolio decision. It can help an analyst ask what a business might be worth under a set of assumptions. But an investment committee also needs to understand how much it can hold, what funds the purchase, and how a bad scenario affects the rest of the portfolio. A company may look attractive on its own and still be an inappropriate addition to a particular mandate.

Capital Decision Lab is an effort to connect those questions. The current prototype combines a Tesla corporate-finance model from earlier coursework with portfolio and mandate concepts from the investment-management project. The Tesla work contributed operating scenarios and discounted cash flow calculations. The portfolio work contributed historical benchmark calculations and a framework for reviewing allocation constraints. The purpose is not to produce a single automatic stock pick. It is to make the assumptions and decision boundaries visible.

The corporate model begins with reported historical operating figures and makes proposed forecasts of revenue, margins, capital spending, and working capital. It converts those forecasts into unlevered free cash flow and discounts them to produce scenario values. Those scenarios are conditional. They depend on the assumptions, the quality and timing of the underlying data, and the treatment of cash, debt, and shares.

The portfolio side consumes a structured valuation result. In a specified stress scenario, the model combines the security's estimated scenario change with assumptions for existing holdings and the asset that would fund a purchase. A proposed position cap, reserve requirement, and total stress-loss budget can restrict an allocation. A test using invented values demonstrates the interaction: even an attractive standalone valuation can be restricted by the portfolio risk budget. That test is an illustration of the logic, not evidence that any real investment is attractive.

AI has a narrower role. The assumption challenger is designed to interpret a supplied financial excerpt and propose a bounded change to an operating assumption. A response must follow a schema, identify a source, include an exact excerpt, and pass numeric and parameter checks. The analyst must inspect the evidence and approve any change. The application then recalculates using deterministic finance functions. Those checks cannot establish that a source is authentic or that the AI's interpretation is correct; the human reviewer must do that work.

One useful finding from development came from comparing the retained Tesla inputs with the company's annual filing. The prior model's share figure matched a dated count of shares outstanding, but it had not been established as an appropriate diluted count for the valuation. The historical CSV also contained an R&D figure that differed from the filing. Those findings are reasons to reconcile the data, not reasons to claim that the corrected model is already complete.

The prototype currently defers both the investment action and the system-use decision. Its retained historical price, forecast timing, share count, and enterprise-to-equity bridge are not yet sufficiently aligned. Portfolio look-through, liquidity, and turnover also need more work. An automated test passing does not resolve these gaps. A genuine AI challenge and the student's independently authored locked prediction remain outstanding.

The intended application is a transparent decision-support workflow for an analyst or committee: inspect assumptions, understand the effect of a scenario, and see when constraints block a position. Before that use is justified, the project needs an independently reconciled data snapshot, a properly timed valuation, additional tests, and a clean-environment reproduction. The final recommendation belongs to the student after review. The prototype is not a live market-monitoring service and is not investment advice.

Future work could improve source capture, mandate coverage, scenario design, and monitoring. Those features would be useful only if they remain traceable and do not hide uncertainty behind a polished dashboard. The strongest outcome is a decision the analyst can explain and defend, including when the appropriate answer is to wait for better evidence.
