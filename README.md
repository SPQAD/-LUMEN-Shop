# LUMEN 光野商店：Python + Django + MySQL 在线购物系统

- 姓名：________（请填写本人姓名）
- 学号：________（请填写本人学号）
- 公开源码仓库：待上传 GitHub / Gitee 后填写
- 线上网站地址：待部署后填写
- 测试账户：请在实验报告中单独提供，不要公开管理员密码。

## 项目简介
一个面向城市户外生活方式品牌的电商教学项目。前台为原创响应式商城，后台基于 Django Admin，新增专门的销售报表。Python 3.12、Django 5.2 LTS、MySQL 8.4（也支持 MySQL 8.0），HTML/CSS、原生 Django Templates。6 张原创生成的样品图仅供演示，可用自己的真实商品图替换。

## 功能
- 顾客注册、登录、退出（注销会话）、修改密码、登录用户独立订单历史
- 商品分类、名称/货号/描述查询、价格排序、商品详情、分页
- 购物袋添加、更新、删除、结算、库存校验、原子扣减，记录成交单价
- 模拟付款（无真实扣款、无需银行卡）；订单待发货、已发货、已完成
- Django 后台商品增删改、分类、SKU、商品图片上传（JPG/PNG/WebP、最多 5 MB）、售价、库存、上下架、首页精选
- 编辑/禁用顾客账户、订单发货/物流单号/邮件重发、邮件状态和浏览、购买日志
- 订单销量统计、每日模拟销售额、畅销商品、CSV 导出
- Django 密码哈希、CSRF、防 XSS 模板转义、后台权限、SQL ORM、订单归属验证、服务端库存检查

## Windows 最简单的使用方式
1. 安装 Python 3.12（64 位），推荐已有 3.12 可直接使用。安装时包括 Python launcher。
2. 安装 MySQL Community Server 8.4 LTS，配置本机服务（默认 3306 端口），记住 root 密码。
3. 完整解压源码，进入包含 manage.py、setup-windows.bat 的那一层。不复制旧虚拟环境。
4. 双击 setup-windows.bat，选择 1（自动建库），输入安装 MySQL 时的 root 密码。程序创建独立数据库用户、随机密钥、迁移数据库、生成演示商品，最后提示创建网站管理员（username、email、password）。MySQL root 密码不会写入配置文件。
5. 双击 start-windows.bat，浏览器自动打开 http://127.0.0.1:8000/。后台 http://127.0.0.1:8000/admin/。使用第 4 步创建的管理员账号。
6. 不需要 VS Code；保持本地黑色启动窗口运行。下次只需双击 start-windows.bat。关闭后本机网站停止。
7. 若仅离线演示，配置向导可以选 3（SQLite），正式交作业应使用 MySQL 重新配置一个独立项目目录或备份后切换 .env；两种数据库数据不会自动迁移。

详见 WINDOWS-GUIDE.md。阿里云 Linux 云服务器完整命令见 DEPLOY.md。

## 文件结构
| 文件 | 作用 |
|---|---|
| manage.py | Django 命令行入口 |
| config/settings.py | MySQL、静态文件、上传、邮件、安全配置 |
| config/urls.py | 路由 |
| shop/models.py | 商品、订单、分类、邮件、日志数据库模型 |
| shop/migrations/ | Django 版本化数据库迁移 |
| shop/forms.py | 注册、商品图片、结算和发货表单校验 |
| shop/services.py | 订单事务、扣减库存、发货和邮件逻辑 |
| shop/views.py | 顾客界面、搜索、购物车、统计 |
| shop/admin.py | Django 后台增删改、订单发货、权限 |
| shop/tests.py | 6 组自动化业务测试 |
| shop/management/commands/seed_demo.py | 可重复执行的示例商品导入 |
| templates/ | 前台、后台和登录模板 |
| static/shop/ | 原创界面 CSS、示例商品图片 |
| configure.py | 本机 MySQL 首次配置向导 |
| setup-windows.bat / start-windows.bat | Windows 一键配置和启动 |
| .env.example | 环境变量示例，不含真实密码 |
| deploy/ | MySQL 示例 SQL、systemd、Nginx 配置 |
| DEPLOY.md | 云端部署和三个月验收步骤 |

## 邮件
默认 MAIL_MODE=console：生成邮件内容、记录状态“演示邮件（未实际发送）”，不会伪称真实寄出。
真正发送需在 .env 设置 MAIL_MODE=smtp、EMAIL_HOST、EMAIL_PORT、EMAIL_HOST_USER、EMAIL_HOST_PASSWORD（邮件授权码）、DEFAULT_FROM_EMAIL。465 通常设 EMAIL_USE_SSL=1、EMAIL_USE_TLS=0；587 通常设 0、1，具体依据服务商。
管理员打开后台订单，点击“确认发货并发送邮件”，填物流单号。后台邮件记录查看结果，失败可重发。
不要在公开仓库或报告截图里泄露真实邮箱授权码、数据库密码或 SECRET_KEY。

## 自动化测试
```powershell
$env:DB_ENGINE="sqlite"
.\.venv\Scripts\python.exe manage.py test
Remove-Item Env:DB_ENGINE
```
测试使用临时数据库和测试邮件后端，不会修改正式数据库。交付前在 Linux 环境以 Django 5.2 和 SQLite 执行 6 组测试，均通过；MySQL 适配采用 Django 官方 MySQL backend，实际 MySQL 服务尚需部署后验证。

## 正式商用和提交限制
本系统是可运行的教学版商城与商业开发基础，不是已接入真实支付、退款、发票、承运商或合规运营流程的电商服务。正式收款需商户资质及支付平台接口、签名回调/对账、安全评估、隐私和退换货流程；上线应配置 HTTPS、备份、监控、反滥用。真实收货信息不要用于演示。
前一版在线 Node.js 商城不是本 Django 项目。本项目需要支持 Python 和 MySQL 的主机，不能把之前的公开地址当成这版网站。上线/三个月校园网访问依赖购买并续费服务器、域名、校园网络实测。
