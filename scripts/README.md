# 配套脚本库

每个 Web 安全栏目配一个可直接运行的教学脚本——帮助理解原理、复现利用。
**全部纯 Python 3 标准库，无需 pip install，双击不开就 `python xxx.py -h` 看用法。**

> ⚠️ 仅用于授权测试与本地靶场学习，未经授权对真实系统使用属于违法。

| 脚本 | 配套栏目 | 一句话说明 |
|---|---|---|
| [sql_injection_kit.py](sql_injection_kit.py) | [SQL 注入](../docs/web/sql-injection-dvwa.md) / [原理深挖](../docs/web/sql-injection-internals.md) | payload 生成、基础注入检测、UNION 列数探测 |
| [xss_payload_kit.py](xss_payload_kit.py) | [XSS 系列](../docs/web/xss-stored-dvwa.md) | 按上下文生成 payload、过滤绕过变形 |
| [csrf_poc_generator.py](csrf_poc_generator.py) | [CSRF](../docs/web/csrf-dvwa.md) | 一键生成自动提交的 CSRF PoC 页面 |
| [upload_bypass_kit.py](upload_bypass_kit.py) | [文件上传](../docs/web/upload-dvwa.md) | 文件名/Content-Type/.htaccess 绕过变体生成 |
| [shiro_detect.py](shiro_detect.py) | [Shiro-550](../docs/web/shiro-550.md) / [Shiro-721](../docs/web/shiro-721.md) | rememberMe=deleteMe 指纹识别 + 下一步指引 |
| [ysoserial_cmd.py](ysoserial_cmd.py) | [Gadget 入门](../docs/web/java-gadget.md) | 利用链选链口诀 + ysoserial 命令管道生成 |
| [redis_unauth_check.py](redis_unauth_check.py) | [Redis 未授权](../docs/web/redis-unauthorized.md) | PING/INFO/CONFIG 三连检测未授权访问 |
| [jwt_toolkit.py](jwt_toolkit.py) | [JWT 攻防](../docs/web/jwt-security.md) | 解码/验签/伪造/alg:none/弱密钥爆破 全套 |
| [login_bypass_kit.py](login_bypass_kit.py) | [登录框测试](../docs/web/login-testing-scenario.md) | 认证绕过 payload、用户枚举、防锁定喷洒 |

## 快速上手

```powershell
# JWT：解码 -> 爆破 -> 伪造管理员
python jwt_toolkit.py decode <token>
python jwt_toolkit.py crack <token>
python jwt_toolkit.py forge -k secret -P role=admin

# Redis：一条命令看有没有未授权
python redis_unauth_check.py -H 127.0.0.1 -p 6379

# Shiro：先指纹，再打 550
python shiro_detect.py -u http://target:8080/

# SQL 注入：先检测再探测列数
python sql_injection_kit.py check -u "http://target/page?id=1" -p id
python sql_injection_kit.py union-cols -u "http://target/page?id=1" -p id
```

## 设计约定

- 只用 `argparse / urllib / socket / hmac / json` 等标准库，任何机器 `python` 直接跑
- 每个脚本都带 `-h` 帮助和「下一步怎么走」提示，把文档里的思路串起来
- 检测类脚本（redis/shiro/login）只读不写；写操作类（ysoserial）只生成命令不落地
