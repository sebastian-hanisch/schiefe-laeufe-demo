"""Kopierte Dateien stimmen mit ihrer Quelle überein, wenn die Quelle neben dem Repo liegt (sonst übersprungen).

* slf_rng/konstanten/quellen/rinott/kn: Kopien aus auswahlzusage-demo; geändert ist nur das Präfix, davor steht eine Herkunftszeile.
* slf_rng: Der obere Teil ist dazu die wörtliche SplitMix64-Vorlage des Website-Repos.
* modul_frisch.py und seine Tests: wörtliche Kopie aus taktik-muster-demo."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
QUELLE = ROOT.parent / "auswahlzusage-demo"
VORLAGE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
TAKTIK = ROOT.parent / "taktik-muster-demo"
KERN = ("rng", "konstanten", "quellen", "rinott", "kn")


def _text(pfad: Path) -> str:
    return pfad.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")


@pytest.mark.parametrize("name", KERN)
def test_kernmodul_ist_kopie_bis_auf_das_praefix(name):
    quelle = QUELLE / f"asz_{name}.py"
    if not quelle.is_file():
        pytest.skip("auswahlzusage-demo liegt nicht neben dem Repo")
    kopie = _text(ROOT / f"slf_{name}.py")
    kopf, rest = kopie.split("\n", 1)
    assert kopf.startswith(f"# Kopie von auswahlzusage-demo/asz_{name}.py")
    assert rest == _text(quelle).replace("asz_", "slf_")


@pytest.mark.skipif(not VORLAGE.is_file(), reason="Vorlage liegt nicht neben dem Repo")
def test_splitmix64_teil_ist_woertlich_die_vorlage():
    marke = "MASK = (1 << 64) - 1"
    vorlage = _text(VORLAGE)[_text(VORLAGE).index(marke):].strip()
    kopie = _text(ROOT / "slf_rng.py")
    kopie = kopie[kopie.index(marke):]
    assert kopie[: kopie.index("# --- vektorisierte Fassung")].strip() == vorlage


@pytest.mark.skipif(not (TAKTIK / "modul_frisch.py").is_file(), reason="taktik-muster-demo liegt nicht neben dem Repo")
def test_modul_frisch_ist_eine_kopie():
    assert _text(ROOT / "modul_frisch.py") == _text(TAKTIK / "modul_frisch.py")
    quelle = _text(TAKTIK / "tests" / "test_modul_frisch.py").strip()
    assert _text(ROOT / "tests" / "test_modul_frisch.py").startswith(quelle)      # dahinter nur der Aufbau-Test für app.py
