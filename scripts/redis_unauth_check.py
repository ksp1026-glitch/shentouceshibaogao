#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Redis 未授权访问检测脚本（配套 web/redis-unauthorized.md）

原理：Redis 默认无密码，任何人能连 6379 就能执行命令。
本脚本只做「无密码能读到多少东西」的检测，演示攻击面；不做写 webshell。

用法：
  python redis_unauth_check.py -H 127.0.0.1 -p 6379
  python redis_unauth_check.py -H 127.0.0.1 -p 6379 --cmd "INFO server"

仅用于授权测试。纯标准库，无需安装依赖。
"""
import argparse
import socket
import sys


def redis_cmd(host: str, port: int, cmd: str, timeout: float = 5.0) -> str:
    """发送一条 Redis 命令，返回原始响应文本。

    Redis 协议（RESP）很简单：*参数个数\\r\\n，然后每个参数 $长度\\r\\n内容\\r\\n。
    """
    parts = cmd.split()
    payload = f"*{len(parts)}\r\n"
    for p in parts:
        payload += f"${len(p.encode())}\r\n{p}\r\n"
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.sendall(payload.encode())
        data = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
            if len(chunk) < 65536:
                break
    return data.decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser(description="Redis 未授权访问检测（仅授权测试）")
    ap.add_argument("-H", "--host", required=True)
    ap.add_argument("-p", "--port", type=int, default=6379)
    ap.add_argument("--cmd", help="执行单条自定义命令（谨慎）")
    args = ap.parse_args()

    print(f"[*] 目标 {args.host}:{args.port}\n")

    try:
        pong = redis_cmd(args.host, args.port, "PING")
    except Exception as e:
        sys.exit(f"[-] 连接失败: {e}")

    if "+PONG" in pong:
        print("[+] PING -> PONG  未授权访问成立！无需任何密码。\n")
    elif "NOAUTH" in pong or "Authentication required" in pong:
        sys.exit("[-] 有密码保护（NOAUTH），未授权不成立。")
    else:
        print(f"[?] 响应异常: {pong[:100]!r}\n")

    if args.cmd:
        print(f">>> {args.cmd}\n{redis_cmd(args.host, args.port, args.cmd)[:2000]}")
        return

    info = redis_cmd(args.host, args.port, "INFO server")
    for line in info.splitlines():
        if line.startswith(("redis_version:", "os:", "tcp_port:")):
            print(f"    {line}")
    print()

    checks = [
        ("CONFIG GET dir", "看能否读 web 目录配置（写 webshell 的前提）"),
        ("CONFIG GET dbfilename", "看持久化文件名（写公钥/写 webshell 的前提）"),
        ("DBSIZE", "看库里有多少 key（数据泄露面）"),
    ]
    for cmd, why in checks:
        try:
            resp = redis_cmd(args.host, args.port, cmd)
            print(f"[+] {cmd} 可执行（{why}）")
            print(f"    {resp[:200].replace(chr(13), '').replace(chr(10), ' | ')}\n")
        except Exception as e:
            print(f"[-] {cmd} 失败: {e}\n")

    print("[!] 结论：能 PING 通 + CONFIG 可读 = 高危未授权。")
    print("    利用方向（见配套文章）：写 SSH 公钥、写 webshell、主从复制 RCE。")
    print("    修复：requirepass / bind 127.0.0.1 / 防火墙不放通 6379。")


if __name__ == "__main__":
    main()
