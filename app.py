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
                c.execute('INSERT OR IGNORE INTO lessons VALUES(?,?,?,?,?,?,?,?)',(f'{w}-{d}',w,d,m['title'],t,m['theory'],m['code'],json.dumps(m['qa'])))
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
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8000)
