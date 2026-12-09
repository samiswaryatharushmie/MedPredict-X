"""Run in backend with locally trained Update 04 artifacts; temporary SQLite only."""
import unittest
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone, date
TEMP = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(TEMP.name) / 'scenario.db').as_posix()
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event
from app.database.db import engine, SessionLocal
from app.main import app
from app.core.security import hash_password
from app.models.account import User
from app.models.patient import Patient

@event.listens_for(engine, 'connect')
def sqlite_setup(connection, _):
    connection.execute('PRAGMA foreign_keys=ON')
    connection.create_function('now', 0, lambda: datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'))

class ScenarioTest(unittest.TestCase):
    def test_comparison(self):
        cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
        command.upgrade(cfg, 'head')
        with SessionLocal() as db:
            p=Patient(first_name='Fictional',last_name='Fixture',gender='Unspecified',date_of_birth=date(1990,1,1));db.add(p);db.flush()
            db.add_all([User(username='scenario_admin',role='admin',password_hash=hash_password('Fixture-password-1234')), User(username='scenario_patient',role='patient',patient_id=p.id,password_hash=hash_password('Fixture-password-1234'))]);db.commit()
        with TestClient(app) as c:
            token=c.post('/auth/login',json={'username':'scenario_admin','password':'Fixture-password-1234'}).json()['access_token']
            headers={'Authorization':'Bearer '+token}
            patient_headers={'Authorization':'Bearer '+c.post('/auth/login',json={'username':'scenario_patient','password':'Fixture-password-1234'}).json()['access_token']}
            f={'age':50,'sex_code':2,'bmi':30,'waist_cm':100,'smoking_code':0,'sitting_minutes':300,'sleep_hours':7.5,'systolic':130,'diastolic':80,'total_cholesterol':180,'hdl_cholesterol':50}
            modes=c.get('/research/models',headers=headers).json()['modes']
            for mode,keys in modes.items():
                req={'baseline':{'mode':mode,'fictional_data':True,'features':{k:f[k] for k in keys}},'feature':'bmi','alternative_value':31}
                self.assertEqual(c.post('/research/scenarios',json=req).status_code,401)
                self.assertEqual(c.post('/research/scenarios',headers=patient_headers,json=req).status_code,403)
                self.assertEqual(c.post('/research/scenarios',headers=headers,json={**req,'baseline':{**req['baseline'],'fictional_data':False}}).status_code,422)
                self.assertEqual(c.post('/research/scenarios',headers=headers,json={**req,'feature':'age'}).status_code,422)
                self.assertEqual(c.post('/research/scenarios',headers=headers,json={**req,'alternative_value':30}).status_code,422)
                self.assertEqual(c.post('/research/scenarios',headers=headers,json={**req,'alternative_value':9999}).status_code,422)
                r=c.post('/research/scenarios',headers=headers,json=req);self.assertEqual(r.status_code,200,r.text)
                result=r.json();self.assertAlmostEqual(result['delta'],result['alternative_probability']-result['baseline_probability'])
                saved=c.post('/research/runs',headers=headers,json=req['baseline']);self.assertEqual(saved.status_code,201,saved.text)
                self.assertAlmostEqual(saved.json()['result']['probability'],result['baseline_probability'],places=9)
            self.assertEqual(len(c.get('/research/runs',headers=headers).json()),3)
        engine.dispose()

if __name__=='__main__': unittest.main()
