# JWT 攻防全解

> JSON Web Token（JWT）是无状态认证的工业标准，也是面试高频考点。
> 核心认知一句话：**JWT 是「编码 + 签名」，不是「加密」——防篡改，不防偷看。**

---

## 一、JWT 解决什么问题

**Session 的世界**：登录后服务器记一张表 `session_id=abc123 → admin`，每次请求查表。用户多则表大，集群还要共享。

**JWT 的思路**：不查表。服务器签发一张**自带身份信息 + 防伪签名**的凭证，每次带上它，服务器只验签即可——**无状态**。

!!! quote "类比"
    - Session = 游乐园手环：每台设备联网查「手环有效吗」
    - JWT = 护照：信息印在上面 + 钉钢印防伪，海关验钢印就行，不用联网查

## 二、三段结构

用 `.` 分成三段：

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9  .  eyJ1c2VybmFtZSI6ImFkbWluIiwicm9sZSI6InVzZXIifQ  .  SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
└──────────── Header ────────────┘     └───────────────── Payload ──────────────────┘     └──────────── Signature ────────────┘
```

| 段 | 内容 | 性质 |
|---|---|---|
| Header | `{"alg":"HS256","typ":"JWT"}` 声明签名算法 | Base64URL 编码，明文可读 |
| Payload | `{"username":"admin","role":"user","exp":...}` 身份声明 | Base64URL 编码，明文可读 |
| Signature | 对前两段的「钢印」 | **只有持密钥者能造** |

**前两段只是 Base64URL 编码，不是加密**，人人可解：

```powershell
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("eyJ1c2VybmFtZSI6ImFkbWluIiwicm9sZSI6InVzZXIifQ"))
# → {"username":"admin","role":"user"}
```

所以 Payload 里**别放密码、身份证号**等敏感信息。

## 三、签名原理与验证流程

HS256 = HMAC-SHA256，本质是「带密钥的哈希」：

```
签名 = HMAC-SHA256( "header.payload",  "服务器密钥" )
```

类比：前两段是介绍信正文，签名是用**只有你我有的印章**盖的骑缝章。改正文一个字 → 骑缝对不上 → 作废；没有印章 → 盖不出来。**但印章丢了（密钥泄露），谁都能伪造任何介绍信。**

**服务器验证步骤**：

1. 按 `.` 拆成三段
2. 用**自己保存的密钥**对前两段**重算**一遍签名
3. 与第三段**逐字节对比**：相等才信，不等拒绝
4. 检查 Payload 的 `exp`：签名对了但过期，照样拒绝

!!! question "面试追问：为什么是「重算对比」而不是「解出第三段对比」？"
    签名是单向哈希，**没法从第三段反推**它是否「对应」前两段，唯一办法是按同样规则自己算一遍再比对。

## 四、攻击面（解、改、空、爆、混）

### ① 解码看 Payload

`jwt_tool <token>` 或 jwt.io 解码——找敏感信息、`role`/`uid` 等可提权字段。

### ② 改 Payload 不重签

把 `role:user` 改成 `role:admin`，第三段原样不动直接发——**测服务器是否根本没验签**（真有这种系统）。

### ③ alg:none

Header 改成 `{"alg":"none"}`，签名段删掉或置空——测服务器是否见 none 就跳过验签：

```powershell
# Header {"alg":"none"} 的 base64url
# eyJhbGciOiJub25lIn0.payload.
```

### ④ 弱密钥爆破

HMAC 密钥是人设的，常是 `123456` / `secret`：

```bash
# 爆破密钥
python jwt_tool.py <token> -C -d rockyou.txt

# 爆出密钥后伪造管理员
python jwt_tool.py <token> -S hs256 -p "secret" -I -pc role -pv admin
```

**数字例子**：爆破出密钥 `secret` → 把 Payload 里 `role:user` 改 `role:admin`，用 `secret` 重签第三段 → 服务器重算对比通过 → 直接拿管理员。

### ⑤ RS256→HS256 算法混淆

**原理**：服务器如果**根据 token 里的 `alg` 字段**选验证函数，攻击者改成 HS256，然后**拿 RSA 公钥当 HMAC 密钥**签名：

```
伪签名 = HMAC-SHA256(header.payload,  公钥那串PEM文本)
```

服务器说「alg 是 HS256，那我用手里的密钥材料做 HMAC 验证」——它手里的密钥材料恰恰是那串公钥，两边一致，验证通过。

类比：门卫手册写「看钢印验私信，看水印验公函」，攻击者把抬头改成「私信」，门卫按私信流程验，而验私信的防伪纸（公钥）满大街都是。

**公钥从哪来**（公钥本来就是公开的，这是非对称设计前提）：

1. **网站主动暴露**：`/.well-known/jwks.json`、`/.well-known/openid-configuration`、`/api/public-key`；前端 SPA 的 JS 里常直接嵌 `BEGIN PUBLIC KEY`
2. **Token Header 自报**：`jku`（JWK Set URL）/ `x5u` 字段直接指向公钥地址；若服务器不校验 jku 白名单，还能**换成自己服务器的密钥**（升级成密钥注入）
3. **TLS/SSL 证书**（顺手试，通常不是同一个密钥对）
4. **泄露源**：GitHub 搜 `BEGIN PUBLIC KEY` + 域名、备份文件、源码泄露

```bash
python jwt_tool.py <token> -S hs256 -pk public.pem -I -pc role -pv admin
```

### ⑥ 其他

- **Token 泄露**：存 localStorage 被 XSS 偷走；日志/浏览器历史带 token
- **无法注销**：无状态是双刃剑，签出去收不回，`exp` 太长等于长期有效凭证

## 五、防御

核心三条：

1. **算法白名单写死在服务端**，永远不从 token 的 `alg` 决定验签方式
2. **密钥类型与算法绑定**：RSA 密钥只配非对称算法，HMAC 密钥只配对称算法，不混用
3. **强制 `exp`**，短有效期 + Refresh Token 换发

```python
# PyJWT 安全写法：algorithms 就是白名单
payload = jwt.decode(
    token,
    SECRET_KEY,
    algorithms=["HS256"],           # token 写别的算法一律拒绝
    options={"require": ["exp"]},   # 强制必须带过期时间
)
```

```javascript
// jsonwebtoken：显式指定允许的算法
jwt.verify(token, publicKey, { algorithms: ['RS256'] }, (err, payload) => {
    if (err) return reject();   // alg 不在列表里 → 失败
});
```

```java
// Java jjwt：解析时校验 alg 与密钥类型匹配
Jwts.parserBuilder().setSigningKey(publicKey).build().parseClaimsJws(token);
```

漏洞写法对照（让 token 决定算法）：

```java
String alg = token.getHeader().getAlg();   // 攻击者可控！
if (alg.equals("RS256")) rsaVerify(...);
else if (alg.equals("HS256")) hmacVerify(...);   // ← 混淆攻击入口
```

其余加固：密钥 ≥256 位随机；大系统用 RS256/ES256；token 放 `HttpOnly + Secure + SameSite` Cookie；黑名单（Redis）做吊销。

---

## 六、面试追问点

- 「JWT 怎么测？」→ 记忆钩子**「解、改、空、爆、混」**五连
- 「为什么不直接对比签名要重算？」→ 单向哈希不可反推
- 「公钥哪来的？」→ jwks.json / 前端 JS / jku 字段 / 泄露源
- 「JWT 和 Session 的区别？」→ 无状态 vs 有状态；JWT 防篡改不防偷看；JWT 难注销
