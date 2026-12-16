"""Copy V3–V7 SQLite data into a fresh initialized PostgreSQL database."""
import os, sqlite3, sys
from contextlib import closing
if not os.getenv('DATABASE_URL'): raise SystemExit('Set DATABASE_URL first')
from pathlib import Path
if len(sys.argv)!=2 or not Path(sys.argv[1]).is_file(): raise SystemExit('Usage: python migrate_sqlite.py EXISTING_SQLITE_FILE')
from app import connect
tables={'progress':5,'projects':2,'rag_chunks':6,'interview_attempts':7}
with closing(sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro',uri=True)) as source, closing(connect()) as target,target:
    for table,n in tables.items():
        if target.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]: raise SystemExit('Target must be empty: '+table)
        if not source.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone(): continue
        rows=source.execute('SELECT * FROM '+table).fetchall()
        target.executemany('INSERT INTO '+table+' VALUES('+','.join(['?']*n)+')',rows)
    target.execute("SELECT setval(pg_get_serial_sequence('interview_attempts','id'), COALESCE(MAX(id),1), COUNT(*)>0) FROM interview_attempts")
print('Migration complete')
