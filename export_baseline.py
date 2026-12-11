"""Export the ordinary development baseline, not the locked experiment."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.legacy_corporate import BASE
from src.pipeline import calculate

result=calculate(BASE, {'TSLA':0.,'BIL':.4,'VT':.6}, -.1, .08, .10, .03)
target=Path(__file__).resolve().parents[1]/'outputs'/'development-baseline.json'
target.parent.mkdir(exist_ok=True)
target.write_text(json.dumps(result,indent=2,default=str)+'\n',encoding='utf-8')
print(f'Wrote {target}')
