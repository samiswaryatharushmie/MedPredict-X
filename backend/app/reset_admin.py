"""Local administrator password reset. Run from backend with python -m app.reset_admin."""
from getpass import getpass

from sqlalchemy import delete, select

from app.core.security import hash_password, verify_password
from app.database.db import SessionLocal
from app.models.account import AuthSession, User
from app.models.patient import Patient  # registers foreign key metadata
from app.schemas.account import Login


def reset_admin(username: str, password: str) -> None:
    data = Login(username=username, password=password)
    if not 12 <= len(password) <= 128:
        raise ValueError('Password must be 12-128 characters long.')
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == data.username, User.role == 'admin'))
        if user is None:
            raise ValueError('Administrator not found. No changes made.')
        user.password_hash = hash_password(data.password.get_secret_value())
        db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        db.commit()
        db.refresh(user)
        if not verify_password(data.password.get_secret_value(), user.password_hash):
            raise RuntimeError('Saved password verification failed.')


def main() -> None:
    username = input('Existing admin username: ').strip()
    password = getpass('New password (12-128 characters): ')
    if not 12 <= len(password) <= 128:
        raise SystemExit('Password must be 12-128 characters long. No changes made.')
    if password != getpass('Confirm new password: '):
        raise SystemExit('Passwords do not match. No changes made.')
    try:
        reset_admin(username, password)
    except ValueError as error:
        # Do not print validation errors containing credential input.
        raise SystemExit('Invalid account details or administrator not found.') from None
    print('Password reset successfully. Previous sessions revoked.')
    # Exercise the actual login endpoint without printing the password or token.
    # httpx is optional; password reset works without it.
    try:
        from fastapi.testclient import TestClient
        from app.main import app
        with TestClient(app) as client:
            response = client.post('/auth/login', json={'username': username, 'password': password})
            print(f'Local API login test: HTTP {response.status_code}')
            if response.status_code == 200:
                token = response.json()['access_token']
                client.post('/auth/logout', headers={'Authorization': f'Bearer {token}'})
    except ImportError:
        print('Optional API test unavailable; use Swagger to verify login.')


if __name__ == '__main__':
    main()
