"""Rebuild the candidate list in memory. No dispatch or authorization."""
import json
from hashlib import sha256
from pathlib import Path

from ..adapter import ROOT
from ..direct_preflight import semantic_hash
from .inputs import CONFIG, restricted


def manifest():
    config = json.loads(CONFIG.read_text(encoding="utf8"))
    folder = Path(__file__).resolve().parent
    files = sorted([CONFIG, *folder.glob("*.py"), *folder.parent.glob("*.py"),
                    ROOT/"docs/v301_phase2/V301_PHASE2_FORMULA_CONVENTION.json",
                    ROOT/"experiments/configs/v301_caseB_parameter_scenarios_v1.json"])
    hashes = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in files}
    calls = []
    for k in config["k"]:
        for domain in config["domains"]:
            data = restricted(k,domain)
            identity = semantic_hash([data.identity(),config["mode"],None,None])
            for level in (1,2,3):
                calls.append(dict(id=f"K{k}-{domain}-L{level}",k=k,domain=domain,
                                  level=level,identity=identity,
                                  previous=calls[-1]["id"] if level>1 else None))
    return dict(execution_authorized=False, configuration=config["id"], sources=hashes,
                mode=config["mode"], main=calls, fixed_scenario=[], ranges=[], post_cost=[],
                counterfactual=[], ceiling=len(calls))


if __name__=="__main__":
    print(json.dumps(manifest(),indent=2))
