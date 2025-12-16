import sqlite3
conn = sqlite3.connect("campos.db")
cols = [r[1] for r in conn.execute("PRAGMA table_info(campos_chile)")]
for c in cols:
    print(c)
conn.close()