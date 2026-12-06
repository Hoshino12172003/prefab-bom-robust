"""Record ordinary public HTTP access; no authentication or access-control bypass."""
import concurrent.futures, hashlib, json, subprocess
from pathlib import Path
import requests
OUT=Path(__file__).resolve().parent
DOIS={'DECROIX13':'10.1287/mnsc.1120.1660','SAWIK21':'10.1016/j.omega.2020.102267','SANCI22':'10.1080/00207543.2021.1975058','DUC24':'10.1016/j.cie.2024.110170','JAOUI26':'10.1016/j.ejor.2025.09.008'}
URLS={
'DECROIX13_PUBLISHER':'https://pubsonline.informs.org/doi/pdf/10.1287/mnsc.1120.1660',
'DECROIX13_AUTHOR':'https://business.wisc.edu/directory/profile/greg-decroix/',
'SAWIK21_PUBLISHER':'https://www.sciencedirect.com/science/article/pii/S0305048319306723/pdfft',
'SAWIK21_AGH':'https://badap.agh.edu.pl/publikacja/132845',
'SANCI22_PUBLISHER':'https://www.tandfonline.com/doi/pdf/10.1080/00207543.2021.1975058?download=true',
'SANCI22_BATH':'https://researchportal.bath.ac.uk/en/publications/mitigation-strategies-against-supply-disruption-risk-a-case-study/',
'DUC24_PUBLISHER':'https://www.sciencedirect.com/science/article/pii/S0360835224002912/pdfft',
'DUC24_SSRN':'https://papers.ssrn.com/sol3/Delivery.cfm/7a74bffd-15e9-4192-a558-318bc4e0176e-MECA.pdf?abstractid=4516180&mirid=1',
'JAOUI26_PUBLISHER':'https://www.sciencedirect.com/science/article/pii/S0377221725007258/pdfft',
'JAOUI26_DBLP':'https://dblp.org/rec/journals/eor/JaouiKHAF26.xml',
'RELATED_SANCI_THESIS_NOT_MAIN':'https://deepblue.lib.umich.edu/bitstream/handle/2027.42/151487/ecesanci_1.pdf?isAllowed=y&sequence=1',
'PUB_RESERVE2023':'https://www.gov.cn/zhengce/zhengceku/2023-02/25/5743273/files/bdfdbce802964dd6b5a43ee40f224907.pdf',
'PUB_CAPACITY_PAPER':'https://guo.ph/publication/CapacityReservationHumanitarian2023.pdf',
'PUB_FINANCE_RULE':'https://www.mof.gov.cn/jrttts/202302/t20230208_3865599.htm',
'PUB_EMERGENCY_PURCHASE':'https://m.mof.gov.cn/zcfb/202609/t20260911_3997286.htm',
}
URLS.update({k+'_OPENALEX':'https://api.openalex.org/works/https://doi.org/'+d for k,d in DOIS.items()})
def fetch(k,u):
    row=dict(id=k,url=u,access_date='2026-12-06')
    try:
        r=requests.get(u,timeout=35);row.update(status=r.status_code,final_url=r.url,content_type=r.headers.get('Content-Type'),bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest())
        if r.ok:
            if r.content.startswith(b'%PDF'):
                p=OUT/'sources'/(k+'.pdf');p.parent.mkdir(exist_ok=True);p.write_bytes(r.content)
                subprocess.run(['pdftotext','-layout',str(p),str(p.with_suffix('.txt'))],check=True,capture_output=True)
                row['local_file']=p.relative_to(OUT).as_posix();row['PDF_acquired']=True
            elif k.endswith('OPENALEX'):
                j=r.json();row['oa']=j.get('open_access');row['locations']=[{f:l.get(f) for f in ['landing_page_url','pdf_url','version','license','is_oa']} for l in j.get('locations',[])]
            elif k.endswith('DBLP'):row['xml']=r.text
        row.setdefault('PDF_acquired',False)
    except Exception as e:row['error']=str(e)
    return row
def main():
    (OUT/'evidence').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        rows=list(ex.map(lambda kv:fetch(*kv),URLS.items()))
    (OUT/'evidence/http_access.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for r in rows:print(r['id'],r.get('status',r.get('error')),r.get('PDF_acquired'),json.dumps(r.get('locations',[]),ensure_ascii=True))
if __name__=='__main__':main()
