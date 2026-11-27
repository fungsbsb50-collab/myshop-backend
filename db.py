import psycopg

def get_connection():
    return psycopg.connect(
        host="localhost",      # 数据库在哪台机器
        port="5432",           # PostgreSQL 默认端口
        dbname="myshop",     # 数据库名 -- name of the db
        user="postgres",       # 用户名 -- role: superUser
        password="Mo0@en=Moo*n!"     # 安装时设置的密码 -- pwd
    )