"""Context-menu multi-select: one process per selected file must collapse into one batch."""

import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

SRC = str(Path(__file__).resolve().parents[1] / "src")

CHILD = textwrap.dedent(
    """
    import json, sys
    sys.path.insert(0, {src!r})
    from context_menu.window import _claim_batch
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    result = _claim_batch({path!r})
    print("RESULT:" + json.dumps(result))
    """
)


@pytest.mark.skipif(sys.platform.startswith("win"), reason="uses Qt local sockets with unique names per run")
def test_multi_select_is_one_batch(tmp_path):
    files = []
    for i in range(6):
        f = tmp_path / f"track_{i}.mp3"
        f.write_bytes(b"x")
        files.append(str(f))

    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    procs = []
    for path in files:
        code = CHILD.format(src=SRC, path=path)
        procs.append(
            subprocess.Popen(
                [sys.executable, "-c", code],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )
        )
        time.sleep(0.15)  # Explorer spawns the processes in quick succession

    outputs = []
    for proc in procs:
        out, err = proc.communicate(timeout=120)
        line = next((ln for ln in out.splitlines() if ln.startswith("RESULT:")), None)
        assert line is not None, f"child failed: {err[-800:]}"
        outputs.append(json.loads(line[len("RESULT:") :]))

    collectors = [o for o in outputs if o is not None]
    handed_off = [o for o in outputs if o is None]
    assert len(collectors) == 1, outputs
    assert len(handed_off) == 5
    assert sorted(collectors[0]) == sorted(files)
