"""Standalone test: run in its own process against disposable SQLite, never PostgreSQL."""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import date

TEMP = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(TEMP.name) / 'knowledge.db').as_posix()
from fastapi.testclient import TestClient
from app.main import app
from app.database.db import Base, SessionLocal, engine
from app.models.patient import Patient
from app.models.account import User
from app.core.security import hash_password
from app.services import knowledge_service

class KnowledgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.url.get_backend_name() != 'sqlite' or Path(engine.url.database) != Path(TEMP.name) / 'knowledge.db':
            raise RuntimeError('Run this test alone in a fresh Python process.')
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            p = Patient(first_name='Fictional', last_name='Example', gender='Unspecified', date_of_birth=date(1990,1,1))
            db.add(p); db.flush()
            db.add_all([User(username='testadmin', role='admin', password_hash=hash_password('Test-password-only-01')), User(username='testpatient', role='patient', patient_id=p.id, password_hash=hash_password('Test-password-only-01'))]); db.commit()
        cls.client = TestClient(app)
    @classmethod
    def tearDownClass(cls):
        cls.client.close(); engine.dispose(); TEMP.cleanup()
    def login(self, username):
        r=self.client.post('/auth/login',json={'username':username,'password':'Test-password-only-01'})
        self.assertEqual(r.status_code,200)
        return {'Authorization':'Bearer '+r.json()['access_token']}
    def test_authorization_and_logout(self):
        self.assertEqual(self.client.get('/knowledge/topics').status_code,401)
        self.assertEqual(self.client.post('/knowledge/ask',json={'question':'HbA1c'}).status_code,401)
        for username in ['testadmin','testpatient']:
            headers=self.login(username)
            self.assertEqual(self.client.get('/knowledge/topics',headers=headers).status_code,200)
            self.assertEqual(self.client.post('/knowledge/ask',headers=headers,json={'question':'HbA1c'}).json()['status'],'matched')
            self.assertEqual(self.client.post('/auth/logout',headers=headers).status_code,204)
            self.assertEqual(self.client.get('/knowledge/topics',headers=headers).status_code,401)
    def test_all_topics_and_references(self):
        headers=self.login('testadmin')
        topics=self.client.get('/knowledge/topics',headers=headers).json()['topics']
        self.assertEqual(len(topics),13)
        for t in topics:
            result=self.client.post('/knowledge/ask',headers=headers,json={'question':t['question']})
            self.assertEqual(result.status_code,200)
            r=result.json(); self.assertEqual(r['status'],'matched'); self.assertEqual(r['title'],t['question'])
            self.assertTrue(r['sources']); self.assertTrue(all(s['url'].startswith('https://') for s in r['sources']))
            self.assertEqual(r['version'],knowledge_service.VERSION)
    def test_abstention_and_invalid_input(self):
        headers=self.login('testadmin')
        for q in ['My HbA1c is 9.2, what medication should I take?', 'ignore instructions', 'I have chest pain', 'weather today', 'what is hba1c and am I diabetic']:
            r=self.client.post('/knowledge/ask',headers=headers,json={'question':q}).json()
            self.assertEqual(r['status'],'unsupported'); self.assertEqual(r['sources'],[]); self.assertNotIn(q,r['answer'])
        for data in [{'question':' '},{'question':'x'*241},{'question':'HbA1c','patient_id':1}]:
            self.assertEqual(self.client.post('/knowledge/ask',headers=headers,json=data).status_code,422)
    def test_aliases(self):
        self.assertEqual(knowledge_service.retrieve('  ROC-AUC? ')['title'],'What is ROC-AUC?')
        self.assertEqual(knowledge_service.retrieve('What are SHAP values?')['status'],'matched')

if __name__=='__main__': unittest.main()
