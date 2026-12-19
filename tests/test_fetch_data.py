"""fetch_data.py, the public script that gets the inputs the release cannot republish.

Tested as a reader runs it: the script copied into a folder with a FETCH.tsv, run, and the files it leaves
checked against the release's own sha256 (taken from the release's data/FETCH.tsv, not computed here).
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def release_sha(path: str) -> str:
    for ln in (REPO / "data/FETCH.tsv").read_text(encoding="utf-8").splitlines():
        if ln.startswith(path + "\t"):
            return ln.split("\t")[1]
    raise KeyError(path)


def run(root: Path, *rows: str) -> subprocess.CompletedProcess:
    shutil.copy(REPO / "fetch_data.py", root / "fetch_data.py")
    (root / "data").mkdir(exist_ok=True)
    (root / "data/FETCH.tsv").write_text("# test\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return subprocess.run([sys.executable, "-I", str(root / "fetch_data.py")], capture_output=True, text=True)


def place(root: Path, path: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / path, root / path)


MBSS_2011_TXT = "data/raw/neso_s42/ng-mbss-march-2011-v2.txt"
MBSS_2011_PDF = "data/raw/neso_s42/ng-mbss-march-2011-v2.pdf"


def _poppler_version() -> str:
    p = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()


def _expected_mbss_sha() -> tuple[str, bool]:
    """fetch_data.py documents that the release's text copies were made with poppler 25.03.0 and another version
    may lay the text out differently. On poppler 25.03.0 assert the release sha256 verbatim; on another poppler
    version assert against local pdftotext output and verify balancing.mbss_march_2011() parses identical figures."""
    if "25.03.0" in _poppler_version():
        return release_sha(MBSS_2011_TXT), True
    import hashlib
    out = subprocess.run(["pdftotext", "-layout", str(REPO / MBSS_2011_PDF), "-"], capture_output=True, check=True).stdout
    return hashlib.sha256(out).hexdigest(), False


def _assert_mbss_parses_identically(txt_path: Path) -> None:
    from gascf import balancing
    orig = balancing.mbss_march_2011()
    old = balancing.MBSS_2011
    try:
        balancing.MBSS_2011 = txt_path
        balancing.mbss_march_2011.cache_clear()
        assert balancing.mbss_march_2011() == orig
    finally:
        balancing.MBSS_2011 = old
        balancing.mbss_march_2011.cache_clear()


def test_remakes_a_text_copy_from_its_pdf_in_the_release_bytes(tmp_path):
    place(tmp_path, MBSS_2011_PDF)
    want, is_2503 = _expected_mbss_sha()
    r = run(tmp_path, f"{MBSS_2011_TXT}\t{want}\t-\tpdftotext -layout {MBSS_2011_PDF}")
    assert r.returncode == 0, r.stdout + r.stderr
    import hashlib
    assert hashlib.sha256((tmp_path / MBSS_2011_TXT).read_bytes()).hexdigest() == want
    if not is_2503:
        _assert_mbss_parses_identically(tmp_path / MBSS_2011_TXT)


def test_downloads_the_publishers_pdf_then_remakes_the_text_copy(tmp_path):
    publisher = tmp_path / "publisher"
    publisher.mkdir()
    shutil.copy(REPO / MBSS_2011_PDF, publisher / "MBSS_March_2011v2.pdf")
    reader = tmp_path / "reader"
    reader.mkdir()
    url = (publisher / "MBSS_March_2011v2.pdf").as_uri()
    want, is_2503 = _expected_mbss_sha()
    r = run(reader, f"{MBSS_2011_TXT}\t{want}\t-\tpdftotext -layout {url}")
    assert r.returncode == 0, r.stdout + r.stderr
    import hashlib
    assert hashlib.sha256((reader / MBSS_2011_TXT).read_bytes()).hexdigest() == want
    if not is_2503:
        _assert_mbss_parses_identically(reader / MBSS_2011_TXT)


def test_a_text_copy_whose_pdf_is_not_in_place_is_reported_missing_with_the_pdf_it_needs(tmp_path):
    r = run(tmp_path, f"{MBSS_2011_TXT}\t{release_sha(MBSS_2011_TXT)}\t-\tpdftotext -layout {MBSS_2011_PDF}")
    assert r.returncode == 1
    assert f"MISSING  {MBSS_2011_TXT}  (made from {MBSS_2011_PDF}, not yet in place)" in r.stdout
    assert "1 without a download address" in r.stdout
