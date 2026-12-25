# 阿里云正式部署教程（Ubuntu 24.04 + Python 3.12 + Django + MySQL + Gunicorn + Nginx）
> 本文是独立云端部署流程。当前没有为你购买或登录付费云服务器，因此没有本 Django 项目的已部署公网 IP。完成以下操作后才能得到真实地址。之前 Node.js 线上商城不是本项目。

## 1. 购买并配置云服务器
- 打开 https://www.aliyun.com/，选择轻量应用服务器或 ECS。2 核 / 2–4 GB / 40 GB 磁盘的 Ubuntu 24.04 LTS 实例适合课程演示，要求有公网 IPv4。
- 购买有效期覆盖报告提交日起至少 3 个月（建议预留 1 个月）。费用和地域看购买页面，不假设优惠。
- 如果使用中国香港节点，一般不需要中国内地 ICP 备案；中国内地节点按要求办理备案。无论地域都必须在实际校园网验证连接，跨境线路不保证可达。官方说明：https://help.aliyun.com/zh/icp-filing/basic-icp-service/user-guide/icp-filing-application-overview
- 控制台防火墙/安全组：开放 TCP 80、443；22 仅授权你的管理 IP 或控制台远程连接。3306（MySQL）、8000（Gunicorn）不对外开放。
- 准备一个自己的域名（正式账号登录需要 HTTPS）。在 DNS 管理配置 A 记录，指向公网 IPv4；域名需符合所选地域备案要求。

## 2. 连接服务器，安装环境
阿里云控制台 → 服务器 → 远程连接。下面是在 Ubuntu 终端输入，不是本地 PowerShell。
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-dev build-essential pkg-config default-libmysqlclient-dev mysql-server nginx unzip
python3 --version
sudo systemctl enable --now mysql nginx
sudo adduser --system --group --home /opt/lumen lumen
```
Ubuntu 24.04 的 Python 3.12 与 MySQL 8.0 可以运行此项目；如必须使用 MySQL 8.4，可遵循 MySQL 官方 APT 源安装。不要同时在同一个端口启动多种 MySQL 服务。

## 3. 上传源码
将下载的 ZIP 保存在 Windows 的某个目录。在该目录打开 PowerShell（将文件名、登录用户、公网 IP 按实际替换）：
```powershell
scp "LUMEN-Django-MySQL-完整源码.zip" ubuntu@你的服务器公网IP:/tmp/lumen.zip
```
登录用户可能是 ubuntu、root 或实际配置的用户；以云服务器为准。也可用云控制台文件上传功能，不需要 VS Code。
服务器终端：
```bash
sudo mkdir -p /opt/lumen
sudo unzip -o /tmp/lumen.zip -d /opt/lumen
sudo chown -R lumen:lumen /opt/lumen
sudo chmod 755 /opt/lumen
cd /opt/lumen
ls
```
ZIP 是扁平项目结构，应能直接看到 manage.py、requirements.txt、deploy/。若没有，请进入实际包含 manage.py 的目录并调整路径，而不是复制本地 .venv。

## 4. 配置 MySQL
```bash
sudo mysql
```
在 MySQL 命令行输入 SQL（把提示替换成你自行生成的随机数据库密码）：
```sql
CREATE DATABASE lumen_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'lumen_app'@'localhost' IDENTIFIED BY '替换为随机强密码';
GRANT ALL PRIVILEGES ON lumen_shop.* TO 'lumen_app'@'localhost';
EXIT;
```
如果之前已建库，不要重复创建或删除现有数据。已有正确数据库和账户可直接使用，或创建新的库与专用账号。数据库用户不用于网站登录。

## 5. 配置 Django 和迁移数据库
```bash
cd /opt/lumen
sudo -u lumen python3 -m venv .venv
sudo -u lumen .venv/bin/python -m pip install --upgrade pip
sudo -u lumen .venv/bin/python -m pip install -r requirements.txt
sudo -u lumen .venv/bin/python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
sudo -u lumen cp .env.example .env
sudo chmod 600 .env
sudo nano .env
```
将刚生成的随机密钥复制到 DJANGO_SECRET_KEY。示例（将所有占位值换成自己的）：
```ini
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,你的公网IP,你自己的域名
DJANGO_CSRF_TRUSTED_ORIGINS=https://你自己的域名
DJANGO_HTTPS=0
DB_ENGINE=mysql
DB_NAME=lumen_shop
DB_USER=lumen_app
DB_PASSWORD=刚才创建的数据库随机密码
DB_HOST=127.0.0.1
DB_PORT=3306
MAIL_MODE=console
```
上面 DJANGO_CSRF_TRUSTED_ORIGINS 如暂未购买域名，可先留空。仅在 HTTPS 配置成功后把 DJANGO_HTTPS 改为 1，否则会在未配置证书时跳转失败。保存 Ctrl+O、回车，退出 Ctrl+X。

```bash
cd /opt/lumen
sudo -u lumen .venv/bin/python manage.py migrate
sudo -u lumen .venv/bin/python manage.py seed_demo
sudo -u lumen .venv/bin/python manage.py createsuperuser
sudo -u lumen .venv/bin/python manage.py collectstatic --noinput
sudo -u lumen .venv/bin/python manage.py check
```
管理员用户名与密码由你自己设置。初次种子数据为 6 件样品商品和原创示意图，不会覆盖已有 SKU。数据库采用 Django 官方 MySQL backend，表由 migrations 生成。
若你希望在 MySQL 上执行自动化测试，需要另一个临时测试数据库和相应权限；不要在生产库上临时授予 root 权限。可由管理员预建 test_lumen_shop 并仅授权该测试库，执行 manage.py test --keepdb。SQLite 测试方法在 README.md。

## 6. 让网站在后台持续运行
```bash
sudo cp /opt/lumen/deploy/lumen.service /etc/systemd/system/lumen.service
sudo systemctl daemon-reload
sudo systemctl enable --now lumen
sudo systemctl status lumen --no-pager
curl -I http://127.0.0.1:8000/
```
这是 Gunicorn，不是 Django 开发服务器。systemd 开机自动启动；Windows 可以关机。若失败：
`sudo journalctl -u lumen -n 80 --no-pager`
查看错误，但不要把含真实密码或个人信息的日志公开。

## 7. Nginx 公网入口
```bash
sudo cp /opt/lumen/deploy/nginx.conf /etc/nginx/sites-available/lumen
sudo nano /etc/nginx/sites-available/lumen
```
把 YOUR_DOMAIN_OR_IP 替换为真实公网 IP（若有域名，可以写成空格分隔的两个值，例如你的域名和你的公网 IP）。保存后：
```bash
sudo ln -sf /etc/nginx/sites-available/lumen /etc/nginx/sites-enabled/lumen
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```
浏览器输入 http://你的服务器公网IP/ 验证首页。此阶段只查看页面，不在公网明文 HTTP 上输入真实密码、收货信息或个人资料。

## 8. HTTPS（推荐正式提交前必做）
域名 DNS 指向公网 IP 且能从互联网访问后：
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d 你的实际域名
sudo certbot renew --dry-run
```
证书正常后，修改 /opt/lumen/.env：
```ini
DJANGO_HTTPS=1
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,你的实际域名
DJANGO_CSRF_TRUSTED_ORIGINS=https://你的实际域名
```
```bash
sudo systemctl restart lumen
sudo -u lumen /opt/lumen/.venv/bin/python /opt/lumen/manage.py check --deploy
```
Django secure settings 与反代协议匹配后再开放注册登录。检查部署警告、证书和访问地址；不要关闭 CSRF 或关闭安全检查来修复配置错误。Nginx 模板对登录及注册设置了基础限流，正式商业运营仍需要更全面的安全检测、监控、风控与隐私措施。
最终商城地址：https://你的实际域名/ ，后台：https://你的实际域名/admin/。

