FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m academy && mkdir /data && chown academy:academy /data
COPY app.py database.py operations.py rag.py learning_agent.py interviews.py mcp_server.py curriculum.json index.html ./
COPY self-assessment/index.html ./self-assessment/index.html
USER academy
ENV ACADEMY_HOST=0.0.0.0 ACADEMY_DB=/data/academy.sqlite3 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python","app.py"]
