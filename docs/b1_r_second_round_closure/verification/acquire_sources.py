"""Legal original-source attempts only. Existing originals are reused, not downloaded again."""
import concurrent.futures,hashlib,json,subprocess,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1];E=OUT/'evidence/literature'
E.mkdir(parents=True,exist_ok=True)
URLS={
 'FORD_THESIS':'https://deepblue.lib.umich.edu/bitstream/handle/2027.42/151487/ecesanci_1.pdf?isAllowed=y&sequence=1',
 'FORD22_MAIN':'https://www.tandfonline.com/doi/pdf/10.1080/00207543.2021.1975058',
 'CIE24_SSRN':'https://papers.ssrn.com/sol3/Delivery.cfm/7a74bffd-15e9-4192-a558-318bc4e0176e-MECA.pdf?abstractid=4516180&mirid=1',
 'DECROIX13':'https://pubsonline.informs.org/doi/pdf/10.1287/mnsc.1120.1660',
 'PROBUST19':'https://www.mdpi.com/2071-1050/11/21/5928',
 'IFAC22':'https://www.sciencedirect.com/science/article/pii/S2405896322019061/pdfft',
 'TOYOTA_SPRING24':'https://global.toyota/pages/news/images/2023/11/financial_results/20231101_financial_results_01_en.pdf',
}
def one(item):
    sid,url=item;p=E/(sid+('.html' if sid=='PROBUST19' else '.pdf'))
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:body=r.read();status=r.status;final=r.url
        pdf=body.startswith(b'%PDF');valid=pdf or sid=='PROBUST19' and b'<html' in body.lower()
        if valid:
            p.write_bytes(body)
            if pdf:subprocess.run(['pdftotext','-layout',str(p),str(p.with_suffix('.txt'))],check=True,capture_output=True)
        return dict(id=sid,url=url,status=status,redirect=final,valid_original=valid,path=p.relative_to(ROOT).as_posix() if valid else None,sha256=hashlib.sha256(body).hexdigest() if valid else None,bytes=len(body))
    except Exception as ex:return dict(id=sid,url=url,status='ACCESS_FAILED',error=str(ex),valid_original=False)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,URLS.items()))
    (E/'acquisition_attempts.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps([{k:v for k,v in r.items() if k in ['id','status','valid_original','bytes','error']} for r in results]))
