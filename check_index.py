import sqlite3, os
from datetime import datetime

db = r'C:\Users\SAHIL\.gemini\antigravity\scratch\memex\chroma_db\file_tracking.db'
try:
    conn = sqlite3.connect(db)
    rows = conn.execute('SELECT file_path, mtime FROM file_tracking ORDER BY mtime DESC LIMIT 10').fetchall()
    print(f"Total indexed files: {conn.execute('SELECT COUNT(*) FROM file_tracking').fetchone()[0]}")
    print("\n--- Most recently indexed (newest first) ---")
    for r in rows:
        dt = datetime.fromtimestamp(r[1])
        print(f"  {dt.strftime('%Y-%m-%d %H:%M')}  |  {os.path.basename(r[0])}")
except Exception as e:
    print(f"Error: {e}")
