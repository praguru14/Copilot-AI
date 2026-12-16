import os,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
tmp=tempfile.TemporaryDirectory()
os.environ['ACADEMY_DB']=str(Path(tmp.name)/'test.sqlite3')
os.environ['ACADEMY_PASSWORD']='test-password-123'
from app import app
from rag import cosine,chunks
class Smoke(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.auth=('owner','test-password-123')
    def test_auth(self):
        self.assertEqual(self.client.get('/api/progress').status_code,401)
        self.assertEqual(self.client.get('/health/live').status_code,200)
    def test_progress(self):
        self.assertEqual(len(self.client.get('/api/lessons',auth=self.auth).json()),144)
        self.assertEqual(self.client.put('/api/progress',json={'done':{'0-0':True}},auth=self.auth).status_code,200)
        self.assertTrue(self.client.get('/api/progress',auth=self.auth).json()['done']['0-0'])
    def test_plan(self):
        r=self.client.post('/api/agent/plan',json={'minutes':180,'days':6},auth=self.auth)
        self.assertEqual(r.status_code,200)
        self.assertEqual(len(r.json()['plan']),6)
    def test_retrieval_math(self):
        self.assertAlmostEqual(cosine([1,0],[1,0]),1)
        self.assertGreater(len(chunks('a'*2000)),1)
    def test_interview(self):
        self.assertEqual(self.client.get('/api/interview/question?category=java',auth=self.auth).status_code,200)
        self.assertEqual(self.client.get('/api/interview/history',auth=self.auth).status_code,200)
    def test_ready(self):
        self.assertEqual(self.client.get('/health/ready',auth=self.auth).status_code,200)
