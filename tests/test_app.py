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

    def test_invalid_progress(self):
        self.assertEqual(self.client.put('/api/progress',json={'done':{'invalid':True}},auth=self.auth).status_code,422)
    def test_origin(self):
        self.assertEqual(self.client.put('/api/progress',json={},auth=self.auth,headers={'Origin':'https://invalid.example'}).status_code,403)
    def test_metrics(self):
        self.assertIn('academy_http_requests',self.client.get('/metrics',auth=self.auth).text)
    def test_mocked_ai_pipeline(self):
        from app import knowledge, interviews
        from unittest.mock import patch
        import json
        def fake(path,payload):
            if path=='/api/embed': return {'embeddings':[[1.,0.] for _ in payload['input']]}
            return {'message':{'content':json.dumps({'correctness':4,'depth':4,'clarity':4,'tradeoffs':4,'feedback':'Practice feedback'})}}
        with patch.object(knowledge,'ollama',fake),patch.object(interviews,'ollama',fake):
            r=self.client.post('/api/rag/documents',files={'file':('test.txt',b'Example retrieval text')},auth=self.auth)
            self.assertEqual(r.status_code,200)
            doc=r.json()['id']
            try:
                r=self.client.post('/api/rag/search',json={'question':'Example'},auth=self.auth)
                self.assertEqual(r.status_code,200)
                self.assertTrue(r.json())
                r=self.client.post('/api/interview/evaluate',json={'question_id':'java:0','answer':'Equal objects have equal hashes.'},auth=self.auth)
                self.assertEqual(r.status_code,200)
                self.assertEqual(r.json()['score'],80)
            finally:
                self.client.delete('/api/rag/documents/'+doc,auth=self.auth)
    def test_schedule_no_duplicate_new_lessons(self):
        from learning_agent import schedule
        rows=[{'id':str(i),'done':0,'weak':i==0,'confidence':''} for i in range(6)]
        plan=schedule(rows,180,6)
        ids=[d['lesson']['id'] for d in plan if d['lesson']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertTrue(all(d['lesson_minutes']+d['revision_minutes']+d['practice_minutes']==180 for d in plan))
