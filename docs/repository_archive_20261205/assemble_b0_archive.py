"""Verify/reassemble public ZIP transport parts without importing research code."""
import argparse,csv,hashlib,json
from collections import defaultdict
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--repository-root',type=Path,default=Path(__file__).resolve().parents[2]);parser.add_argument('--output-directory',type=Path)
a=parser.parse_args();root=a.repository_root.resolve();groups=defaultdict(list)
for r in csv.DictReader((root/'archives/20261205/b0/transport_parts.csv').open(encoding='utf-8-sig')):groups[r['virtual_zip']].append(r)
if a.output_directory:
    target=a.output_directory.resolve()
    if target.exists():raise ValueError('Output directory must be new; never overwrite a certified workspace.')
    target.mkdir(parents=True)
for virtual,rr in groups.items():
    h=hashlib.sha256();handle=None
    if a.output_directory:handle=(target/Path(virtual).name).open('xb')
    try:
        for i,r in enumerate(sorted(rr,key=lambda r:int(r['part'])),1):
            assert int(r['part'])==i and r['zip_sha256']==rr[0]['zip_sha256']
            p=(root/r['path']).resolve();assert p.is_relative_to(root)
            body=p.read_bytes();assert len(body)==int(r['bytes']) and hashlib.sha256(body).hexdigest()==r['sha256']
            h.update(body)
            if handle:handle.write(body)
    finally:
        if handle:handle.close()
    assert h.hexdigest()==rr[0]['zip_sha256'],virtual
print(json.dumps(dict(verified_zip_archives=len(groups),verified_parts=sum(map(len,groups.values())),written=bool(a.output_directory),Gurobi_initializations=0,optimize_calls=0)))
