"""V6 bounded learning workflow; deterministic scheduling with optional local LLM coaching."""
from contextlib import closing
from datetime import date, timedelta
from typing import TypedDict
import json
from langgraph.graph import StateGraph, START, END

def snapshot(connect):
    with closing(connect()) as c:
        c.row_factory=__import__('sqlite3').Row
        rows=[dict(r) for r in c.execute("""SELECT l.id,l.week,l.day,l.title,l.task,COALESCE(p.done,0) done,COALESCE(p.weak,0) weak,COALESCE(p.confidence,'') confidence FROM lessons l LEFT JOIN progress p ON l.id=p.lesson_id ORDER BY l.week,l.day""")]
    return rows

def prioritize(rows):
    weak=[r for r in rows if r['weak'] or r['confidence'] in ('Cannot explain','Can explain with help')]
    pending=[r for r in rows if not r['done']]
    return weak,pending

def schedule(rows, minutes, days, start=None):
    weak,pending=prioritize(rows)
    start=start or date.today()
    result=[]
    for i in range(days):
        review=weak[i%len(weak)] if weak else None
        lesson=pending[i] if i<len(pending) else None
        if review and lesson and review['id']==lesson['id']:
            lesson=next((r for r in pending[i+1:] if r['id']!=review['id']),None)
        practice=minutes*2//5
        revision=minutes//5 if review else 0
        result.append({'date':(start+timedelta(days=i)).isoformat(),'review':review,'lesson':lesson,'revision_minutes':revision,'lesson_minutes':minutes-practice-revision,'practice_minutes':practice})
    return result

class State(TypedDict,total=False):
    minutes:int
    days:int
    use_ai:bool
    rows:list
    plan:list
    summary:dict
    coaching:str
    trace:list

def build_agent(connect,ollama,model):
    def assess(s):
        rows=snapshot(connect)
        weak,pending=prioritize(rows)
        return {'rows':rows,'summary':{'total':len(rows),'completed':sum(r['done'] for r in rows),'weak':len(weak),'pending':len(pending)},'trace':['assess progress']}
    def plan(s):
        return {'plan':schedule(s['rows'],s['minutes'],s['days']),'trace':s['trace']+['prioritize revision and schedule']}
    def coach(s):
        advice='Follow the scheduled lessons, solve one coding problem per session, and update confidence after practice.'
        if s['use_ai']:
            result=ollama('/api/chat',{'model':model,'stream':False,'messages':[{'role':'system','content':'Give concise study coaching and one coding challenge based on this plan. Do not change dates or claim to execute code.'},{'role':'user','content':json.dumps({'summary':s['summary'],'plan':s['plan']})}],'options':{'num_predict':500}})
            advice=result.get('message',{}).get('content') or advice
        return {'coaching':advice,'trace':s['trace']+['local AI coaching' if s['use_ai'] else 'offline rule-based coaching']}
    g=StateGraph(State)
    g.add_node('assess',assess);g.add_node('plan',plan);g.add_node('coach',coach)
    g.add_edge(START,'assess');g.add_edge('assess','plan');g.add_edge('plan','coach');g.add_edge('coach',END)
    return g.compile()
