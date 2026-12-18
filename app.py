from pathlib import Path
import json, sqlite3
from contextlib import closing
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
ROOT=Path(__file__).resolve().parent
DB=ROOT/'academy.sqlite3'
app=FastAPI(title='AI Engineering Academy')
class Progress(BaseModel):
    done: dict[str,bool]=Field(default_factory=dict)
    notes: dict[str,str]=Field(default_factory=dict)
    weak: dict[str,bool]=Field(default_factory=dict)
    gates: dict[str,bool]=Field(default_factory=dict)
    quiz: dict[str,str]=Field(default_factory=dict)
def connect():
    c=sqlite3.connect(DB,timeout=10)
    c.execute('PRAGMA foreign_keys=ON')
    return c
def init():
    with closing(connect()) as c, c:
        c.executescript('''CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY, week INTEGER, day INTEGER, title TEXT, task TEXT, theory TEXT, code TEXT, questions TEXT); CREATE TABLE IF NOT EXISTS progress(lesson_id TEXT PRIMARY KEY REFERENCES lessons(id), done INTEGER NOT NULL, note TEXT NOT NULL, weak INTEGER NOT NULL, confidence TEXT NOT NULL); CREATE TABLE IF NOT EXISTS projects(month INTEGER PRIMARY KEY CHECK(month BETWEEN 0 AND 5), completed INTEGER NOT NULL);''')
        for w,m in enumerate(json.loads((ROOT/'curriculum.json').read_text())):
            for d,t in enumerate(m['tasks']):
                c.execute('INSERT INTO lessons VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,task=excluded.task,theory=excluded.theory,code=excluded.code,questions=excluded.questions',(f'{w}-{d}',w,d,m['title'],t,m['theory'],m['code'],json.dumps(m['qa'])))
init()
@app.get('/')
def home(): return FileResponse(ROOT/'index.html')
@app.get('/api/progress')
def read_progress():
    p=Progress()
    with closing(connect()) as c:
        for k,d,n,w,q in c.execute('SELECT * FROM progress'):
            p.done[k]=bool(d);p.notes[k]=n;p.weak[k]=bool(w);p.quiz[k]=q
        p.gates={str(k):bool(v) for k,v in c.execute('SELECT * FROM projects')}
    return p
@app.put('/api/progress')
def write_progress(p:Progress):
    keys=set(p.done)|set(p.notes)|set(p.weak)|set(p.quiz)
    with closing(connect()) as c,c:
        valid={r[0] for r in c.execute('SELECT id FROM lessons')}
        if not keys<=valid or not set(p.gates)<=set(map(str,range(6))): raise HTTPException(422,'Invalid lesson or project ID')
        c.execute('DELETE FROM progress');c.execute('DELETE FROM projects')
        c.executemany('INSERT INTO progress VALUES(?,?,?,?,?)',[(k,int(p.done.get(k,False)),p.notes.get(k,''),int(p.weak.get(k,False)),p.quiz.get(k,'')) for k in keys])
        c.executemany('INSERT INTO projects VALUES(?,?)',[(int(k),int(v)) for k,v in p.gates.items()])
    return {'saved':True}
@app.get('/api/lessons')
def lessons():
    with closing(connect()) as c:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute('SELECT * FROM lessons ORDER BY week,day')]

# V4: local Ollama tutor
import os
from urllib.request import Request, urlopen
from urllib.error import URLError
OLLAMA = 'http://127.0.0.1:11434'
MODEL = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
class TutorRequest(BaseModel):
    question: str = Field(min_length=1,max_length=8000)
    lesson_id: str
    mode: str = 'explain'
    history: list[dict[str,str]] = Field(default_factory=list,max_length=12)

def ollama(path, payload=None, timeout=120):
    try:
        req = Request(OLLAMA+path, data=json.dumps(payload).encode() if payload is not None else None, headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=timeout) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError, OSError):
        raise HTTPException(503, 'Ollama unavailable or model not installed. Start Ollama and run: ollama pull '+MODEL)

