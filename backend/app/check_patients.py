"""Local MedPredict X patient/measurement smoke test. Run from backend: python -m app.check_patients."""
import json
from datetime import datetime, timedelta, timezone
from getpass import getpass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = 'http://127.0.0.1:8000'


def request(method, path, data=None, token=None):
    headers = {'Accept': 'application/json'}
    if data is not None:
        headers['Content-Type'] = 'application/json'
    if token is not None:
        headers['Authorization'] = 'Bearer ' + token
    req = Request(BASE + path, method=method, headers=headers,
                  data=json.dumps(data).encode() if data is not None else None)
    try:
        with urlopen(req, timeout=20) as response:
            body = response.read()
            return response.status, json.loads(body) if body else None
    except HTTPError as error:
        # Never print raw responses that might contain secrets or patient information.
        return error.code, None


def check(method, path, expected, data=None, token=None, label=None):
    status, body = request(method, path, data, token)
    print(f'{label or (method + " " + path)}: HTTP {status} (expected {expected})')
    if status != expected:
        raise RuntimeError('Unexpected HTTP status; stopping further tests.')
    return body


def require(condition, message):
    if not condition:
        raise RuntimeError(message)
    print(message + ': PASS')


def main():
    print('This creates one fictional patient and one fictional measurement in your local database.')
    print('They remain there for dashboard testing. Each run creates a new sample.')
    if input('Continue? [y/N]: ').strip().lower() != 'y':
        print('Cancelled. No changes made.')
        return
    username = input('Admin username [medpredict_admin2]: ').strip() or 'medpredict_admin2'
    password = getpass('Current admin password: ')
    try:
        login = check('POST', '/auth/login', 200, {'username': username, 'password': password})
    finally:
        del password
    token = login['access_token']
    try:
        me = check('GET', '/auth/me', 200, token=token)
        require(me['role'] == 'admin', 'Administrator role verified')
        sample = {'first_name': 'Demo', 'last_name': 'Patient', 'gender': 'Unspecified',
                  'date_of_birth': '1990-01-01', 'phone': None,
                  'email': f'demo-{uuid4().hex[:12]}@example.com',
                  'height_cm': 170, 'weight_kg': 65}
        patient = check('POST', '/patients', 201, sample, token)
        pid = patient['id']
        print(f'Fictional patient ID: {pid}')
        path = f'/patients/{pid}'
        check('GET', path, 200, token=token)
        patients = check('GET', '/patients?limit=100', 200, token=token)
        require(any(row['id'] == pid for row in patients), 'New patient found in list')
        check('POST', '/patients', 409, sample, token, 'Duplicate patient rejected')
        updated = check('PUT', path, 200, {**sample, 'weight_kg': 66}, token)
        require(updated['weight_kg'] == 66, 'Patient update verified')
        record = {'kind': 'fasting_glucose', 'value': 105, 'unit': 'mg/dL',
                  'measured_at': (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}
        measurement_path = path + '/measurements'
        saved = check('POST', measurement_path, 201, record, token)
        history = check('GET', measurement_path, 200, token=token)
        require(any(row['id'] == saved['id'] and row['value'] == 105 for row in history),
                'Measurement history verified')
        check('DELETE', path, 409, token=token, label='Deletion of linked patient blocked')
    finally:
        status, _ = request('POST', '/auth/logout', token=token)
        print(f'POST /auth/logout: HTTP {status}')
        if status != 204:
            print('Warning: test session logout was not confirmed.')
    check('GET', '/auth/me', 401, token=token, label='Access after logout')
    print('ALL PATIENT AND MEASUREMENT CHECKS PASSED')


if __name__ == '__main__':
    try:
        main()
    except (URLError, TimeoutError):
        print('Cannot reach local server. Check Uvicorn is running on port 8000.')
        raise SystemExit(1)
    except Exception as error:
        print('Test stopped:', str(error) if isinstance(error, RuntimeError) else type(error).__name__)
        raise SystemExit(1)
