#!/usr/bin/env python3
"""每日对比并同步上游音源版本文件，缓存已下载内容以减少重复拉取。

从上游 GitHub tree API 取全部 <源>/<版本>.js 的 blob SHA，与本地缓存索引
逐项比对：命中则跳过，未命中才下载 raw 内容并校验 SHA。随后按各源本地版本
文件重算 CreateLatest.py 的 VERSIONS，并调用它刷新 latest.js。
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent
UPSTREAM = 'pdone/lx-music-source'
BRANCH = 'main'
API_TREE = 'https://api.github.com/repos/{}/git/trees/{}?recursive=1'.format(UPSTREAM, BRANCH)
RAW_BASE = 'https://raw.githubusercontent.com/{}/{}/'.format(UPSTREAM, BRANCH)
CACHE = Path(os.environ.get('UPSTREAM_CACHE', ROOT / '.upstream-cache'))
INDEX = CACHE / 'index.json'
SKIP_DIRS = {'aggregator', 'archive'}
RE_SOURCE_FILE = re.compile(r'^([a-z][a-z0-9_-]*)/((?:v?\d+(?:\.\d+)*|latest)\.js)$')
RE_VERSION_FILE = re.compile(r'^v?(\d+(?:\.\d+)*)\.js$')
RE_VERSIONS_BLOCK = re.compile(r'(VERSIONS: Dict\[str, str\] = \{).*?(\n\})', re.S)
RE_VERSIONS_ENTRY = re.compile(r"^\s*'([^']+)':\s*'([^']+)'", re.M)
TIMEOUT = 20


def _get(url: str) -> bytes:
    headers = {'User-Agent': 'lx-music-source-sync/1.0'}
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as resp:
        return resp.read()


def blob_sha(data: bytes) -> str:
    """计算 git blob SHA-1，用于校验下载内容与上游 tree 一致。"""
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + bytes([0]) + data).hexdigest()


def version_key(version: str):
    return tuple(int(part) for part in version.split('.'))


def load_index() -> Dict[str, str]:
    if INDEX.exists():
        try:
            loaded = json.loads(INDEX.read_text(encoding='utf-8'))
            if isinstance(loaded, dict):
                return {str(k): str(v) for k, v in loaded.items()}
        except (ValueError, OSError):
            pass
    return {}


def upstream_files(tree: dict) -> Dict[str, str]:
    """取上游音源目录下所有版本文件与 latest.js 的 path -> blob sha。"""
    files = {}
    for item in tree.get('tree', []):
        if item.get('type') != 'blob':
            continue
        path = item.get('path', '')
        if path.split('/')[0] in SKIP_DIRS:
            continue
        if RE_SOURCE_FILE.match(path):
            files[path] = item['sha']
    return files


def sync_files(files: Dict[str, str]) -> List[str]:
    """只下载缓存未命中的文件，返回本地内容发生变化的路径。"""
    index = load_index()
    CACHE.mkdir(parents=True, exist_ok=True)
    changed = []
    for path, sha in sorted(files.items()):
        cached = CACHE / path
        if index.get(path) == sha and cached.is_file():
            continue
        try:
            data = _get(RAW_BASE + path)
        except Exception as exc:
            print('! 拉取失败 {}: {}'.format(path, exc))
            continue
        actual = blob_sha(data)
        if actual != sha:
            print('! SHA 不匹配 {}（本地算得 {}，上游 {}）'.format(path, actual[:8], sha[:8]))
            continue
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(data)
        index[path] = sha
        target = ROOT / path
        if not target.is_file() or target.read_bytes() != data:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            changed.append(path)
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return changed


def local_versions(root: Path = ROOT) -> Dict[str, str]:
    """按各源目录里的版本文件（文件名即 @version 去掉前导 v）取最新版本。"""
    versions: Dict[str, str] = {}
    for directory in sorted(root.iterdir()):
        if not directory.is_dir() or directory.name.startswith('.') or directory.name in SKIP_DIRS:
            continue
        found = [m.group(1) for f in directory.glob('*.js') if (m := RE_VERSION_FILE.match(f.name))]
        if found:
            versions[directory.name] = max(found, key=version_key)
    return versions


def update_create_latest(versions: Dict[str, str], cl_path: Path = ROOT / 'CreateLatest.py') -> bool:
    path = cl_path
    text = path.read_text(encoding='utf-8')
    match = RE_VERSIONS_BLOCK.search(text)
    if not match:
        print('! CreateLatest.py 未找到 VERSIONS 块')
        return False
    current = dict(RE_VERSIONS_ENTRY.findall(match.group(0)))
    merged = dict(current)
    merged.update(versions)
    entries = ["    '{}': '{}'".format(k, v) for k, v in sorted(merged.items())]
    block = "VERSIONS: Dict[str, str] = {\n" + ",\n".join(entries) + "\n}"
    if dict(RE_VERSIONS_ENTRY.findall(block)) == current:
        return False
    path.write_text(text[:match.start()] + block + text[match.end():], encoding='utf-8')
    return True


def main() -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    try:
        tree = json.loads(_get(API_TREE).decode('utf-8'))
    except Exception as exc:
        print('! 获取上游 tree 失败: {}'.format(exc))
        return 1
    files = upstream_files(tree)
    changed = sync_files(files)
    versions_updated = update_create_latest(local_versions())
    print('上游文件 {} 个，缓存未命中并更新 {} 个'.format(len(files), len(changed)))
    for path in changed:
        print('  + ' + path)
    if changed or versions_updated:
        subprocess.run([sys.executable, str(ROOT / 'CreateLatest.py')], check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
