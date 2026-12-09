"""Run alone in backend. Disposable SQLite, locally trained ML artifacts required."""
import os,tempfile,unittest,json
from pathlib import Path
from datetime import date
TEMP=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+(Path(TEMP.name)/'domains.db').as_posix()
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from app.main import app
from app.database.db import engine,SessionLocal
from app.core.security import hash_password
from app.models.account import User
from app.models.patient import Patient
from app.schemas.research import DOMAIN_FEATURES
from sqlalchemy import text,event
from datetime import datetime,timezone
@event.listens_for(engine, "connect")
def sqlite_setup(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")
    connection.create_function("now",0,lambda:datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
P='Disposable-test-password-14'
F={'age':45,'sex_code':2,'bmi':29,'waist_cm':95,'smoking_code':0,'sitting_minutes':360,'sleep_hours':7,'systolic':125,'diastolic':78,'hba1c':5.5,'total_cholesterol':190,'hdl_cholesterol':50}
class DomainTest(unittest.TestCase):
 def test_migration_and_domains(self):
    if engine.url.get_backend_name()!='sqlite' or Path(engine.url.database)!=Path(TEMP.name)/'domains.db': raise RuntimeError('Run alone in fresh Python process')
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    command.upgrade(cfg,'c82d10f6a341')
    with SessionLocal() as db:
        p=Patient(first_name='Fictional',last_name='Fixture',gender='Unspecified',date_of_birth=date(1990,1,1));db.add(p);db.flush()
        a=User(username='domain_admin',role='admin',password_hash=hash_password(P));db.add_all([a,User(username='domain_researcher',role='researcher',password_hash=hash_password(P)),User(username='domain_patient',role='patient',patient_id=p.id,password_hash=hash_password(P))]);db.flush()
        old={'target':'legacy fixture','model':'fixture','baseline_probability':.1,'probability':.1,'contributions':{},'additivity_error':0,'warning':'fixture','artifact_sha256':'a'*64,'versions':{}}
        db.execute(text("INSERT INTO research_runs (user_id,mode,artifact_sha256,features,result,created_at) VALUES (:uid,'basic',:sha,:f,:r,CURRENT_TIMESTAMP)"),{'uid':a.id,'sha':'a'*64,'f':json.dumps({k:F[k] for k in DOMAIN_FEATURES['glycemic']['basic']}),'r':json.dumps(old)});db.commit()
    command.upgrade(cfg,'head');command.check(cfg)
    with TestClient(app) as c:
        def login(name):
            r=c.post('/auth/login',json={'username':name,'password':P});self.assertEqual(r.status_code,200,r.text);return {'Authorization':'Bearer '+r.json()['access_token']}
        a=login('domain_admin');b=login('domain_researcher');p=login('domain_patient')
        self.assertEqual(c.get('/research/runs',headers=a).json()[0]['domain'],'glycemic')
        self.assertEqual(c.get('/research/models',headers=a).json()['domain'],'glycemic')
        self.assertEqual(c.get('/research/models?domain=unknown',headers=a).status_code,422)
        for domain,features in DOMAIN_FEATURES.items():
            print("Testing",domain,flush=True)
            self.assertEqual(c.get('/research/analytics/'+domain).status_code,401)
            self.assertEqual(c.get('/research/analytics/'+domain,headers=p).status_code,403)
            meta=c.get('/research/models?domain='+domain,headers=b).json();self.assertEqual(meta['domain'],domain)
            evidence=c.get('/research/analytics/'+domain,headers=b);self.assertEqual(evidence.status_code,200,evidence.text)
            for mode,keys in features.items():
                req={'domain':domain,'mode':mode,'fictional_data':True,'features':{k:F[k] for k in keys}}
                self.assertEqual(meta['modes'][mode],list(keys))
                self.assertEqual(c.post('/research/runs',headers=b,json={**req,'fictional_data':False}).status_code,422)
                self.assertEqual(c.post('/research/runs',headers=b,json={**req,'features':{**req['features'],'extra':1}}).status_code,422)
                self.assertEqual(c.post('/research/runs',headers=p,json=req).status_code,403)
                s=c.post('/research/scenarios',headers=b,json={'baseline':req,'feature':'bmi','alternative_value':26});self.assertEqual(s.status_code,200,s.text);self.assertEqual(s.json()['domain'],domain)
                self.assertEqual(s.json()['artifact_sha256'],evidence.json()['modes'][mode]['artifact_sha256'])
                r=c.post('/research/runs',headers=b,json=req);self.assertEqual(r.status_code,201,r.text)
                row=r.json();self.assertEqual(row['domain'],domain);self.assertEqual(row['result']['target'],s.json()['target']);self.assertAlmostEqual(row['result']['probability'],s.json()['baseline_probability'],places=9)
                self.assertAlmostEqual(row['result']['probability']-row['result']['baseline_probability'],sum(row['result']['contributions'].values()),places=9)
                self.assertEqual(c.get('/research/runs/'+str(row['id']),headers=a).status_code,404)
        self.assertEqual(len(c.get('/research/runs',headers=b).json()),12)
        self.assertEqual(len(c.get('/research/runs',headers=a).json()),1)
    engine.dispose()
if __name__=='__main__':unittest.main()
