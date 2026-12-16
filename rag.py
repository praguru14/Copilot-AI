"""Local vector retrieval, stored in SQLite. No external vector service."""
import hashlib
import io
import json
import math
from pathlib import Path
from contextlib import closing
from fastapi import HTTPException
from pypdf import PdfReader

def chunks(text, size=1000, overlap=150):
    text=text.strip()
    return [text[i:i+size] for i in range(0,len(text),size-overlap) if text[i:i+size].strip()]

def cosine(a,b):
    if len(a)!=len(b): return -1
    norm=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    return sum(x*y for x,y in zip(a,b))/norm if norm else -1

class Knowledge:
    def __init__(self, connect, ollama, model):
        self.connect,self.ollama,self.model=connect,ollama,model
        with closing(connect()) as c,c:
            c.execute("CREATE TABLE IF NOT EXISTS rag_chunks (doc TEXT, source TEXT, part INTEGER, body TEXT, model TEXT, vector TEXT, PRIMARY KEY(doc,part,model))")
    def embed(self,texts):
        out=[]
        for i in range(0,len(texts),16):
            batch=texts[i:i+16]
            vectors=self.ollama('/api/embed',{'model':self.model,'input':batch}).get('embeddings',[])
            if len(vectors)!=len(batch) or any(not v for v in vectors):
                raise HTTPException(502,'Invalid embedding response')
            out.extend(vectors)
        return out
    def store(self,doc,items):
        if not items: raise HTTPException(422,'No extractable text')
        if len(items)>500: raise HTTPException(413,'Too many chunks; split document')
        vectors=self.embed([body for _,body in items])
        with closing(self.connect()) as c,c:
            c.execute('DELETE FROM rag_chunks WHERE doc=? AND model=?',(doc,self.model))
            c.executemany('INSERT INTO rag_chunks VALUES(?,?,?,?,?,?)',[(doc,source,i,body,self.model,json.dumps(v)) for i,((source,body),v) in enumerate(zip(items,vectors))])
        return len(items)
    def curriculum(self, path):
        raw=path.read_bytes()
        doc='curriculum:'+hashlib.sha256(raw).hexdigest()
        with closing(self.connect()) as c:
            if c.execute('SELECT 1 FROM rag_chunks WHERE doc=? AND model=?',(doc,self.model)).fetchone(): return 0
        items=[]
        for i,w in enumerate(json.loads(raw)):
            body=json.dumps(w,ensure_ascii=False)
            items.extend((f'Curriculum week {i+1}: {w["title"]}',part) for part in chunks(body))
        count=self.store(doc,items)
        with closing(self.connect()) as c,c:
            c.execute("DELETE FROM rag_chunks WHERE doc LIKE 'curriculum:%' AND doc!=? AND model=?",(doc,self.model))
        return count
    def upload(self,name,raw):
        name=Path(name).name
        ext=Path(name).suffix.lower()
        try:
            if ext=='.pdf':
                reader=PdfReader(io.BytesIO(raw))
                if len(reader.pages)>100: raise HTTPException(413,'Maximum 100 PDF pages')
                pages=[(f'{name}, page {i+1}',p.extract_text() or '') for i,p in enumerate(reader.pages)]
            elif ext in ('.txt','.md'):
                pages=[(name,raw.decode('utf-8'))]
            else: raise HTTPException(415,'Use PDF, TXT or MD')
        except HTTPException: raise
        except Exception: raise HTTPException(422,'Cannot read document')
        items=[(source,part) for source,body in pages for part in chunks(body)]
        doc='upload:'+hashlib.sha256(name.encode()+b'\\0'+raw).hexdigest()
        return {'id':doc,'chunks':self.store(doc,items)}
    def search(self,question,k=5):
        q=self.embed([question])[0]
        with closing(self.connect()) as c:
            rows=c.execute('SELECT source,part,body,vector FROM rag_chunks WHERE model=?',(self.model,)).fetchall()
        ranked=sorted([(cosine(q,json.loads(v)),source,part,body) for source,part,body,v in rows],reverse=True)[:k]
        return [{'id':i+1,'source':s,'chunk':p+1,'text':b,'score':round(score,4)} for i,(score,s,p,b) in enumerate(ranked) if score>0]
    def documents(self):
        with closing(self.connect()) as c:
            return [{'id':d,'source':s,'chunks':n} for d,s,n in c.execute('SELECT doc,MIN(source),COUNT(*) FROM rag_chunks WHERE model=? GROUP BY doc',(self.model,))]
    def delete(self,doc):
        if not doc.startswith('upload:'): raise HTTPException(422,'Only uploaded documents can be deleted')
        with closing(self.connect()) as c,c:
            c.execute('DELETE FROM rag_chunks WHERE doc=?',(doc,))
