# Self-performed isolated-environment check

Date: 2026-12-10. Windows; Python 3.13.17. Performed by OpenAI Codex in the existing project folder, not by another person and not from a clean clone.

Commands and observations:

1. `py -3.13 -m venv .cold-test` succeeded using the installed interpreter outside the sandbox.
2. `.\.cold-test\Scripts\python.exe -m pip install -r requirements.txt` initially failed inside the sandbox with `Access is denied` to the base interpreter. It succeeded after approved access outside the sandbox. The isolated environment reported Streamlit 1.68.0, pandas 2.3.3, and pytest 9.2.0.
3. `.\.cold-test\Scripts\python.exe -m pytest -q -p no:cacheprovider tests` returned `25 passed in 0.08s`.
4. Streamlit `AppTest.from_file('app.py', default_timeout=45).run()` in that environment reported `App exceptions: 0` and `App errors: []`. The framework emitted a bare-mode ScriptRunContext warning. This is an automated in-process check; it does not prove visual correctness or every interactive workflow.

Limitations: the project folder was not a Git clone, no second person performed this check, PowerShell activation was not tested, and the locked changed-input scenario and live Purdue API were not run. The data and financial limitations in `validation-and-ai-use.md` remain unresolved. The ignored `.cold-test/` environment must not be committed.
