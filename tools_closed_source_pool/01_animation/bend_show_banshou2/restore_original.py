"""Restore only the repository's account file. Run outside Maya, then restart it."""
import hashlib
import json
from pathlib import Path
import shutil


def restore():
    base = Path(__file__).resolve().parent
    target = base / 'vendor/tools/bend_show_account.py'
    original = base / 'provenance/bend_show_account.py.original'
    catalog = base / 'catalog.json'
    data = json.loads(catalog.read_text(encoding='utf-8'))
    shutil.copy2(original, target)
    for row in data['files']:
        if row['path'] == 'tools/bend_show_account.py':
            row['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
            row['size'] = target.stat().st_size
    data['mode'] = 'original_vendor_activation_required'
    catalog.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Repository account restored. Restart Maya; original activation is required.')


if __name__ == '__main__':
    restore()
