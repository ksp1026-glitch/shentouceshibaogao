#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shiro 指纹识别脚本（配套 web/shiro-550.md / web/shiro-721.md）

原理：Shiro 的 rememberMe Cookie 有个特征行为——
  1. 响应头出现 rememberMe=deleteMe 是经典指纹；
  2. 发一个格式错误的 rememberMe 值，Shiro 解密失败会回 deleteMe，别的框架不会。

用法：
  python shiro_detect.py -u https://target/login
  python shiro_detect.py -u https://target/ --path /admin

仅用于授权测试。纯标准库，无需安装依赖。
"""
import argparse
import urllib.request
import urllib.error
import http.cookiejar


def fetch(url: str, cookie: str = None, timeout: int = 8):
    """GET 一个 URL，可带自定义 Cookie，返回 (状态码, 响应头列表, 响应体)。"""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Shiro-Detector",
        "Cookie": cookie or "",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get_all("Set-Cookie") or [], r.read(500).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get_all("Set-Cookie") or [], ""
    except Exception as e:
        return 0, [], str(e)


def main():
    ap = argparse.ArgumentParser(description="Shiro 指纹识别（仅授权测试）")
    ap.add_argument("-u", "--url", required=True, help="目标站点，如 https://target/")
    ap.add_argument("--path", default="", help="附加路径，默认用 -u 原样")
    args = ap.parse_args()

    url = args.url.rstrip("/") + "/" + args.path.lstrip("/")
    print(f"[*] 目标: {url}\n")

    # 探测 1：裸访问，看有没有自带 rememberMe=deleteMe
    status, cookies, _ = fetch(url)
    print(f"[*] 裸访问            -> HTTP {status}")
    for c in cookies:
        print(f"    Set-Cookie: {c}")

    passive = any("rememberMe=deleteMe" in c for c in cookies)

    # 探测 2：故意发一个非法 rememberMe，触发解密失败 -> deleteMe
    status2, cookies2, _ = fetch(url, cookie="rememberMe=invalid_value_for_probe")
    print(f"\n[*] 发非法 rememberMe -> HTTP {status2}")
    for c in cookies2:
        print(f"    Set-Cookie: {c}")

    active = any("rememberMe=deleteMe" in c for c in cookies2)

    print()
    if active or passive:
        print("[+] 判定：目标大概率使用 Apache Shiro")
        if active and not passive:
            print("    （主动探测触发 deleteMe，被动响应没有——典型 Shiro 行为）")
        print("""
[!] 下一步（按优先级）：
    1. Shiro-550：爆破默认密钥 -> ysoserial 生成 rememberMe -> RCE
       （详见 web/shiro-550.md，密钥常见于 KeySet 词表）
    2. Shiro-550 密钥爆不出 -> 试 Shiro-721 Padding Oracle（需一个有效 rememberMe）
    3. 鉴权绕过：常见路径 /;/xxx、/xxx/..;/admin（见文章鉴权绕过一节）
""")
    else:
        print("[-] 未观察到 rememberMe=deleteMe 特征。")
        print("    可能：不是 Shiro / rememberMe 功能被禁用 / 关键路径不在探测 URL 上。")
        print("    可换登录后的页面再试，或在登录框勾选'记住我'后观察 Set-Cookie。")


if __name__ == "__main__":
    main()
