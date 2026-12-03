"""Saved notebooks must not show local folders (user names, home directories)."""
import re
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from virtual_cells import hide_local_paths  # noqa: E402

NOTEBOOKS = sorted((ROOT / "notebooks").glob("*.ipynb"))
# Linux and macOS home folders, and Windows user folders (backslashes are doubled in the JSON)
LOCAL_FOLDER = re.compile(r"/home/[^/\s\"']+|/Users/[^/\s\"']+|[A-Za-z]:\\+Users\\+[^\\\s\"']+")


@pytest.mark.parametrize("nb", NOTEBOOKS, ids=lambda p: p.name)
def test_no_local_folders_in_saved_notebooks(nb):
    hits = sorted(set(LOCAL_FOLDER.findall(nb.read_text(encoding="utf-8"))))
    assert not hits, (f"{nb.name} shows local folders {hits}. Rerun it with the current setup cell "
                      "(it calls hide_local_paths) before committing.")


def test_hide_local_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(warnings, "formatwarning", warnings.formatwarning)  # restored after the test
    short = hide_local_paths(tmp_path)
    assert short(tmp_path / "data") == "<repo>/data"
    assert short(Path.home() / "env" / "lib") == "~/env/lib"
    msg = warnings.formatwarning("careful", UserWarning, str(tmp_path / "x.py"), 3)
    assert str(tmp_path) not in msg and "<repo>/x.py:3" in msg
    hide_local_paths(tmp_path)  # a second call (setup cell rerun) does not wrap twice
    assert warnings.formatwarning._original.__name__ == "formatwarning"
    assert warnings.formatwarning._original.__module__ == "warnings"
