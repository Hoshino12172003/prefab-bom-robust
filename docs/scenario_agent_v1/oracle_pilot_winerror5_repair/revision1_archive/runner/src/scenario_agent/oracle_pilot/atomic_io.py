"""Bounded Windows sharing-conflict retries; never repeat solver work."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import json,os,time,uuid

BACKOFF_SECONDS=(.1,.2,.4,.8,1.6,3.2)
RETRYABLE_WINERRORS=(5,32,33)


def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name('.'+uuid.uuid4().hex+'.tmp')
    data=(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8')
    with temp.open('xb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    expected=sha256(data).hexdigest()
    for attempt in range(1,len(BACKOFF_SECONDS)+2):
        try:
            os.replace(temp,path)
        except OSError as error:
            # Only os.replace access/sharing/lock conflicts on Windows are retried.
            if getattr(error,'winerror',None) not in RETRYABLE_WINERRORS:raise
            delay=BACKOFF_SECONDS[attempt-1] if attempt<=len(BACKOFF_SECONDS) else None
            event=dict(at_UTC=datetime.now(timezone.utc).isoformat(),target=str(path.resolve()),temporary=str(temp.resolve()),
                attempt=attempt,wait_seconds=delay,winerror=error.winerror,errno=error.errno,error=str(error),
                writer_handle_closed=stream.closed,action='RETRY_REPLACE' if delay is not None else 'EXHAUSTED')
            # A unique per-write journal avoids recursion into the same atomic writer.
            with temp.with_suffix('.retry.jsonl').open('a',encoding='utf-8') as log:
                log.write(json.dumps(event,ensure_ascii=False)+'\n');log.flush();os.fsync(log.fileno())
            if delay is None:raise
            time.sleep(delay)
        else:
            if sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Atomic write SHA256 mismatch: '+str(path))
            return
