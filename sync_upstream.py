#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上游 JSON 配置自动同步脚本

用途：
    你每次手动"拿工具获取别人接口的 JSON → 复制到自己 GitHub"这件事，
    交给本脚本自动做。upstreams.json 里填上游地址，脚本按顺序拉取，
    校验通过后写入 tvbox_Super.json（电视端实际读取的那个文件）。

特性：
    - 多个上游备胎：主的上游挂了自动用下一个
    - 严格校验 JSON 结构，坏数据不会写进 tvbox_Super.json，避免电视端白屏
    - 全部上游失败时保留原 tvbox_Super.json 不动
    - 兼容 http / https 以及自签证书的固定 IP 上游

依赖：仅标准库，无需 pip install
"""
import json
import os
import sys
import ssl
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "tvbox_Super.json")
UPSTREAMS_FILE = os.path.join(BASE_DIR, "upstreams.json")

TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36",
    "Accept": "application/json, text/plain, */*",
}


def normalize_url(url):
    """把中文域名转成 punycode，避免 UnicodeEncodeError"""
    from urllib.parse import urlsplit, urlunsplit
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        ascii_host = host.encode("idna").decode("ascii")
        if ascii_host == host:
            return url
        netloc = ascii_host
        if parts.port:
            netloc += ":{}".format(parts.port)
        if parts.username:
            netloc = parts.username + ("@" + netloc)
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return url


def fetch_json(url):
    """拉取并校验一个上游配置，返回解析后的 dict"""
    url = normalize_url(url)
    req = urllib.request.Request(url, headers=HEADERS)
    # 固定 IP 的上游常用自签证书，这里跳过证书校验以兼容
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
        raw = resp.read()

    text = raw.decode("utf-8", errors="replace").strip()
    if not text.startswith("{"):
        raise ValueError("返回内容不是 JSON 对象")

    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("顶层不是 JSON 对象")

    # 兼容两种主流格式：
    #   新版：sites    -> 数组（TVBox / 影视仓 / OK影视 当前主流）
    #   老版：api_site -> 对象
    sites = data.get("sites") or data.get("api_site")
    if not isinstance(sites, (dict, list)) or not sites:
        raise ValueError("缺少 sites / api_site 或内容为空")

    return data, text


def main():
    if not os.path.exists(UPSTREAMS_FILE):
        print("找不到 upstreams.json")
        sys.exit(1)

    with open(UPSTREAMS_FILE, encoding="utf-8") as f:
        cfg = json.load(f)

    urls = cfg.get("upstreams", [])
    if not urls:
        print("upstreams.json 里没有配置任何上游地址")
        sys.exit(1)

    print("开始同步，共 {} 个上游地址 ...".format(len(urls)))

    for index, url in enumerate(urls, 1):
        try:
            data, text = fetch_json(url)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(text)
                if not text.endswith("\n"):
                    f.write("\n")
            site_count = len(data.get("sites") or data.get("api_site"))
            print("[{}] 成功: {}  ({} 个接口) -> 已写入 tvbox_Super.json".format(
                index, url, site_count
            ))
            sys.exit(0)
        except Exception as e:
            print("[{}] 失败: {}  ({})".format(index, url, e))
            continue

    print("!! 所有上游都不可用，本次保留原 tvbox_Super.json 不做改动")
    sys.exit(0)


if __name__ == "__main__":
    main()
