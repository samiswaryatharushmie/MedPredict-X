"""Local MedPredict X authentication check. Run: python -m app.check_auth"""
import json
from datetime import datetime, timezone
from getpass import getpass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy import delete, select
from app.database.db import SessionLocal
from app.models.account import AuthSession, User
from app.models.patient import Patient  # register foreign key metadata
from app.core.security import token_digest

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
        with urlopen(req, timeout=15) as response:
            body = response.read()
            return response.status, json.loads(body) if body else {}
    except HTTPError as error:
        return error.code, {}


def main():
    username = input('Admin username [medpredict_admin2]: ').strip() or 'medpredict_admin2'
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username, User.role == 'admin'))
        if user is None:
            print('Administrator not found in local database. No changes made.')
            return
        user_id = user.id
        if input('Revoke all existing sessions for this admin? [y/N]: ').strip().lower() != 'y':
            print('Cancelled. No changes made.')
            return
        result = db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
        db.commit()
        print(f'Old sessions revoked: {result.rowcount}')

    password = getpass('Current admin password: ')
    try:
        status, data = request('POST', '/auth/login', {'username': username, 'password': password})
    finally:
        del password
    print(f'POST /auth/login: HTTP {status}')
    if status != 200:
        return
    token = data.get('access_token')
    if not isinstance(token, str) or not token:
        print('Login did not return an access token.')
        return
    try:
        with SessionLocal() as db:
            session = db.get(AuthSession, token_digest(token))
            print('New session stored in local database:', 'YES' if session else 'NO')
            if session:
                expiry = session.expires_at
                if expiry.tzinfo is None:
                    expiry = expiry.replace(tzinfo=timezone.utc)
                print('Session not expired:', 'YES' if expiry > datetime.now(timezone.utc) else 'NO')
        status, _ = request('GET', '/auth/me', token=token)
        print(f'GET /auth/me: HTTP {status}')
        status, _ = request('POST', '/auth/logout', token=token)
        print(f'POST /auth/logout: HTTP {status}')
        status, _ = request('GET', '/auth/me', token=token)
        print(f'GET /auth/me after logout: HTTP {status} (expected 401)')
    finally:
        # Clean up only this test session, even if an HTTP request failed.
        with SessionLocal() as db:
            db.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token), AuthSession.user_id == user_id))
            db.commit()


if __name__ == '__main__':
    try:
        main()
    except (URLError, TimeoutError):
        print('Cannot reach local FastAPI server. Check that Uvicorn is running on port 8000.')
    except Exception as error:
        # Avoid printing exception text that might contain private configuration.
        print('Diagnostic failed:', type(error).__name__)
