import compileall
import re
from pathlib import Path

from src import data, protocol

SRC = Path(__file__).resolve().parents[1] / "src"


def test_every_module_compiles():
    assert compileall.compile_dir(str(SRC), quiet=1, force=True)


def test_entrypoints_import():
    import src.cli  # noqa: F401
    import src.download  # noqa: F401
    import src.paper_run  # noqa: F401
    import src.table1  # noqa: F401


def test_filenames_with_plus_sign_parse():
    text = ("File Name: chb02_16.edf\nFile Start Time: 01:00:00\nFile End Time: 02:00:00\n"
            "Number of Seizures in File: 1\nSeizure Start Time: 130 seconds\nSeizure End Time: 212 seconds\n"
            "File Name: chb02_16+.edf\nFile Start Time: 02:00:00\nFile End Time: 03:00:00\n"
            "Number of Seizures in File: 1\nSeizure Start Time: 2972 seconds\nSeizure End Time: 3053 seconds\n")
    assert [r.filename for r in data.parse_summary(text)] == ["chb02_16.edf", "chb02_16+.edf"]
    assert [s.filename for s in protocol.parse_timeline(text)] == ["chb02_16.edf", "chb02_16+.edf"]
    assert re.fullmatch(r"chb02_[\w+]+\.edf", "chb02_16+.edf")
