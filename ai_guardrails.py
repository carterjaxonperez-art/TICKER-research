"""Schema and evidence checks; passing is not independent source verification."""
import json
from dataclasses import replace
from math import isfinite

FIELDS = {'issue','source_id','excerpt','parameter','existing','proposed','unit','rationale','uncertainty','verification'}
RULES = {'auto_margin_2026': ('fraction', 0., .5), 'capex_2026': ('USD millions', 0., 50000.)}


def validate(raw, source_id, excerpt, scenario):
    if not source_id.strip() or not excerpt.strip():
        raise ValueError('A source identifier and source excerpt are required')
    try:
        obj = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        raise ValueError('Response must be a JSON object') from None
    if not isinstance(obj, dict) or set(obj) != FIELDS:
        raise ValueError('Response fields do not match the required schema')
    for field in ('issue','source_id','excerpt','parameter','unit','rationale','uncertainty','verification'):
        if not isinstance(obj[field], str) or not obj[field].strip():
            raise ValueError('Required text is missing')
    if obj['source_id'] != source_id or len(obj['excerpt'].strip()) < 12 or obj['excerpt'] not in excerpt:
        raise ValueError('Source ID or exact supporting excerpt is invalid')
    parameter = obj['parameter']
    if parameter not in RULES:
        raise ValueError('Parameter is not permitted')
    unit, low, high = RULES[parameter]
    if obj['unit'] != unit:
        raise ValueError('Unit mismatch')
    for field in ('existing','proposed'):
        n = obj[field]
        if isinstance(n, bool) or not isinstance(n, (int, float)) or not isfinite(n):
            raise ValueError('Assumptions must be finite numbers')
    current = scenario.auto_margin[0] if parameter == 'auto_margin_2026' else scenario.capex[0]
    if abs(obj['existing']-current)>1e-9:
        raise ValueError('Stale existing assumption')
    if not low <= obj['proposed'] <= high or obj['proposed'] == current:
        raise ValueError('Proposed value is outside bounds or unchanged')
    if scenario.wacc <= scenario.terminal_growth:
        raise ValueError('Invalid WACC and terminal growth')
    return obj


def apply_approved(obj, scenario):
    """Call only after explicit human approval; no execution of model text."""
    if obj['parameter'] == 'auto_margin_2026':
        return replace(scenario, auto_margin=(obj['proposed'], *scenario.auto_margin[1:]))
    if obj['parameter'] == 'capex_2026':
        return replace(scenario, capex=(obj['proposed'], *scenario.capex[1:]))
    raise ValueError('Parameter not permitted')
