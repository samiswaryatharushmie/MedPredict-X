"""Run alone: disposable SQLite, real text/PDF extraction, mocked local AI."""
import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date
TEMP=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+(Path(TEMP.name)/'docs.db').as_posix()
from fastapi.testclient import TestClient
from app.main import app
from app.database.db import Base, SessionLocal, engine
from app.models.patient import Patient
from app.models.account import User
from app.core.security import hash_password
from app.services import document_assistant as docs

TEXT=b'The study evaluates calibration and discrimination. ROC-AUC measures ranking performance. The limitations include cross-sectional data and selection bias. No clinical validation was performed.'
def b64(raw): return base64.b64encode(raw).decode()

def pdf_bytes():
    # Minimal, valid one-page PDF with a real text stream; no extra test dependency.
    stream=b'BT /F1 12 Tf 20 100 Td (Calibration measures agreement between predicted and observed outcomes.) Tj ET'
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    data=b'%PDF-1.4\n'; offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(data));data+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
    start=len(data);data+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets[1:])+b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+str(start).encode()+b'\n%%EOF\n'
    return data

class DocumentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.url.get_backend_name()!='sqlite' or Path(engine.url.database)!=Path(TEMP.name)/'docs.db':raise RuntimeError('Run alone with disposable database')
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            p=Patient(first_name='Fictional',last_name='Example',gender='Unspecified',date_of_birth=date(1990,1,1));db.add(p);db.flush()
            for role in ('admin','researcher','patient'):
                db.add(User(username='docstest'+role,role=role,patient_id=p.id if role=='patient' else None,password_hash=hash_password('Test-only-password-123')))
            db.commit()
        cls.client=TestClient(app)
    @classmethod
    def tearDownClass(cls):
        cls.client.close();engine.dispose();TEMP.cleanup()
    def login(self,role):
        r=self.client.post('/auth/login',json={'username':'docstest'+role,'password':'Test-only-password-123'});self.assertEqual(r.status_code,200);return {'Authorization':'Bearer '+r.json()['access_token']}
    def payload(self,**kw):return {'file_type':'txt','file_base64':b64(TEXT),'question':'study limitations','mode':'fast','fictional_only':True,**kw}
    def test_text_and_no_match(self):
        r=docs.ask(b64(TEXT),'txt','study limitations','fast');self.assertEqual(r['status'],'evidence');self.assertIn('selection bias',r['evidence'][0]['text']);self.assertIsNone(r['evidence'][0]['page']);self.assertEqual(len(r['sha256']),64)
        with patch.object(docs,'generate') as g:
            self.assertEqual(docs.ask(b64(TEXT),'txt','astronomy telescope','fast',True)['status'],'unsupported');g.assert_not_called()
    def test_pdf_and_limits(self):
        r=docs.ask(b64(pdf_bytes()),'pdf','calibration','fast');self.assertEqual(r['status'],'evidence');self.assertEqual(r['evidence'][0]['page'],1);self.assertEqual(r['page_count'],1)
        for raw,kind in [(b'not a pdf','pdf'),(b'%PDF-1.4 broken','pdf'),(b'\x00bad','txt'),(b'x'*(docs.MAX_BYTES+1),'txt'),(b'  ','txt')]:
            with self.assertRaises(docs.DocumentError):docs.ask(b64(raw),kind,'calibration','fast')
    def test_ranking(self):
        pages=[{'page':1,'text':'football stadium players team match '*30},{'page':2,'text':'calibration predicted observed outcomes '*30}]
        chunks=docs.chunks(pages);self.assertEqual(docs.retrieve('calibration',chunks)[0]['page'],2);self.assertLessEqual(len(docs.retrieve('calibration',chunks)),3)
    def test_generation_and_fallback(self):
        with patch.object(docs,'generate',return_value='The study has selection bias [D1].') as g:
            self.assertEqual(docs.ask(b64(TEXT),'txt','limitations','fast',True)['status'],'generated');self.assertEqual(g.call_args.args[0],'phi3:latest')
        for answer in ['Invalid citation [D999].','No citation.']:
            with patch.object(docs,'generate',return_value=answer):self.assertEqual(docs.ask(b64(TEXT),'txt','limitations','fast',True)['status'],'fallback')
        with patch.object(docs,'generate',side_effect=TimeoutError):self.assertEqual(docs.ask(b64(TEXT),'txt','limitations','deep',True)['status'],'fallback')
    def test_api_permissions_validation(self):
        path='/knowledge/documents/ask';self.assertEqual(self.client.post(path,json=self.payload()).status_code,401)
        for role in ('admin','researcher','patient'):
            h=self.login(role);r=self.client.post(path,headers=h,json=self.payload());self.assertEqual(r.status_code,403 if role=='patient' else 200)
            if role!='patient':
                self.assertEqual(r.json()['status'],'evidence')
                for kw in [{'fictional_only':False},{'file_type':'exe'},{'file_base64':'!bad'},{'patient_id':1}]:self.assertEqual(self.client.post(path,headers=h,json=self.payload(**kw)).status_code,422)
                self.assertEqual(self.client.post(path,headers=h,content=b'x'*(docs.MAX_BODY+1)).status_code,413)
