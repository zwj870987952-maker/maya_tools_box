"""Run inside the already-open Maya; creates a temporary FK chain then Undo."""
import json
from pathlib import Path


def run():
    import numpy as np
    from maya import cmds
    import maya_toolkit
    from banshou2 import control_chain, endpoint_curl, animator_panel
    before = set(cmds.ls(uuid=True))
    selection = cmds.ls(sl=True, l=True) or []
    now = cmds.currentTime(q=True)
    dirty = cmds.file(q=True, modified=True)
    report = {'maya': cmds.about(v=True)}
    dry = maya_toolkit.execute_tool('bend_show_banshou2', {'action': 'open_ui'}, dry_run=True)
    assert dry.success, dry.message
    assert before == set(cmds.ls(uuid=True))
    report['dry_run_read_only'] = True
    opened = maya_toolkit.execute_tool('bend_show_banshou2', {'action': 'open_ui'})
    assert opened.success, opened.message
    report['bridge'] = opened.data
    page = animator_panel.active.activation
    report['tabs_enabled'] = {page.tabs.tabText(i): page.tabs.isTabEnabled(i) for i in range(page.tabs.count())}
    assert all(report['tabs_enabled'].values())
    cmds.undoInfo(openChunk=True, chunkName='BendShowToolboxSmoke')
    try:
        controls = []
        for i in range(3):
            n = cmds.circle(n='MTB_BendShow_Smoke_%d' % i, nr=(1, 0, 0), ch=False)[0]
            if controls:
                cmds.parent(n, controls[-1])
                cmds.setAttr(n + '.tx', 2)
            controls.append(n)
        tip = cmds.createNode('transform', n='MTB_BendShow_Smoke_Tip', p=controls[-1])
        cmds.setAttr(tip + '.tx', 2)
        handle = control_chain.install(controls, endpoint=tip)
        initial = np.array(cmds.xform(controls[-1], q=True, ws=True, t=True))
        cmds.setAttr(handle + '.bend_fb', 45.)
        bent = np.array(cmds.xform(controls[-1], q=True, ws=True, t=True))
        report['bend_displacement'] = float(np.linalg.norm(bent - initial))
        assert report['bend_displacement'] > 1e-5
        cmds.setKeyframe(handle, at='bend_fb', t=now, v=45.)
        report['key_written'] = bool(cmds.keyframe(handle + '.bend_fb', q=True, keyframeCount=True))
        assert report['key_written']
        p, f = endpoint_curl.apply([1.] * 4, [[0., 0., 1.]] * 4, {'curl_a': 35., 'curl_b': -20.})
        report['curl_finite'] = bool(np.isfinite(p).all() and np.isfinite(f).all())
        report['segment_length_error'] = float(np.max(np.abs(np.linalg.norm(np.diff(p, axis=0), axis=1) - 1)))
        assert report['curl_finite'] and report['segment_length_error'] < 1e-10
    finally:
        cmds.undoInfo(closeChunk=True)
        cmds.undo()
        cmds.currentTime(now)
        cmds.select(selection, r=True) if selection else cmds.select(clear=True)
        cmds.file(modified=dirty)
        report['scene_restored'] = set(cmds.ls(uuid=True)) == before
        assert report['scene_restored'], 'Temporary nodes were not all removed'
    destination = Path(__file__).resolve().parents[1] / 'tools_staging_pool/01_animation/bend_show_banshou2/maya_verification.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(destination.read_text(encoding='utf-8'))
    return report
