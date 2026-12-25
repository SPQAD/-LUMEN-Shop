# Windows 10/11 安装与本地操作（无需 VS Code）

## A. 安装 Python
打开 https://www.python.org/downloads/windows/ ，选择 Python 3.12 系列 64 位版本。若已有 3.12，不必重复安装。安装 Python launcher，勾选 Add Python to PATH（若安装器显示）。
打开 PowerShell 验证：`py -3.12 --version`。出现 Python 3.12.x 即成功。

## B. 安装 MySQL
官网 https://dev.mysql.com/downloads/mysql/ ，选择 MySQL Community Server 8.4 LTS、Windows x86 64-bit、MSI Installer。按 MySQL Configurator 配置本地实例，保留 3306 端口，设置 root 强密码，设置 Windows 服务自动启动。默认只需本机使用，不必向外网开放 3306。
如果官方安装器提示需要 Visual C++ 运行库，按官方提示安装 Microsoft Visual C++ Redistributable。
可选 MySQL Workbench（https://dev.mysql.com/downloads/workbench/）用于数据库可视化，不是网站运行所必需。

## C. 解压与运行
1. ZIP 右键“全部解压缩”。建议解压到 C:\\projects\\lumen-django（可选择其他目录）。
2. 进入真的包含 manage.py 的文件夹，不要在外层目录执行命令（避免之前相对路径错误）。
3. 双击 setup-windows.bat。它新建本机 .venv、安装 requirements.txt、运行 configure.py。
4. 配置方式选 1：主机回车、端口回车、MySQL 管理账号 root 回车、输入安装时 root 密码。输入密码时不显示字符是正常的。自动建库成功后会写 .env。只记住管理员密码，不要公开 .env。
5. 脚本自动执行 migrate 和 seed_demo，之后创建网站管理员：用户名例如 shopadmin、邮箱填自己的测试邮箱、密码设置随机强密码并重复输入。这个账号不是 MySQL root 账号。Django 密码太简单会拒绝，请设置强密码。
6. 双击 start-windows.bat。网站 http://127.0.0.1:8000/；后台 http://127.0.0.1:8000/admin/。请不要关闭黑色窗口；本机服务停止时 URL 无法访问。
7. 需要关机后仍能让学校访问，部署到云服务器，见 DEPLOY.md。127.0.0.1 不是公网地址。

## D. 用 PowerShell 手动操作（当批处理失败时）
在文件资源管理器中打开项目目录，在地址栏输入 powershell 后回车：
```powershell
dir
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements.txt
.\.venv\Scripts\python.exe configure.py
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```
这里使用当前目录的 .venv（单个 .），而不是 ..\.venv。无需 PowerShell Activate.ps1，也无需修改执行策略。已存在有效 .env 时 configure.py 会保留；已创建管理员时跳过 createsuperuser。

## E. 后台上架自己的商品
1. 打开 /admin/，输入网站管理员账户。
2. 商品分类 → 添加，创建如服饰、数码、生活。
3. 商品管理 → 添加商品，填写名称、独立 SKU（例如 ITEM-001）、分类、介绍、售价（元）、库存。
4. 商品图片 → 选择文件（JPG、PNG、WebP，最多 5 MB），勾选上架销售，点击保存。
5. 访问首页查看。也可在商品管理中直接修改库存、价格、上下架。删除会保留之前订单中的商品快照；正式运营建议下架而非硬删除。
6. 顾客端注册独立测试账号，加入购物袋、填写虚拟地址和邮箱、确认模拟付款，查看订单。
7. 回到后台订单管理，点订单编号 → 确认发货并发送邮件，输入运单号。使用默认邮件模式时只生成演示邮件记录。
8. 后台首页“销售统计报表”查看销售趋势，也可导出 CSV。
9. 客户管理在 Django 后台“用户”中，管理员可以启用/停用测试客户。

## F. 常见错误
- 提示 No Python at ...：旧虚拟环境从别处复制了，不可移植。在确认它确实是旧环境后，移动该 .venv 到备份目录，再创建新的 .venv。
- 目录找不到 manage.py：先 dir，进入包含 manage.py 的一层。
- MySQL Access denied / Can't connect：检查 Windows 服务（Win+R 输入 services.msc）、3306、root 密码。根密码非网站管理员密码。
- 表不存在：执行 manage.py migrate。
- 提示 8000 端口被占用：关闭之前运行窗口，或使用 manage.py runserver 127.0.0.1:8001，浏览器对应访问 8001。
- 图片不显示：检查商品是否有上传文件，开发模式 DEBUG=1 访问 /media/；线上则让 Nginx 服务 media/。
- 想离线试用但没安装 MySQL：在新解压的项目中安装 requirements-preview.txt，执行 configure.py 选 3，再迁移、导入、创建管理员、启动（与正式 MySQL 数据不共享）。
