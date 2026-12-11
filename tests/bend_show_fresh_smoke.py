"""Fresh mayapy test against the repository payload, not the reused GUI session."""
import json
from pathlib import Path
import runpy
import maya.standalone
maya.standalone.initialize(name='python')
try:
    from maya import cmds
    root = Path(__file__).resolve().parents[1]
    payload = root / 'tools_closed_source_pool/01_animation/bend_show_banshou2/vendor'
    runpy.run_path(str(payload / 'tools/start_banshou2.py'))['prepare']()
    from banshou2 import control_chain, release_activation
    controls = []
    for i in range(3):
        n = cmds.circle(n='fresh%d' % i, nr=(1, 0, 0), ch=False)[0]
        if controls:
            cmds.parent(n, controls[-1]); cmds.setAttr(n + '.tx', 2.)
        controls.append(n)
    tip = cmds.createNode('transform', p=controls[-1]); cmds.setAttr(tip + '.tx', 2.)
    h = control_chain.install(controls, endpoint=tip)
    a = cmds.xform(controls[-1], q=True, ws=True, t=True)
    cmds.setAttr(h + '.bend_fb', 45.)
    b = cmds.xform(controls[-1], q=True, ws=True, t=True)
    report = {'fresh_repository_active': release_activation.is_active(), 'bend_changed': a != b,
              'handle': h, 'maya': cmds.about(v=True)}
    assert report['fresh_repository_active'] and report['bend_changed']
    p = root / 'tools_staging_pool/01_animation/bend_show_banshou2/fresh_mayapy_verification.json'
    p.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('FRESH_REPOSITORY_PASS', json.dumps(report))
finally:
    maya.standalone.uninitialize()
