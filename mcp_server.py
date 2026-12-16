"""Read-only MCP server over stdio; launch separately from FastAPI."""
from mcp.server.fastmcp import FastMCP
from app import connect
from learning_agent import snapshot, prioritize, schedule
mcp=FastMCP('AI Engineering Academy')

@mcp.tool()
def learning_progress() -> dict:
    rows=snapshot(connect)
    weak,pending=prioritize(rows)
    return {'total':len(rows),'completed':sum(r['done'] for r in rows),'weak':len(weak),'pending':len(pending)}

@mcp.tool()
def weak_topics() -> list[dict]:
    return prioritize(snapshot(connect))[0]

@mcp.tool()
def study_plan(minutes:int=180,days:int=6) -> list[dict]:
    if not 30<=minutes<=360 or not 1<=days<=14:
        raise ValueError('minutes 30–360; days 1–14')
    return schedule(snapshot(connect),minutes,days)

if __name__=='__main__':
    mcp.run(transport='stdio')
