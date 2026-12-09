"""Integration test on temporary SQLite; actual trained ML subprocess required."""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone

TEMP = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(TEMP.name) / 'test.db').as_posix()
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event
from app.database.db import engine, SessionLocal
from app.main import app
from app.core.security import hash_password
from app.models.account import User
from app.models.patient import Patient
from datetime import date

@event.listens_for(engine, 'connect')
def sqlite_setup(connection, _):
    connection.execute('PRAGMA foreign_keys=ON')
    connection.create_function('now', 0, lambda: datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'))

class ResearchTest(unittest.TestCase):
    def test_live_model_bridge(self):
        cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
        command.upgrade(cfg,'9a4e61b23c10')
        with SessionLocal() as db:
            p = Patient(first_name='Synthetic',last_name='Test',gender='Unspecified',date_of_birth=date(1990,1,1))
            db.add(p); db.flush()
            db.add_all([User(username='adminone',role='admin',password_hash=hash_password('Test-password-1234')),User(username='admintwo',role='admin',password_hash=hash_password('Test-password-1234')),User(username='patientone',role='patient',patient_id=p.id,password_hash=hash_password('Test-password-1234'))]); db.commit()
        command.upgrade(cfg,'head'); command.check(cfg)
        with TestClient(app) as c:
            def login(name):
                r=c.post('/auth/login',json={'username':name,'password':'Test-password-1234'})
                self.assertEqual(r.status_code,200)
                return {'Authorization':'Bearer '+r.json()['access_token']}
            a=login('adminone'); b=login('admintwo'); p=login('patientone')
            self.assertEqual(c.get('/research/models').status_code,401)
            self.assertEqual(c.get('/research/models',headers=p).status_code,403)
            self.assertEqual(c.get('/research/models',headers=a).status_code,200)
            f={'age':50,'sex_code':2,'bmi':30,'waist_cm':100,'smoking_code':0,'sitting_minutes':300,'sleep_hours':7.5,'systolic':130,'diastolic':80,'total_cholesterol':180,'hdl_cholesterol':50}
            modes=c.get('/research/models',headers=a).json()['modes']
            for mode, keys in modes.items():
                data={'mode':mode,'fictional_data':True,'features':{k:f[k] for k in keys}}
                self.assertEqual(c.post('/research/runs',headers=a,json={**data,'fictional_data':False}).status_code,422)
                self.assertEqual(c.post('/research/runs',headers=a,json={**data,'features':{**data['features'],'age':999}}).status_code,422)
                r=c.post('/research/runs',headers=a,json=data); self.assertEqual(r.status_code,201,r.text)
                row=r.json(); result=row['result']; self.assertAlmostEqual(result['probability']-result['baseline_probability'],sum(result['contributions'].values()),places=9)
                self.assertEqual(c.get(f"/research/runs/{row['id']}",headers=b).status_code,404)
                self.assertEqual(c.get(f"/research/runs/{row['id']}",headers=a).status_code,200)
            self.assertEqual(len(c.get('/research/runs',headers=a).json()),3)
            self.assertEqual(c.get('/research/runs',headers=b).json(),[])
            self.assertEqual(c.post('/auth/logout',headers=a).status_code,204)
            self.assertEqual(c.get('/research/runs',headers=a).status_code,401)
        engine.dispose()

if __name__ == '__main__':
    unittest.main()
