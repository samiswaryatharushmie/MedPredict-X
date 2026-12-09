"""Isolated local smoke/integration tests; never use the project's PostgreSQL database."""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta

TEMP = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(TEMP.name) / 'test.db').as_posix()
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from app.database.db import engine, SessionLocal
from app.main import app
from app.core.security import hash_password
from app.models.account import AuthSession, User

@event.listens_for(engine, 'connect')
def foreign_keys(connection, _):
    connection.execute('PRAGMA foreign_keys=ON')
    connection.create_function('now', 0, lambda: datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'))

class BackendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
        command.upgrade(cfg, 'ed59252c7685')
        from app.models.patient import Patient
        from datetime import date
        with SessionLocal() as db:
            db.add(Patient(first_name='Existing', last_name='Demo', gender='Unspecified', date_of_birth=date(1990, 1, 1)))
            db.commit()
        command.upgrade(cfg, 'head')
        command.check(cfg)
        with SessionLocal() as db:
            assert db.scalar(select(Patient).where(Patient.first_name == 'Existing')) is not None
        with SessionLocal() as db:
            db.add(User(username='testadmin', role='admin', password_hash=hash_password('Example-test-password-01')))
            db.commit()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()
        TEMP.cleanup()

    def login(self, name, password):
        r = self.client.post('/auth/login', json={'username':name,'password':password})
        self.assertEqual(r.status_code, 200, r.text)
        return {'Authorization': 'Bearer ' + r.json()['access_token']}

    def test_workflow(self):
        c = self.client
        self.assertEqual(c.get('/health').status_code, 200)
        self.assertEqual(c.get('/patients').status_code, 401)
        self.assertEqual(c.post('/auth/login',json={'username':'testadmin','password':'wrong'}).status_code,401)
        admin = self.login('testadmin','Example-test-password-01')
        self.assertEqual(c.get('/auth/me',headers=admin).json()['role'],'admin')
        sample = {'first_name':'Demo','last_name':'Patient','gender':'Unspecified','date_of_birth':'1990-01-01','email':'demo1@example.com','height_cm':170,'weight_kg':65}
        r = c.post('/patients',json=sample,headers=admin)
        self.assertEqual(r.status_code,201,r.text)
        pid = r.json()['id']
        self.assertEqual(c.post('/patients',json=sample,headers=admin).status_code,409)
        self.assertEqual(c.post('/patients',json={**sample,'date_of_birth':'2999-01-01'},headers=admin).status_code,422)
        r = c.post('/patients',json={**sample,'email':'demo2@example.com'},headers=admin)
        self.assertEqual(r.status_code,201,r.text)
        other = r.json()['id']
        self.assertEqual(c.get('/patients',headers=admin).status_code,200)
        self.assertEqual(c.put(f'/patients/{pid}',json={**sample,'weight_kg':66},headers=admin).json()['weight_kg'],66)
        r = c.post('/auth/accounts',json={'username':'demopatient','password':'Example-patient-password-02','patient_id':pid},headers=admin)
        self.assertEqual(r.status_code,201,r.text)
        patient = self.login('demopatient','Example-patient-password-02')
        self.assertEqual(c.get('/patients',headers=patient).status_code,403)
        self.assertEqual(c.get(f'/patients/{pid}',headers=patient).status_code,200)
        self.assertEqual(c.get(f'/patients/{other}',headers=patient).status_code,403)
        self.assertEqual(c.put(f'/patients/{pid}',json=sample,headers=patient).status_code,403)
        self.assertEqual(c.post('/auth/accounts',json={'username':'otheruser','password':'Example-patient-password-02','patient_id':other},headers=patient).status_code,403)
        measurement = {'kind':'fasting_glucose','value':105,'unit':'mg/dL','measured_at':(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()}
        self.assertEqual(c.post(f'/patients/{other}/measurements',json=measurement,headers=patient).status_code,403)
        self.assertEqual(c.post(f'/patients/{pid}/measurements',json={**measurement,'unit':'kg'},headers=patient).status_code,422)
        r = c.post(f'/patients/{pid}/measurements',json=measurement,headers=patient)
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(c.get(f'/patients/{pid}/measurements',headers=patient).json()[0]['value'],105)
        self.assertEqual(c.get(f'/patients/{pid}/measurements?kind=weight',headers=patient).json(),[])
        self.assertEqual(c.delete(f'/patients/{pid}',headers=admin).status_code,409)
        self.assertEqual(c.delete(f'/patients/{other}',headers=admin).status_code,204)
        self.assertEqual(c.get(f'/patients/{other}',headers=admin).status_code,404)
        # Validation output must not repeat the raw submitted secret.
        invalid = c.post('/auth/login',json={'username':'testadmin','password':'secret-'*30})
        self.assertEqual(invalid.status_code,422)
        self.assertNotIn('secret-',invalid.text)
        self.assertEqual(c.post('/auth/logout',headers=patient).status_code,204)
        self.assertEqual(c.get('/auth/me',headers=patient).status_code,401)
        with SessionLocal() as db:
            for session in db.scalars(select(AuthSession)):
                session.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
            db.commit()
        self.assertEqual(c.get('/auth/me',headers=admin).status_code,401)

if __name__ == '__main__':
    unittest.main()
