"""AI-off deterministic experiment; student supplies values after pre-run commit."""
import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.legacy_corporate import BASE
from src.pipeline import calculate

parser=argparse.ArgumentParser(description='Run only after the student writes and pushes the AI-off prediction.')
parser.add_argument('--parameter', choices=['auto_margin_2026','capex_2026'], required=True)
parser.add_argument('--value', type=float, required=True)
parser.add_argument('--output', required=True, help='New output file; existing files are not overwritten')
args=parser.parse_args()
if args.parameter == 'auto_margin_2026':
    changed=replace(BASE,auto_margin=(args.value,*BASE.auto_margin[1:]))
else:
    changed=replace(BASE,capex=(args.value,*BASE.capex[1:]))
inputs=({'TSLA':0.,'BIL':.4,'VT':.6},-.1,.08,.10,.03)
out={'parameter':args.parameter,'changed_value':args.value,
     'before':calculate(BASE,*inputs),'after':calculate(changed,*inputs)}
with open(args.output,'x',encoding='utf-8') as handle:
    json.dump(out,handle,indent=2,default=str)
