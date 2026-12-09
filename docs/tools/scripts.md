# 配套脚本库

每个 Web 安全栏目都配了一个**纯 Python 标准库**的教学脚本——帮助理解原理、复现利用链路。无需 `pip install`，`python xxx.py -h` 即可看用法。

!!! warning "免责声明"
    仅用于授权测试与本地靶场学习，未经授权对真实系统使用属于违法。

---

## 脚本一览

| 脚本 | 配套 writeup | 一句话说明 |
|---|---|---|
| `scripts/sql_injection_kit.py` | [SQL 注入入门](../web/sql-injection-dvwa.md) · [原理深挖](../web/sql-injection-internals.md) | payload 生成、基础注入检测、UNION 列数探测 |
| `scripts/xss_payload_kit.py` | [XSS 系列](../web/xss-stored-dvwa.md) | 按上下文生成 payload、过滤绕过变形 |
| `scripts/csrf_poc_generator.py` | [CSRF](../web/csrf-dvwa.md) | 一键生成自动提交的 CSRF PoC 页面 |
| `scripts/upload_bypass_kit.py` | [文件上传](../web/upload-dvwa.md) | 文件名 / Content-Type / .htaccess 绕过变体 |
| `scripts/shiro_detect.py` | [Shiro-550](../web/shiro-550.md) · [Shiro-721](../web/shiro-721.md) | rememberMe=deleteMe 指纹识别 + 下一步指引 |
| `scripts/ysoserial_cmd.py` | [Gadget 入门](../web/java-gadget.md) | 选链口诀 + ysoserial 命令管道生成 |
| `scripts/redis_unauth_check.py` | [Redis 未授权](../web/redis-unauthorized.md) | PING/INFO/CONFIG 三连检测 |
| `scripts/jwt_toolkit.py` | [JWT 攻防](../web/jwt-security.md) | 解码 / 验签 / 伪造 / alg:none / 弱密钥爆破 |
| `scripts/login_bypass_kit.py` | [登录框测试](../web/login-testing-scenario.md) | 认证绕过 payload、用户枚举、防锁定喷洒 |

---

## 上手示例

### JWT：解码 → 爆破 → 伪造管理员

```powershell
python scripts/jwt_toolkit.py decode <token>
python scripts/jwt_toolkit.py crack <token>
python scripts/jwt_toolkit.py forge -k secret -P role=admin
```

正好复现 [JWT 攻防全解](../web/jwt-security.md)里"解、改、空、爆、混"的完整链路——`tamper` 是"改"、`none` 是"空"、`crack` 是"爆"。

### Redis：一条命令看未授权

```powershell
python scripts/redis_unauth_check.py -H 127.0.0.1 -p 6379
```

配合 [Redis 靶场](../web/redis-unauthorized.md)：起一个本地 Redis，不设密码跑一遍，看到 `PING -> PONG + CONFIG 可读` 就是完整复现。

### Shiro：先指纹再打

```powershell
python scripts/shiro_detect.py -u http://127.0.0.1:8080/
```

主动发一个非法 `rememberMe` 触发 `deleteMe` 回显，比裸访问更准。确认是 Shiro 后走 [Shiro-550](../web/shiro-550.md) 的密钥爆破 → ysoserial 打包链路（打包命令用 `ysoserial_cmd.py --shiro-key <key>` 生成）。

### 登录框：枚举 → 喷洒

```powershell
python scripts/login_bypass_kit.py payloads
python scripts/login_bypass_kit.py enum -u http://target/login --exist admin --ghost asdfasdf
python scripts/login_bypass_kit.py spray -u http://target/login -U admin,test -P 123456,admin --per-user 3
```

`--per-user 3` 就是[场景题](../web/login-testing-scenario.md)里说的"防锁定策略"——每个账号最多试 3 个密码。

---

## 设计约定

- **零依赖**：只用 `argparse / urllib / socket / hmac / json` 等标准库，任何机器 `python` 直接跑
- **脚本即教程**：每个脚本输出里都带"下一步怎么走"的提示，把 writeup 里的思路串成可执行动作
- **只读不写**：检测类脚本（redis / shiro / login）只发探测请求；利用类只生成命令和 payload，不落地破坏
