"""Single-owner HTTP Basic authentication and operational endpoints."""
import os, secrets, logging, time, base64
from contextlib import closing
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
log=logging.getLogger('uvicorn.error')
def install_operations(app,connect):
    user=os.getenv('ACADEMY_USER','owner')
    password=os.getenv('ACADEMY_PASSWORD','')
    if os.getenv('ACADEMY_HOST','127.0.0.1') not in ('127.0.0.1','localhost','::1') and not password:
        raise RuntimeError('ACADEMY_PASSWORD required for non-loopback binding')
    if password and len(password)<12: raise RuntimeError('Use a password of at least 12 characters')
    from prometheus_client import CollectorRegistry
    registry=CollectorRegistry()
    requests=Counter('academy_http_requests','HTTP requests',['method','status'],registry=registry)
    latency=Histogram('academy_http_seconds','HTTP latency',registry=registry)
    @app.middleware('http')
    async def guard(request:Request,call_next):
        start=time.monotonic()
        status=500
        try:
            if password and request.url.path!='/health/live':
                try:
                    scheme,token=request.headers.get('authorization','').split(' ',1)
                    u,p=base64.b64decode(token,validate=True).decode().split(':',1)
                    valid=scheme.lower()=='basic' and secrets.compare_digest(u.encode(),user.encode()) and secrets.compare_digest(p.encode(),password.encode())
                except (ValueError,UnicodeError): valid=False
                if not valid:
                    status=401
                    return Response(status_code=401,headers={'WWW-Authenticate':'Basic realm="Academy"'})
            if request.method not in ('GET','HEAD','OPTIONS'):
                origin=request.headers.get('origin')
                allowed=os.getenv('ACADEMY_ORIGIN',str(request.base_url).rstrip('/'))
                if origin and origin!=allowed:
                    status=403
                    return JSONResponse({'detail':'Origin rejected'},status_code=403)
            response=await call_next(request)
            status=response.status_code
            response.headers['X-Content-Type-Options']='nosniff'
            response.headers['X-Frame-Options']='DENY'
            response.headers['Cache-Control']='no-store'
            return response
        finally:
            requests.labels(request.method,status).inc()
            latency.observe(time.monotonic()-start)
            log.info('academy method=%s status=%s duration_ms=%.1f',request.method,status,(time.monotonic()-start)*1000)
    @app.get('/health/live')
    def live(): return {'status':'ok'}
    @app.get('/health/ready')
    def ready():
        try:
            with closing(connect()) as c: c.execute('SELECT 1').fetchone()
            return {'database':'ok'}
        except Exception: return JSONResponse({'database':'unavailable'},status_code=503)
    @app.get('/metrics')
    def metrics(): return Response(generate_latest(registry),media_type=CONTENT_TYPE_LATEST)
