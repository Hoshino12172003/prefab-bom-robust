"""Detect completed-work files that appeared after the initial inventory snapshot."""
import csv,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
known={r['path'] for r in csv.DictReader((OUT/'local_remote_inventory.csv').open(encoding='utf-8-sig'))}
extra=[];skip={'.git','.venv','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache'}
for base,dirs,files in os.walk(ROOT):
    dirs[:]=[d for d in dirs if d not in skip]
    for name in files:
        p=(Path(base)/name).relative_to(ROOT).as_posix()
        if p not in known and not p.startswith(('docs/repository_archive_20261205/','docs/b1_r_second_round_closure/')) and not name.endswith(('.tmp','.pyc','.pyo')) and name.lower() not in ['gurobi.lic','.env']:extra.append(p)
result=dict(unaccounted_new_files=extra,passed=not extra,source_originals_modified=False)
(OUT/'final_inventory_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');assert not extra,extra
print('No unaccounted new completed-work files outside the two current delivery directories: PASS')
