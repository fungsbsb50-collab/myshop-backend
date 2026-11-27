from db import get_connection

conn = get_connection() # connection, 它会返回一个连接对象，赋值给 conn。
cur = conn.cursor() # 游标是真正执行 SQL 的工具。 你可以把它理解成“一支笔”，conn 是“纸”，cur 是“在这张纸上写 SQL 的笔”。

cur.execute("SELECT id, name, price FROM products LIMIT 5;") # 用游标执行一条 SQL 语句：从 products 表里查 id、name、price，只取前 5 条。
rows = cur.fetchall() # get all the data, fetch, rows --> records, [()]

# cur.fetchall()	取所有结果（列表）
# cur.fetchone()	取第一条结果（元组） (...)
# cur.fetchmany(n)	取前 n 条结果（列表）

for row in rows:
    print(row)

cur.close() # 关闭游标和连接。就像用完笔要盖笔帽，用完通道要关掉。 不关的话，连接会一直占着数据库的资源。
conn.close()

# 连接数有限：PostgreSQL 默认最多允许 100 个并发连接。如果你写了个循环，每次都不关连接，很快就会把名额占满。占满后，新的连接请求会被拒绝，报错 too many clients already。
# 内存和 CPU 开销：每个连接在数据库服务器上都会分配一定的内存（比如用于缓存查询计划、会话状态等）。连接越多，数据库服务器的内存压力越大。
# 锁和事务：如果你开启了事务但没提交也没关闭，数据库会一直保留相关的锁和回滚段，可能阻塞其他操作。