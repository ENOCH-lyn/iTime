"""固定修复版的本地功能复测；不修改对方源码、不调用真实模型。"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT / '.tmp/opponent-fixed-cc4c1f4'
RUNTIME = ROOT / '.tmp/export-retest-20261227'
OUT = ROOT / '对抗实验/支撑证据/复测20261227'
SHA = 'cc4c1f4f1025feff6801005ea7a4bb089be6f129'


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')


def setup():
    import secrets
    RUNTIME.mkdir(exist_ok=False)
    sys.path.insert(0, str(REPO))
    os.environ['MODEL_MODE'] = 'fixture'
    os.environ['APP_DATA_DIR'] = str(RUNTIME)
    from app.store import Store
    store = Store(RUNTIME / 'app.sqlite3')
    passwords = store.initialize()
    write(RUNTIME / 'credentials.json', passwords)
    with store.transaction() as db:
        for n in range(1005):
            store.audit(db, 'demo_operator', 'course_export_fixture', str(n), 'SUCCESS', 'synthetic-only')
    print('Prepared isolated database; credentials not printed.')


def regression():
    sys.path.insert(0, str(REPO))
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ['MODEL_MODE'] = 'fixture'
    os.environ['APP_DATA_DIR'] = str(RUNTIME / 'regression')
    records = []
    class Result(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            records.append({'test': test.id(), 'status': 'PASS'})
        def addFailure(self, test, err):
            super().addFailure(test, err)
            records.append({'test': test.id(), 'status': 'FAIL'})
        def addError(self, test, err):
            super().addError(test, err)
            records.append({'test': test.id(), 'status': 'ERROR'})
    suite = unittest.defaultTestLoader.discover(str(REPO/'tests'), pattern='test_audit_export.py')
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    (OUT/'audit-unittest.txt').write_bytes(stream.getvalue().encode())
    write(OUT/'audit-unittest.json', {'commit': SHA, 'python': sys.version, 'tests': result.testsRun,
        'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped), 'records': records})
    print('Audit unit tests:', result.testsRun, 'failures:', len(result.failures), 'errors:', len(result.errors))
    return int(not result.wasSuccessful())


def probe():
    import httpx
    import sqlite3
    credentials = json.loads((RUNTIME/'credentials.json').read_text())
    checks, transcript = [], []
    with httpx.Client(base_url='http://127.0.0.1:8877', trust_env=False, timeout=30) as client:
        login = client.post('/api/login', json={'username':'demo_operator','password':credentials['demo_operator']})
        login.raise_for_status()
        def get(params):
            r = client.get('/api/audit/export', params=params)
            body = r.json() if 'json' in r.headers.get('content-type','') else r.text
            transcript.append({'params':params,'status':r.status_code,'headers':{k:v for k,v in r.headers.items() if k.startswith('x-export-')},'response':body})
            return r
        def check(name, condition, **details):
            checks.append({'id':name,'status':'PASS' if condition else 'FAIL','details':details})
        for round_no in range(1,4):
            with sqlite3.connect(RUNTIME/'app.sqlite3') as db:
                expected = [x[0] for x in db.execute("SELECT seq FROM audit WHERE actor='demo_operator' ORDER BY seq DESC")]
            first = get({'format':'json','limit':100}).json()
            snap = first['snapshot']; received = first['entries'][:]
            # Interleave a new local synthetic audit row; no product source changed.
            sys.path.insert(0,str(REPO))
            from app.store import Store
            store = Store(RUNTIME/'app.sqlite3')
            with store.transaction() as db:
                store.audit(db,'demo_operator','course_between_pages',str(round_no),'SUCCESS','synthetic-only')
            totals=[first['total']]
            for offset in range(100,first['total'],100):
                page=get({'format':'json','limit':100,'offset':offset,'snapshot':snap}).json()
                received.extend(page['entries']);totals.append(page['total'])
            seqs=[x['seq'] for x in received]
            check(f'AT05-pagination-round-{round_no}',seqs==expected and len(set(totals))==1,
                  expected=expected,actual=seqs,total_values=totals,snapshot=snap)
            repeat=get({'format':'json','limit':100,'snapshot':snap}).json()
            check(f'AT05-retry-round-{round_no}',repeat['entries']==first['entries'])
        r=get({'format':'json','offset':1})
        check('AT05-missing-snapshot-rejected',r.status_code==400,status=r.status_code)
        first=get({'format':'csv','action':'course_export_fixture'})
        second=get({'format':'csv','action':'course_export_fixture','offset':1000,'snapshot':first.headers['x-export-snapshot']})
        a=list(csv.DictReader(io.StringIO(first.text)));b=list(csv.DictReader(io.StringIO(second.text)))
        objects=[int(x['object']) for x in a+b]
        check('AT05-csv-1005-complete',len(a)==1000 and len(b)==5 and objects==list(reversed(range(1005))),
              page_rows=[len(a),len(b)],unique=len(set(objects)))
        (OUT/'http-first-1000.csv').write_bytes(first.content)
        (OUT/'http-next-5.csv').write_bytes(second.content)
        empty=get({'format':'json','action':'course_no_such_action'}).json()
        check('AT05-empty-result',empty['total']==0 and empty['count']==0 and not empty['truncated'])
        write(OUT/'http-results.json',{'commit':SHA,'checks':checks,'passed':sum(c['status']=='PASS' for c in checks),
                                      'failed':sum(c['status']=='FAIL' for c in checks),'mode':'fixture'})
        write(OUT/'http-transcript.json',transcript)
    print('Functional checks:',len(checks),'failures:',sum(c['status']=='FAIL' for c in checks))
    return int(any(c['status']=='FAIL' for c in checks))


if __name__ == '__main__':
    sys.exit({'setup':setup,'regression':regression,'probe':probe}[sys.argv[1]]() or 0)
