"""Windows-friendly first-time configuration. Root password is never written."""
from pathlib import Path
from getpass import getpass
import secrets,sys
from dotenv import set_key
from django.core.management.utils import get_random_secret_key
BASE=Path(__file__).resolve().parent
file=BASE/".env"
if file.exists():
    print("已发现 .env，保留现有数据库和密钥。如需修改请编辑 .env 文件。")
    sys.exit(0)
def ask(prompt,default):
    return input(f"{prompt} [{default}]: ").strip() or default
print("\nLUMEN 光野商城 · 首次配置")
print("1. MySQL（推荐）：使用本机 MySQL root 自动创建商城数据库与专用账户")
print("2. MySQL 手动：已有数据库与专用账户")
print("3. SQLite（仅离线演示，不是正式 MySQL 部署）")
choice=ask("选择","1")
if choice not in ("1","2","3"):
    print("选择无效，请重新运行。");sys.exit(1)
data={"DJANGO_SECRET_KEY":get_random_secret_key(),"DJANGO_DEBUG":"1","DJANGO_ALLOWED_HOSTS":"localhost,127.0.0.1,[::1]","DJANGO_HTTPS":"0","DB_ENGINE":"mysql","MAIL_MODE":"console"}
if choice=="3":
    data["DB_ENGINE"]="sqlite"
else:
    try:
        import MySQLdb
    except ImportError:
        print("没有安装 mysqlclient，请先安装 requirements.txt。");sys.exit(1)
    try:
        host=ask("MySQL 主机","127.0.0.1")
        port=int(ask("MySQL 端口","3306"))
        if not 1<=port<=65535:raise ValueError("端口无效")
        if choice=="1":
            if host not in ("127.0.0.1","localhost"):
                print("自动建库仅用于本机，请选择 2 手动配置其他服务器。");sys.exit(1)
            root=ask("MySQL 管理账号","root")
            root_password=getpass("输入安装 MySQL 时设置的 root 密码（输入不显示）：")
            db="lumen_shop"
            user="lumen_"+secrets.token_hex(5)
            password=secrets.token_urlsafe(24)
            connection=MySQLdb.connect(host=host,port=port,user=root,passwd=root_password,charset="utf8mb4")
            try:
                cur=connection.cursor()
                cur.execute("CREATE DATABASE IF NOT EXISTS lumen_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                cur.execute("CREATE USER %s@'localhost' IDENTIFIED BY %s",(user,password))
                cur.execute("GRANT ALL PRIVILEGES ON lumen_shop.* TO %s@'localhost'",(user,))
                cur.close();connection.commit()
            finally:connection.close()
            del root_password
        else:
            db=ask("数据库名称","lumen_shop")
            user=ask("数据库专用账户","lumen_app")
            password=getpass("该数据库用户的密码：")
        connection=MySQLdb.connect(host=host,port=port,user=user,passwd=password,db=db,charset="utf8mb4")
        connection.close()
        data.update(DB_NAME=db,DB_USER=user,DB_PASSWORD=password,DB_HOST=host,DB_PORT=str(port))
    except Exception as e:
        print("MySQL 配置失败：",type(e).__name__,str(e))
        print("检查 MySQL 服务是否已启动、密码和端口是否正确。修正后重新运行 setup-windows.bat 或选择手动模式。")
        sys.exit(1)
file.touch(mode=0o600)
for k,v in data.items():set_key(str(file),k,v)
print("配置完成：.env 已创建。请勿公开此文件。")
