"""Reconcile measured row populations without substituting an estimated NNZ."""
import json
from .measure import OUT
from .evidence import save


def read(name):
    return json.loads((OUT/(name+'.json')).read_text())


def tables():
    summary=[]
    counts=[]
    for size in ['Small','Medium','Full']:
        old=read(size+('_raw' if size=='Small' else '_blocks'))
        new=read(size+'_compact')
        assert old['identity']==new['identity']
        if size=='Full':
            baseline=json.loads((OUT.parent/'v301_casea_replay/model.json').read_text())
            assert baseline['identity']==new['identity'] and baseline['unmerged_terms']==new['raw_terms']
            assert baseline['rows']==new['raw_rows'] and baseline['variables']==new['variables']
        for family,n in new['raw_rows'].items():
            old_nnz=old['native_nnz'][family]
            merged=new['native_nnz'][family]
            assert old_nnz==new['raw_terms'][family]==merged+new['removed_terms'].get(family,0)
            deleted=new['removed_rows'].get(family,0)
            counts.append(dict(size=size,family=family,raw_rows=n,raw_terms=new['raw_terms'][family],
                       raw_nnz=old_nnz,combined_terms=new['raw_terms'][family]-old_nnz,
                       proven_redundant=deleted,compact_rows=n-deleted,compact_nnz=merged))
        for label,r in [('original',old),('compact',new)]:
            nnz=sum(r['native_nnz'].values())
            assert r.get('integer',r.get('native_vars'))==new['native_vars']
            summary.append(dict(size=size,mode=label,groups=new['groups'],vehicles=new['vehicles'],
                       integers=new['native_vars'],continuous=0,rows=r.get('rows',r.get('native_rows')),
                       native_nnz=nnz,nnz_payload_MiB=round(nnz*12/2**20,2),
                       peak_process_MiB=r['peak_process_MiB'],seconds=r['seconds'],
                       blocks=r.get('blocks',1),whole_matrix='blocks' not in r))
    save('scale.csv',summary)
    save('families.csv',counts)


if __name__=='__main__':
    tables()