## 9. 真实邮件（按你的邮箱服务）
先在邮箱服务商开启 SMTP 并取得授权码，确认服务器可以连接该 SMTP 服务（一般使用 465 或 587）。编辑 .env：
```ini
MAIL_MODE=smtp
EMAIL_HOST=你的SMTP服务器
EMAIL_PORT=465
EMAIL_HOST_USER=实际发件邮箱
EMAIL_HOST_PASSWORD=邮箱授权码
EMAIL_USE_SSL=1
EMAIL_USE_TLS=0
DEFAULT_FROM_EMAIL=实际发件邮箱
```
所有值按服务商要求设置；587 一般是 EMAIL_USE_SSL=0、EMAIL_USE_TLS=1。阿里云如限制所选端口，需使用获准的加密邮件通道或邮件服务商，不建议尝试绕过限制。
sudo systemctl restart lumen 后用自己的测试邮箱注册、模拟下单，后台填写测试物流单号并确认发货；查看邮箱实际送达及后台邮件日志。程序默认不真实寄件，只有 SMTP 后端成功返回才记“已发送”，仍需真实收件箱验证。失败时检查授权码、域名、端口、垃圾邮件与服务端限制，修复后重发。

## 10. 上传 GitHub 或 Gitee
创建公开仓库，上传源码。README 中填姓名学号、真实域名和仓库网址。不上传 .env、.venv、db.sqlite3、media/、staticfiles/、真实订单及客户数据。上传前检查文件。课程实验报告中给出教师测试顾客账号（由你注册）和老师需要的受控后台测试账号，勿把主管理员密码放到公开仓库。
如果教师需要后台 CRUD 权限，可在 /admin/auth/user/ 创建独立用户，设置 Staff status，仅分配必要的商品、分类、订单等权限，不勾选 Superuser status，不授予用户管理和无关权限。

## 11. 校园网至少三个月
- 连接实际校园 Wi-Fi，从教师使用环境访问商城 HTTPS 页面、顾客账号、后台、源码仓库，并实测商品增删改、图片、订单、报告与邮件。
- 确保服务器、域名续费覆盖提交日后的 3 个月；设置自己的续费提醒，不依赖短期临时隧道。
- 每周检查 gunicorn、Nginx、MySQL 服务，测试外网连接与证书，关注云服务剩余期限。保留数据库和媒体目录备份。
- 示例备份（在服务器终端，实用时将文件放到有权限的私有目录）：
```bash
sudo mysqldump --single-transaction lumen_shop | gzip > "$HOME/lumen-db-$(date +%F).sql.gz"
sudo tar -czf "$HOME/lumen-media-$(date +%F).tar.gz" -C /opt/lumen media
chmod 600 "$HOME"/lumen-db-*.sql.gz "$HOME"/lumen-media-*.tar.gz
```
备份复制至安全私有存储，定期试恢复至测试库；不进公开 Git 仓库。校园网络可达性、域名、服务器账号和续费由实际使用方负责，不能仅凭代码承诺一定可访问三个月。
