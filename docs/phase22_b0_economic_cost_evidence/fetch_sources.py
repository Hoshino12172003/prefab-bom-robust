"""Retrieve public original documents once; log failures without bypasses."""
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

OUT = Path(__file__).resolve().parent
DEST = OUT / "sources"
SOURCES = {
    "ANL22": "https://publications.anl.gov/anlpubs/2022/07/176234.pdf",
    "ANL24": "https://publications.anl.gov/anlpubs/2024/01/187177.pdf",
    "BP5": "https://static.nhtsa.gov/nhtsa/downloads/CAFE/2023-NPRM-LD-2b3-2027-2035/Argonne-Databases/Documentation/BatPaC%205_2022_Summary%20of%20Updates%20%26%20Changes.pdf",
    "BP4": "https://static.nhtsa.gov/nhtsa/downloads/CAFE/2021-NPRM-LD-2024-2026/Argonne%20Databases/Documentations/Summary%20of%20Updates%20and%20Changes%20in%20BatPaC%204%20(Oct%202020).pdf",
    "CATL25": "https://www.catl.com/en/uploads/1/file/public/202505/20250512071033_9of2dqw816.pdf",
    "BMW24": "https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf?page=314",
    "FRANK24": "https://mdpi-res.com/d_attachment/batteries/batteries-10-00162/article_deploy/batteries-10-00162.pdf",
    "THOMSEN25": "https://publica-rest.fraunhofer.de/server/api/core/bitstreams/efdbec6a-7b44-487a-a1e7-c58d2244a72e/content",
}


def fetch(entry):
    key, url = entry
    rec = dict(source_id=key, url=url, retrieved_date="2026-12-01", status="FAILED", pdf_sha256=None, raw_file=None)
    try:
        response = requests.get(url, timeout=30)
        rec.update(http_status=response.status_code, resolved_url=response.url)
        response.raise_for_status()
        if not response.content.startswith(b"%PDF"):
            raise ValueError("Response is not a PDF; no access workaround attempted")
        target = DEST / (key + ".pdf")
        with target.open("xb") as stream:
            stream.write(response.content)
        rec.update(status="PUBLIC_ORIGINAL_PDF_SAVED", raw_file=target.name,
                   bytes=len(response.content), pdf_sha256=hashlib.sha256(response.content).hexdigest())
        extraction = subprocess.run(["pdftotext", "-layout", str(target), str(DEST / (key + ".txt"))], capture_output=True)
        rec["text_extraction_exit_code"] = extraction.returncode
    except Exception as error:
        rec["error"] = str(error)
    return rec


def main():
    DEST.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(fetch, SOURCES.items()))
    with (OUT / "source_retrieval_log.json").open("x", encoding="utf-8") as stream:
        json.dump(records, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps([dict(source_id=r["source_id"], status=r["status"], error=r.get("error"), bytes=r.get("bytes")) for r in records]))


if __name__ == "__main__":
    main()
