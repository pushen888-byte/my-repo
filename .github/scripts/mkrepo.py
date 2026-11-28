#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 debs/ 生成符合 Debian 控制文件规范的 Packages 索引。
要点：
1. 逐包 dpkg-deb -f 直读，不经 dpkg-scanpackages（避免中文截断）
2. 剔除 control 内部的空行（空行会让 apt 认为段结束，导致 Filename 丢失）
3. Description 内部的空行转为 " ." 续行，保持段落完整
4. 补齐缺失的必需字段，避免 Sileo 解析异常
5. 输出严格 UTF-8
"""
import glob, hashlib, os, subprocess, sys

REQ = {"Package", "Version", "Architecture", "Maintainer", "Description", "Section"}
DEFAULTS = {
    "Maintainer": "unknown <unknown@localhost>",
    "Description": "No description provided.",
    "Section": "Tweaks",
    "Priority": "optional",
    "Installed-Size": "0",
}

def read_control(deb):
    out = subprocess.run(["dpkg-deb", "-f", deb], capture_output=True)
    if out.returncode != 0:
        print(f"WARN: 跳过无法读取的包 {deb}", file=sys.stderr)
        return None
    txt = out.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    res, in_desc = [], False
    for line in txt.split("\n"):
        if not line.strip():
            if in_desc:
                if res and res[-1] != " .":
                    res.append(" .")
            continue
        if line[0] in " \t":
            res.append(line)
            continue
        in_desc = line.startswith("Description:")
        res.append(line)
    while res and not res[-1].strip():
        res.pop()
    return res

def main():
    debs = sorted(glob.glob("debs/*.deb"))
    if not debs:
        sys.exit("debs/ 目录下没有 deb")
    out = []
    for deb in debs:
        f = read_control(deb)
        if f is None:
            continue
        keys = {l.split(":", 1)[0] for l in f if ":" in l and not l.startswith((" ", "\t"))}
        for k in sorted(REQ - keys):
            f.append(f"{k}: {DEFAULTS[k]}")
        if "Priority" not in keys:
            f.append(f"Priority: {DEFAULTS['Priority']}")
        data = open(deb, "rb").read()
        f.append(f"Filename: {deb}")
        f.append(f"Size: {len(data)}")
        f.append(f"MD5sum: {hashlib.md5(data).hexdigest()}")
        f.append(f"SHA1: {hashlib.sha1(data).hexdigest()}")
        f.append(f"SHA256: {hashlib.sha256(data).hexdigest()}")
        out.append("\n".join(f))
        print(f"  + {deb.split('/')[-1]}", file=sys.stderr)
    body = "\n\n".join(out) + "\n"
    sys.stdout.write(body)

if __name__ == "__main__":
    main()
