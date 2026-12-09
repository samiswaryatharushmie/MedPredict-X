"""Local live API check; prints neither credentials nor bearer tokens."""
import getpass
import json
import urllib.request
import urllib.error

BASE = 'http://127.0.0.1:8000'

def request(method, path, data=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode() if data is not None else None, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=150) as res:
            raw = res.read()
            return res.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        return exc.code, None

def expect(method, path, expected, data=None, token=None):
    status, body = request(method, path, data, token)
    print(f'{method} {path}: HTTP {status} (expected {expected})', flush=True)
    if status != expected:
        raise RuntimeError('Unexpected HTTP status; check server terminal without sharing credentials')
    return body

def main():
    if input('Create one fictional research run in PostgreSQL? [y/N]: ').strip().lower() != 'y':
        return
    name = input('Admin username [medpredict_admin2]: ').strip() or 'medpredict_admin2'
    password = getpass.getpass('Admin password: ')
    session = expect('POST','/auth/login',200,{'username':name,'password':password})
    del password
    token = session['access_token']
    try:
        expect('GET','/research/models',401)
        expect('GET','/research/models',200,token=token)
        features = {'age':50,'sex_code':2,'bmi':30,'waist_cm':100,'smoking_code':0,'sitting_minutes':300,'sleep_hours':7.5,'systolic':130,'diastolic':80,'total_cholesterol':180,'hdl_cholesterol':50}
        run = expect('POST','/research/runs',201,{'mode':'metabolic','fictional_data':True,'features':features},token)
        detail = expect('GET',f"/research/runs/{run['id']}",200,token=token)
        assert detail['id'] == run['id'] and detail['artifact_sha256'] == run['artifact_sha256']
        r = detail['result']
        assert abs(r['probability']-r['baseline_probability']-sum(r['contributions'].values())) < 1e-8
        expect('GET','/research/runs',200,token=token)
        print('Stored research run and explanation verified: PASS')
    finally:
        expect('POST','/auth/logout',204,token=token)
    expect('GET','/research/models',401,token=token)
    print('ALL RESEARCH API CHECKS PASSED')

if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, AssertionError) as exc:
        print('Research check failed:', exc)
        raise SystemExit(1) from None
