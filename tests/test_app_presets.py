"""AppTest je Preset und an den Rändern der Regler: Die Verdikt-Zeile passt zu den vorgerechneten Zahlen daneben."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import slf_constants as C
import slf_evaluation as ev
import slf_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _meldungen(at) -> list:
    return [(art, e.value) for art in ("success", "info", "warning", "error") for e in getattr(at, art)]


def _verdikt_exp2(at) -> tuple:
    s = ev.Settings(*(at.session_state[k] if k in at.session_state else P.SETTING_SPECS[k].default
                      for k in ("lage_wahl", "k_wahl", "n0_wahl", "verfahren_wahl", "seed_input")))
    art, text = ev.verdikt_experiment2(s, ev.live_wiederholungen(ev.zelle_von(s)))
    assert (art, text) in _meldungen(at), text
    return art, text


# je Preset: erwartete Art des Verdikts in Experiment 2 und ein Wort, das darin stehen muss
ERWARTET = {
    "Ungünstig, n0 = 10": ("warning", "unter der Zusage"),
    "Ein einziger Gegner": ("warning", "unter der Zusage"),
    "Gestreut δ bis 2δ": ("warning", "nachträglich ausgewählt"),
    "Bis 5δ gestreut: nicht darunter": ("info", "nicht unter der Zusage gemessen"),
    "Zwei Werte, exakt": ("warning", "unter der Zusage"),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not [m for m in _meldungen(at) if m[0] == "error"]
    art, text = _verdikt_exp2(at)
    if name in ERWARTET:
        assert art == ERWARTET[name][0] and ERWARTET[name][1] in text, text
    else:                                   # "Dieselbe Lage, n0 = 20": nicht unter der Zusage, an der Marke oder darüber
        assert art == "info" and "nachträglich ausgewählt" in text, text


def test_zwei_werte_preset_zeigt_die_schranke():
    at = _app()
    at.sidebar.button(key="preset_Zwei Werte, exakt").click().run()
    texte = " ".join(t for _, t in _meldungen(at))
    assert "Exakt 0,895" in texte and "0,911 ist mit n0 = 10" in texte


@pytest.mark.parametrize("lage", C.LAGEN_SEITE)
@pytest.mark.parametrize("verfahren,n0", [("R", 40), ("KN", 160)])
def test_jede_lage_mit_nicht_vorgerechneten_n0_ohne_fehler(lage, verfahren, n0):
    at = _app()
    at.sidebar.selectbox(key="lage_wahl").set_value(lage).run()
    at.sidebar.radio(key="verfahren_wahl").set_value(verfahren).run()
    at.sidebar.select_slider(key="n0_wahl").set_value(n0).run()
    assert not at.exception, [str(e) for e in at.exception]
    art, text = _verdikt_exp2(at)
    kz = ev.werte(ev.zelle_von(ev.Settings(lage, 10, n0, verfahren)))
    assert ("kein Urteil" in text) == (kz is None)


@pytest.mark.parametrize("schluessel,werte", [
    ("e1_N", (C.E1_N_WERTE[0], C.E1_N_WERTE[-1])), ("e1_rho", (C.E1_RHO_WERTE[0], C.E1_RHO_WERTE[-1])),
    ("k_wahl", (2, 25)), ("n0_wahl", (10, 160)), ("e5_n0", (10, 80)), ("e5_h", ("3", "12")),
])
def test_raender_der_regler(schluessel, werte):
    at = _app()
    for w in werte:
        at.select_slider(key=schluessel).set_value(w).run()
        assert not at.exception, (schluessel, w, [str(e) for e in at.exception])
        assert not [m for m in _meldungen(at) if m[0] == "error"]


def test_zwei_werte_groesste_rechnung_laeuft():
    at = _app()
    for art, key, wert in (("slider", "e5_pa", 30), ("slider", "e5_gap", 5), ("select_slider", "e5_n0", 80), ("select_slider", "e5_h", "12")):
        getattr(at, art)(key=key).set_value(wert).run()
        assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("zelle", [f"{e}|{f}" for e, f in C.E4_ZELLEN])
def test_experiment4_jede_zelle_und_hilfe(zelle):
    at = _app()
    at.selectbox(key="e4_zelle").set_value(zelle).run()
    for hilfe in [h for h, _, _ in C.HILFEN]:
        at.selectbox(key="e4_hilfe").set_value(hilfe).run()
        assert not at.exception, [str(e) for e in at.exception]
        v = at.session_state["e4_verfahren"]
        assert ev.verdikt_experiment4(zelle, v, hilfe) in _meldungen(at)


def test_pdf_wird_erzeugt():
    at = _app()
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert bytes(at.session_state["pdf"][1]).startswith(b"%PDF")