@app.get('/api/tutor/status')
def tutor_status():
    models = ollama('/api/tags',timeout=5).get('models',[])
    return {'model':MODEL,'ready':any(m.get('name')==MODEL for m in models)}

@app.post('/api/tutor/chat')
def tutor_chat(p:TutorRequest):
    modes={'explain':'Explain clearly with examples.','exercise':'Create a practice exercise with hints, not the solution unless requested.','review':'Review supplied code for correctness, edge cases and tests.','practice':'Ask one practice question or evaluate the supplied answer.'}
    if p.mode not in modes: raise HTTPException(422,'Invalid tutor mode')
    with closing(connect()) as c:
        lesson=c.execute('SELECT title,task,theory,code FROM lessons WHERE id=?',(p.lesson_id,)).fetchone()
    if not lesson: raise HTTPException(422,'Invalid lesson ID')
    messages=[{'role':'system','content':'You are a local AI engineering tutor. Be accurate, acknowledge uncertainty, and never claim to execute code. '+modes[p.mode]+' Current lesson: '+json.dumps(lesson)}]
    for m in p.history:
        if m.get('role') not in ('user','assistant') or len(m.get('content',''))>12000: raise HTTPException(422,'Invalid history')
        messages.append({'role':m['role'],'content':m.get('content','')})
    messages.append({'role':'user','content':p.question})
    result=ollama('/api/chat',{'model':MODEL,'messages':messages,'stream':False,'options':{'num_predict':1024}})
    answer=result.get('message',{}).get('content')
    if not answer: raise HTTPException(502,'Empty model response')
    return {'answer':answer,'model':MODEL}

# Independent career practice progress, preserving AI lesson records.
with closing(connect()) as c,c:
    c.execute("CREATE TABLE IF NOT EXISTS career_progress (day TEXT PRIMARY KEY REFERENCES lessons(id), status TEXT NOT NULL, notes TEXT NOT NULL, backend_done INTEGER NOT NULL)")
@app.get('/api/career')
def career():
    with closing(connect()) as c:
        rows=c.execute('SELECT day,status,notes,backend_done FROM career_progress').fetchall()
    return {'weeks':json.loads((ROOT/'career_plan.json').read_text(encoding='utf-8')),'progress':{k:{'status':s,'notes':n,'backend_done':bool(b)} for k,s,n,b in rows}}
class CareerProgress(BaseModel):
    status:str=''
    notes:str=Field(default='',max_length=20000)
    backend_done:bool=False
@app.put('/api/career/{day}')
def career_save(day:str,p:CareerProgress):
    if p.status not in ('','attempted','with_help','independent','revised'): raise HTTPException(422,'Invalid status')
    with closing(connect()) as c,c:
        if not c.execute('SELECT 1 FROM lessons WHERE id=?',(day,)).fetchone(): raise HTTPException(422,'Invalid day')
        c.execute('INSERT INTO career_progress VALUES(?,?,?,?) ON CONFLICT(day) DO UPDATE SET status=excluded.status,notes=excluded.notes,backend_done=excluded.backend_done',(day,p.status,p.notes,int(p.backend_done)))
    return {'saved':True}


# Require HTTP Basic authentication for hosted deployments.
import os, secrets, base64, binascii
from fastapi import Request
from fastapi.responses import JSONResponse

@app.middleware("http")
async def protect_academy(request: Request, call_next):
    password = os.getenv("ACADEMY_PASSWORD")
    if not password and not os.getenv("RENDER"):
        return await call_next(request)
    if not password:
        return JSONResponse({"detail": "Authentication not configured"}, status_code=503)
    valid = False
    try:
        scheme, encoded = request.headers.get("Authorization", "").split(" ", 1)
        if scheme.lower() == "basic":
            username, supplied = base64.b64decode(encoded, validate=True).split(b":", 1)
            valid = secrets.compare_digest(username, b"academy") & secrets.compare_digest(supplied, password.encode())
    except (ValueError, binascii.Error):
        pass
    if not valid:
        return JSONResponse({"detail": "Authentication required"}, status_code=401,
                            headers={"WWW-Authenticate": 'Basic realm="Academy", charset="UTF-8"', "Cache-Control": "no-store"})
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8000)
