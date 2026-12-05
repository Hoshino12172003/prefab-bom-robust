import ast
from pathlib import Path
import pytest
from prefab_b0_risk_exposure.certification import certify_witness
from prefab_b0_mechanism.execution.certification import certify_witness as frozen


def test_original_certificate_body_preserved_except_allowlist():
    a=ast.parse(Path('src/prefab_b0_mechanism/execution/certification.py').read_text(encoding='utf-8'))
    b=ast.parse(Path('src/prefab_b0_risk_exposure/certification.py').read_text(encoding='utf-8'))
    def clean(tree):
        f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='certify_witness')
        start=next(i for i,n in enumerate(f.body) if 'RSP_C_NORMAL_BATTERY_CREDIT' in ast.unparse(n))
        if 'addition = ' in ast.unparse(f.body[start-1]):start-=1
        stop=next(i for i,n in enumerate(f.body) if 'RSP_C_BATTERY_EXTERNAL_ENTRY' in ast.unparse(n))
        f.body[start:stop]=[]
        return ast.dump(f,include_attributes=False)
    assert clean(a)==clean(b)


def test_direct_unchanged_except_guard_and_imports():
    a=Path('src/prefab_b0_parametric/direct.py').read_text(encoding='utf-8')
    b=Path('src/prefab_b0_risk_exposure/direct.py').read_text(encoding='utf-8')
    assert a[a.index('    model = LinearModel'):]==b[b.index('    model = LinearModel'):]


def test_nominal_replays_identically():
    import json,gzip
    root=Path('docs/phase22_b0_automotive_anchor_validation');r=Path(json.loads((root/'run_identity.json').read_text(encoding='utf-8'))['run_root'])
    archive=next((r/'attempts').glob('OPT_003_*'))
    def read(n):
        with gzip.open(archive/n,'rt',encoding='utf-8') as f:return json.load(f)
    c=read('context.json.gz');raw=read('primary_service.raw.json.gz');aliases=read('variable_aliases.json.gz')['columns'];v={k:round(raw['snapshot']['values'][a]) for k,a in aliases.items()}
    assert certify_witness(c,v)==frozen(c,v)
    c['diagnostic_initial_addition']=1;c['diagnostic_scope']='WRONG'
    with pytest.raises(ValueError):certify_witness(c,v)
