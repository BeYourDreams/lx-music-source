#!/usr/bin/env python3
"""sync_upstream.py 的回归测试（仅标准库，不访问外网）。"""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import sync_upstream as sync


class SyncTests(unittest.TestCase):
    def test_blob_sha(self):
        data = b'hello'
        self.assertEqual(
            sync.blob_sha(data),
            hashlib.sha1(b'blob 5' + bytes([0]) + data).hexdigest(),
        )

    def test_version_key(self):
        self.assertLess(sync.version_key('1.10.0'), sync.version_key('1.10.1'))
        self.assertLess(sync.version_key('1.9.0'), sync.version_key('1.10.0'))

    def test_upstream_files_filters_tree(self):
        tree = {'tree': [
            {'type': 'blob', 'path': 'fish/1.10.1.js', 'sha': 'a'},
            {'type': 'blob', 'path': 'fish/latest.js', 'sha': 'b'},
            {'type': 'blob', 'path': 'aggregator/2.0.0.js', 'sha': 'c'},
            {'type': 'blob', 'path': 'archive/ikun/22.js', 'sha': 'd'},
            {'type': 'blob', 'path': 'allinone/src/entry.js', 'sha': 'e'},
            {'type': 'blob', 'path': 'site/src/fish/latest.js', 'sha': 'f'},
            {'type': 'tree', 'path': 'fish', 'sha': 'g'},
        ]}
        self.assertEqual(sync.upstream_files(tree), {
            'fish/1.10.1.js': 'a',
            'fish/latest.js': 'b',
        })

    def test_local_versions_and_create_latest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'fish').mkdir()
            (root / 'fish' / '1.10.0.js').write_bytes(b'a')
            (root / 'fish' / '1.10.1.js').write_bytes(b'b')
            (root / 'allinone').mkdir()
            (root / 'allinone' / '1.0.0.js').write_bytes(b'c')
            (root / 'archive').mkdir()
            (root / 'archive' / '1.js').write_bytes(b'd')
            self.assertEqual(sync.local_versions(root), {'allinone': '1.0.0', 'fish': '1.10.1'})

            cl = root / 'CreateLatest.py'
            cl.write_text(
                "VERSIONS: Dict[str, str] = {\n    'fish': '1.10.0'\n}\n",
                encoding='utf-8',
            )
            self.assertTrue(sync.update_create_latest(sync.local_versions(root), cl))
            text = cl.read_text(encoding='utf-8')
            self.assertIn("'fish': '1.10.1'", text)
            self.assertIn("'allinone': '1.0.0'", text)
            self.assertFalse(sync.update_create_latest(sync.local_versions(root), cl))


if __name__ == '__main__':
    unittest.main()
