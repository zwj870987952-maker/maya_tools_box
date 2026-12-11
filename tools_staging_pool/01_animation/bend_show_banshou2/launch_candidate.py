"""Admission launcher; import has no Maya side effects."""
from pathlib import Path
import runpy


def launch():
    root = Path(__file__).resolve().parents[3]
    return runpy.run_path(str(root / 'maya_toolkit/tools/bend_show_banshou2/runtime.py'))['open_ui']()


def onMayaDroppedPythonFile(*unused):
    return launch()
