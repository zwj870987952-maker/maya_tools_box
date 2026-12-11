"""Lazy, relocatable bridge. Never hot-unload scene plug-ins to change packages."""
import hashlib
import json
from pathlib import Path
import runpy
import sys


def pool():
    return Path(__file__).resolve().parents[3] / 'tools_closed_source_pool/01_animation/bend_show_banshou2'


def inventory():
    return json.loads((pool() / 'catalog.json').read_text(encoding='utf-8'))


def preflight():
    from maya import cmds
    data = inventory()
    payload = pool() / 'vendor'
    if cmds.about(apiVersion=True) < 20220000 or sys.platform != 'win32':
        raise RuntimeError('This payload requires Windows Maya 2022+; only Maya 2025.2 was checked.')
    if cmds.about(batch=True):
        raise RuntimeError('open_ui/status require an interactive Maya session')
    checks = [r for r in data['files'] if r['path'].startswith(('src/', 'tools/', 'plug-ins/'))]
    for row in checks:
        path = payload / row['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise RuntimeError('Missing or changed local payload: ' + row['path'])
    loaded = sys.modules.get('banshou2')
    selected = payload
    reused = False
    if loaded is not None:
        selected = Path(loaded.__file__).resolve().parents[2]
        if selected != payload.resolve():
            # UI callbacks and registered MPx node classes cannot safely be hot-reloaded.
            for row in checks:
                candidate = selected / row['path']
                if not candidate.is_file() or hashlib.sha256(candidate.read_bytes()).hexdigest() != row['sha256']:
                    raise RuntimeError('A different BendShow is loaded. Save your scene and restart Maya; no modules were unloaded.')
            reused = True
    account = sys.modules.get('bend_show_account')
    if account is not None and Path(account.__file__).resolve() != (selected / 'tools/bend_show_account.py').resolve():
        raise RuntimeError('Account module belongs to another package; restart Maya.')
    return {'payload': str(payload), 'runtime_package': str(selected), 'reused_existing_session': reused,
            'version': cmds.about(version=True), 'checked_files': len(checks),
            'mode': data['mode']}


def open_ui():
    from maya import cmds
    plan = preflight()
    launcher = Path(plan['runtime_package']) / 'tools/start_banshou2.py'
    runpy.run_path(str(launcher))['open_panel']()
    # Keep the dock's own restore script on this exact package, never a mixed install.
    cmds.optionVar(stringValue=('banshou2Launcher', str(launcher)))
    from banshou2 import animator_panel, release_activation
    panel = animator_panel.active
    panel.activation.update_access()
    panel.activation.tabs.setCurrentIndex(0)
    if not release_activation.is_active():
        raise RuntimeError('Local mode did not enable the panel')
    return dict(plan, panel='banshou2AnimatorPanel', active=True)
