from db import get_connection
from psycopg2.extras import RealDictCursor

conn = get_connection()
cur = conn.cursor(cursor_factory=RealDictCursor)

cur.execute('SELECT id, name, price FROM products LIMIT 3')
rows = cur.fetchall()

for row in rows:
    print(row)

cur.close()
conn.close()
