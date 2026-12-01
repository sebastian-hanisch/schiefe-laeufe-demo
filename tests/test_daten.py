"""Die vorgerechneten Zellen: Form, Prüfsumme, h und kleine neu gerechnete Teilmengen (als Band); der Zwischenspeicher des Werkzeugs ändert
keine Zahl."""

import json

import numpy as np

import slf_evaluation as ev
import slf_make_tables as MT
import slf_zellen as Z


def test_check_des_erzeugers_ist_gruen(capsys):
    assert MT.check() == 0, capsys.readouterr().out


def test_alle_zellen_der_liste_sind_vorhanden_und_die_datei_ist_klein():
    t = ev.tabellen()
    namen = {z.schluessel for z, _ in MT.zellen_liste()}
    assert namen <= set(t["zellen"]) and len(t["zellen"]) == len(namen) + 1          # dazu die Zelle mit festem Umfang
    assert MT.ZIEL.stat().st_size < 1_000_000


def test_zwischenspeicher_aendert_keine_zahl():
    sp = MT.Speicher(40, 60, 10)
    for z in (Z.Zelle("n20", "tor", "ung", 10, "R", 10), Z.Zelle("n20", "tor", "ung", 10, "KN", 10), Z.Zelle("n20", "tor", "ung", 10, "KN", 10, 5),
              Z.Zelle("n20", "tor", "ung", 10, "teil", 10)):
        assert Z.messe(z, 20_000, wdh0=40, m=60) == Z.messe(z, 20_000, wdh0=40, m=60, tor_fabrik=sp.quelle)
    klein = MT.Speicher(0, 20, 10, tiefe=16, schritt=8)                               # Läufe jenseits der Tiefe werden direkt simuliert
    z = Z.Zelle("n20", "tor", "ung", 10, "R", 10)
    assert Z.messe(z, 20_000, m=20) == Z.messe(z, 20_000, m=20, tor_fabrik=klein.quelle)


def test_streuungen_der_normalkontrolle_neu_gerechnet():
    t = ev.tabellen()
    for einstellung in ("basis", "n20"):
        neu = Z.streuungen(einstellung, (0.0, 1.0), 40_000, seed=123)
        for k, v in neu.items():
            assert abs(v / t["sd"][einstellung][k] - 1) < 0.03
    assert np.all(np.diff([t["sd"]["basis"][f"{x:g}"] for x in (0, 1, 2, 3, 5)]) > 0)


def test_wahrheit_in_den_metadaten():
    t = json.loads(MT.ZIEL.read_text(encoding="utf-8"))
    from slf_lagen import tor_basis
    for e, w in t["meta"]["wahrheit"].items():
        assert abs(tor_basis(e)[2] - w["E"]) < 1e-9 and abs(tor_basis(e)[3] - w["delta"]) < 1e-9
    assert t["meta"]["fest_n"] == round(Z.kennzahlen(t["zellen"]["basis/tor/ung/k10/R/n0=10/b=1/tor/s0"], 10)["laeufe_je_variante"])
