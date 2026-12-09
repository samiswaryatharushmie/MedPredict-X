"""Isolated role-permission tests; model computation mocked, no live database."""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import date, datetime, timezone
from unittest.mock import patch
TEMP=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+(Path(TEMP.name)/'roles.db').as_posix()
from fastapi.testclient import TestClient
from app.main import app
from app.database.db import Base, engine, SessionLocal
from app.models.account import User
from app.models.patient import Patient
from app.core.security import hash_password
from app.schemas.research import ResearchResult, ScenarioResponse

PASSWORD='Disposable-test-password-10'
FEATURES={'age':45,'sex_code':2,'bmi':29,'waist_cm':95}
RUN={'mode':'basic','fictional_data':True,'features':FEATURES}
SCENARIO={'baseline':RUN,'feature':'bmi','alternative_value':26}

class RolesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.url.get_backend_name()!='sqlite' or Path(engine.url.database)!=Path(TEMP.name)/'roles.db':
            raise RuntimeError('Run alone in a fresh Python process')
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            p=Patient(first_name='Fictional',last_name='Patient',gender='Unspecified',date_of_birth=date(1990,1,1));db.add(p);db.flush();cls.pid=p.id
            db.add_all([User(username='role_admin',role='admin',password_hash=hash_password(PASSWORD)),User(username='role_patient',role='patient',patient_id=p.id,password_hash=hash_password(PASSWORD))]);db.commit()
        cls.c=TestClient(app)
    @classmethod
    def tearDownClass(cls):
        cls.c.close();engine.dispose();TEMP.cleanup()
    def login(self,name):
        r=self.c.post('/auth/login',json={'username':name,'password':PASSWORD});self.assertEqual(r.status_code,200,r.text);return {'Authorization':'Bearer '+r.json()['access_token']}
    def test_permissions(self):
        c=self.c;admin=self.login('role_admin');patient=self.login('role_patient')
        body={'username':'role_researcher','password':PASSWORD}
        self.assertEqual(c.post('/auth/researchers',json=body).status_code,401)
        self.assertEqual(c.post('/auth/researchers',headers=patient,json=body).status_code,403)
        for extra in [{'role':'admin'},{'patient_id':self.pid}]: self.assertEqual(c.post('/auth/researchers',headers=admin,json={**body,**extra}).status_code,422)
        r=c.post('/auth/researchers',headers=admin,json=body);self.assertEqual(r.status_code,201,r.text);self.assertEqual(r.json()['role'],'researcher');self.assertIsNone(r.json()['patient_id']);self.assertNotIn('password_hash',r.json())
        self.assertEqual(c.post('/auth/researchers',headers=admin,json=body).status_code,409)
        researcher=self.login('role_researcher')
        self.assertEqual(c.get('/auth/me',headers=researcher).json()['role'],'researcher')
        self.assertEqual(c.post('/auth/researchers',headers=researcher,json={**body,'username':'another'}).status_code,403)
        self.assertEqual(c.post('/auth/accounts',headers=researcher,json={**body,'patient_id':self.pid}).status_code,403)
        for path in ['/patients',f'/patients/{self.pid}',f'/patients/{self.pid}/measurements']:
            self.assertEqual(c.get(path,headers=researcher).status_code,403)
        self.assertEqual(c.get(f'/patients/{self.pid}',headers=patient).status_code,200)
        self.assertEqual(c.post(f'/patients/{self.pid}/measurements',headers=researcher,json={'kind':'weight','value':60,'unit':'kg','measured_at':'2020-01-01T00:00:00Z'}).status_code,403)
        self.assertEqual(c.get('/research/models',headers=patient).status_code,403)
        self.assertEqual(c.get('/research/models',headers=researcher).status_code,200)
        self.assertEqual(c.get('/knowledge/topics',headers=researcher).status_code,200)
        result=ResearchResult(target='fixture',model='fixture',baseline_probability=.03,probability=.03,contributions={},additivity_error=0,warning='test',artifact_sha256='a'*64,versions={})
        with patch('app.services.research_service.run_research',return_value=result):
            a=c.post('/research/runs',headers=admin,json=RUN);b=c.post('/research/runs',headers=researcher,json=RUN)
            self.assertEqual(a.status_code,201,a.text);self.assertEqual(b.status_code,201,b.text)
            self.assertEqual(c.get('/research/runs',headers=researcher).json()[0]['id'],b.json()['id'])
            self.assertEqual(len(c.get('/research/runs',headers=researcher).json()),1)
            self.assertEqual(c.get('/research/runs/'+str(a.json()['id']),headers=researcher).status_code,404)
            self.assertEqual(c.get('/research/runs/'+str(b.json()['id']),headers=admin).status_code,404)
        scenario=ScenarioResponse(mode='basic',feature='bmi',baseline_value=29,alternative_value=26,baseline_probability=.03,alternative_probability=.02,delta=-.01,model='fixture',target='fixture',artifact_sha256='a'*64,elapsed_ms=1,warning='test')
        with patch('app.services.research_service.run_scenario',return_value=scenario):
            self.assertEqual(c.post('/research/scenarios',headers=researcher,json=SCENARIO).status_code,200)
            self.assertEqual(c.post('/research/scenarios',headers=patient,json=SCENARIO).status_code,403)
        self.assertEqual(c.post('/auth/logout',headers=researcher).status_code,204)
        self.assertEqual(c.get('/research/models',headers=researcher).status_code,401)
if __name__=='__main__':unittest.main()
