import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maya_toolkit.tools.bend_show_banshou2 import BendShowTool
from maya_toolkit.tools.bend_show_banshou2 import runtime


class BendShowTests(unittest.TestCase):
    def test_schema(self):
        tool = BendShowTool()
        self.assertFalse(tool.parameters_schema['additionalProperties'])
        self.assertEqual('bend_show_banshou2', tool.to_mcp_tool()['name'])
        self.assertFalse(tool.validate(action='bake').success)
        self.assertFalse(tool.validate(action='inventory', extra=1).success)

    def test_inventory_and_all_payload_hashes(self):
        data = runtime.inventory()
        self.assertTrue(BendShowTool().validate(action='inventory').success)
        if not (runtime.pool() / 'vendor').is_dir():
            self.skipTest('Local-only BendShow payload is not present in this checkout')
        for row in data['files']:
            p = runtime.pool() / 'vendor' / row['path']
            self.assertEqual(row['sha256'], hashlib.sha256(p.read_bytes()).hexdigest(), row['path'])

    def test_only_account_differs(self):
        base = runtime.pool()
        import json
        original = json.loads((base / 'provenance/安装清单.json').read_text(encoding='utf-8'))
        self.assertEqual(set(original['files']), {r['path'] for r in runtime.inventory()['files']})
        self.assertEqual(['tools/bend_show_account.py'], [r['path'] for r in runtime.inventory()['files'] if r['sha256'] != r['original_sha256']])
        if not (base / 'vendor').is_dir():
            self.skipTest('Local-only BendShow account file is not present in this checkout')
        self.assertNotEqual((base / 'provenance/bend_show_account.py.original').read_bytes(),
                            (base / 'vendor/tools/bend_show_account.py').read_bytes())

    def test_import_has_no_maya_side_effect(self):
        if 'maya' not in sys.executable.lower():
            self.assertNotIn('banshou2', sys.modules)
            self.assertNotIn('bend_show_account', sys.modules)


if __name__ == '__main__':
    unittest.main(verbosity=2)
