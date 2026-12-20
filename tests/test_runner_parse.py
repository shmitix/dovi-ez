import pytest

from dovi_web.runner import ScanParseError, convert_command, parse_scan_output, scan_command

MEL = """\
---------------------------------------------------
File:   movie.mkv
Status: DV Profile 7 MEL (Safe)
Action: CONVERT
---------------------------------------------------
"""


def test_parse_mel():
    r = parse_scan_output(MEL)
    assert (r.status, r.action) == ("DV Profile 7 MEL (Safe)", "CONVERT")


def test_parse_simple_fel():
    r = parse_scan_output("Status: DV Profile 7 FEL (Simple)\nAction: CONVERT*\n")
    assert (r.status, r.action) == ("DV Profile 7 FEL (Simple)", "CONVERT*")


def test_parse_profile8():
    r = parse_scan_output("Status: DV Profile 8.1\nAction: IGNORE\n")
    assert (r.status, r.action) == ("DV Profile 8.1", "IGNORE")


def test_parse_garbage_raises():
    with pytest.raises(ScanParseError):
        parse_scan_output("No MKV files found.\n")


def test_commands():
    assert scan_command("/app/dovi_convert.py", "/media/a.mkv")[1:] == [
        "/app/dovi_convert.py", "scan", "/media/a.mkv"]
    cmd = convert_command("/app/dovi_convert.py", "/media/a.mkv", "/cache")
    assert cmd[1:] == ["/app/dovi_convert.py", "convert", "/media/a.mkv",
                       "-y", "--temp", "/cache"]
    cmd = convert_command("/app/dovi_convert.py", "/media/a.mkv", "/cache", include_simple=True)
    assert "--include-simple" in cmd and cmd[-1] == "--include-simple"
