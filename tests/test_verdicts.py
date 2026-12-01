"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Schwelle und die genannten Zahlen."""

import pytest

import slf_verdikte as V


def kz(pcs, se=0.002, M=20_000, n_g=None, pcs_g=None, pcs_g_se=0.003, pgs=None, pgs_se=0.002, laeufe=300.0):
    n_g = M if n_g is None else n_g
    return {"M": M, "pcs": pcs, "pcs_se": se, "n_gueltig": n_g, "pcs_gueltig": pcs if pcs_g is None else pcs_g,
            "pcs_gueltig_se": pcs_g_se, "pgs": pcs if pgs is None else pgs, "pgs_se": pgs_se, "laeufe_je_variante": laeufe,
            "gueltig_anteil": n_g / M}


NORMAL = kz(0.964)


def test_mass_unter_der_zusage():
    assert V.grenze(0.002) == pytest.approx(0.944)
    assert V.unter(0.9439, 0.002) and not V.unter(0.944, 0.002)
    assert V.an_der_marke(0.9445, 0.002) and not V.an_der_marke(0.95, 0.002) and not V.an_der_marke(0.94, 0.002)


def test_zusage_unter_der_zusage():
    art, text = V.verdict_zusage("Rinott", kz(0.819, 0.0027), NORMAL, True)
    assert art == "warning" and "gemessen 81,9 %" in text and "96,4 %" in text and "unter der Zusage" in text


def test_zusage_nicht_unter_und_an_der_marke():
    art, text = V.verdict_zusage("KN", kz(0.962), NORMAL, False)
    assert art == "info" and "In dieser Zelle nicht unter der Zusage gemessen" in text and "keine Zusage" in text
    art, text = V.verdict_zusage("KN", kz(0.9475, 0.002), NORMAL, False)
    assert art == "info" and "An der Marke" in text and "94,8 %" in text and "nominell unter 95 %" in text


def test_zusage_kontrolle_unter_ist_ein_fehler():
    art, text = V.verdict_zusage("Rinott", kz(0.80), kz(0.93, 0.002), True)
    assert art == "error" and "Normaldaten" in text


def test_zusage_nicht_vorgerechnet_und_zusatz():
    for z, n in ((None, NORMAL), (kz(0.9), None)):
        art, text = V.verdict_zusage("Rinott", z, n, True, m_live=300, zusatz=" Z!")
        assert art == "info" and "nicht vorgerechnet" in text and "kein Urteil" in text and "300" in text and text.endswith(" Z!")


def test_zusage_teilweise_gueltig_rinott_und_kn():
    z = kz(0.80, n_g=3_500, pcs_g=0.99, pcs_g_se=0.002, pgs=0.975, pgs_se=0.001)
    art, text = V.verdict_zusage("Rinott", z, NORMAL, True)
    assert art == "info" and "Ein Gegner näher als δ" not in text and "gar nicht zugesagt" in text and "82,5 %" in text
    assert "3 500 Aufgaben" in text and "nicht unter der Zusage" in text and "97,5 %" in text and "PGS(δ)" in text
    art, text = V.verdict_zusage("KN", z, NORMAL, False)
    assert "nicht zugesagt" in text


def test_zusage_teilweise_gueltig_verfehlt_wenige_und_keine():
    z = kz(0.80, n_g=600, pcs_g=0.90, pcs_g_se=0.012, pgs=0.99, pgs_se=0.001)
    art, text = V.verdict_zusage("Rinott", z, NORMAL, True)
    assert art == "warning" and "unter der Zusage" in text and "nur große Fehlbeträge" in text
    z = kz(0.80, n_g=24, pcs_g=0.9167, pcs_g_se=0.056, pgs=0.93, pgs_se=0.002)
    art, text = V.verdict_zusage("Rinott", z, NORMAL, True)
    assert art == "warning" and "**unter** der Zusage" in text
    z = kz(0.80, n_g=24, pcs_g=0.9167, pcs_g_se=0.056, pgs=0.949, pgs_se=0.002)
    assert "an der Marke" in V.verdict_zusage("Rinott", z, NORMAL, True)[1]
    z = kz(0.80, n_g=0, pcs_g=None, pgs=0.99)
    assert "Keine einzige" in V.verdict_zusage("Rinott", z, NORMAL, True)[1]
    z = kz(0.80, n_g=5_000, pcs_g=0.948, pcs_g_se=0.003, pgs=0.99)
    assert "an der Marke" in V.verdict_zusage("KN", z, NORMAL, False)[1]


def test_satz_nachtraeglich_beide_faelle():
    vorab = {"zellen": 8, "verletzungen": [], "verletzte_zellen": [], "wenige_R": (150, 3_500), "wenige_KN": (25, 690),
             "teilgueltig": 5, "wiederholungen": 20_000}
    text = V.satz_nachtraeglich(vorab)
    assert "nachträglich" in text and "8 vorab festgelegten gestreuten Lagen zeigten keine Verletzung" in text
    assert "Rinott 150 bis 3 500, KN 25 bis 690 von 20 000" in text and "in 5 davon" in text
    assert "je 103 bis 3 544 bei Rinott und KN" in V.satz_nachtraeglich(dict(vorab, wenige_R=(103, 3_544), wenige_KN=(103, 3_544)))
    vorab = dict(vorab, verletzungen=[1], verletzte_zellen=[("a", 1, "b"), ("c", 2, "d")])
    assert "lagen 2 unter der Zusage" in V.satz_nachtraeglich(vorab)


@pytest.mark.parametrize("s,wort", [(2.7, "rechtsschief"), (-1.2, "linksschief"), (0.2, "nur wenig schief")])
def test_schiefe(s, wort):
    art, text = V.verdict_schiefe(s, 1.45, 1.2, 20_000)
    assert art == "info" and wort in text and "20 000" in text
    assert ("über den Median" in text) == (s > 0.5)
    assert "über den Median" not in V.verdict_schiefe(s, 1.0, 1.2, 20_000)[1]


def test_kopplung_beide_ausgaenge_an_der_schwelle():
    art, text = V.verdict_kopplung(0.5, 0.5, 0.4, 0.9, 0.82, 2_000, 10)
    assert art == "warning" and "hängen deutlich zusammen" in text and "0,50" in text and "0,40" in text and "0,90" in text and "82 %" in text
    art, text = V.verdict_kopplung(0.49, 0.5, 0.4, 0.9, 0.82, 2_000, 10)
    assert art == "info" and "Kein deutlicher Zusammenhang" in text


def test_falle_zweige():
    basis = kz(0.819, 0.0027)
    art, text = V.verdict_falle(basis, kz(0.877, 0.0023))
    assert art == "warning" and "Hilft, reicht nicht: 0,82 → 0,88" in text and "44 %" in text and "Deutung" in text
    art, text = V.verdict_falle(basis, kz(0.96, 0.0015))
    assert art == "success" and "reicht die Stichprobenteilung" in text
    art, text = V.verdict_falle(basis, kz(0.821, 0.0027))
    assert art == "warning" and "nicht messbar" in text
    art, text = V.verdict_falle(kz(0.96), kz(0.97))
    assert art == "info" and "nichts zu reparieren" in text


def test_hilfe_zweige():
    ref = kz(0.82, 0.0027, laeufe=300)
    art, text = V.verdict_hilfe("n0 = 160", ref, kz(0.965, 0.0013, laeufe=219))
    assert art == "success" and "bei 0,73-fachem Aufwand" in text and "verfehlt hier die Zusage" in text
    art, text = V.verdict_hilfe("Mittel aus 10 Läufen", ref, kz(0.958, 0.0014, laeufe=450))
    assert art == "info" and "aber 1,50-mal so teuer" in text
    art, text = V.verdict_hilfe("n0 = 160", ref, kz(0.9445, 0.0007, M=100_000, laeufe=378))
    assert art == "warning" and "Auch mit n0 = 160 darunter" in text and "94,5 %" in text and "100 000" in text
    art, text = V.verdict_hilfe("n0 = 20", ref, kz(0.947, 0.0016, laeufe=250))
    assert "an der Marke" in text and art == "success"
    art, text = V.verdict_hilfe("n0 = 160", kz(0.961, laeufe=40), kz(0.999, 0.0002, laeufe=160))
    assert art == "info" and "Hilft hier nichts, weil nach dem Maß nichts fehlt" in text and "4,0" in text
    art, text = V.verdict_hilfe("n0 = 20", kz(0.961, laeufe=40), kz(0.90, 0.002, laeufe=50))
    assert art == "warning" and "liegt dort nach dem Maß nicht darunter" in text


def test_zweipunkt_zweige():
    art, text = V.verdict_zweipunkt(0.8946, 0.9113, 10, True)
    assert art == "warning" and "Exakt 0,895" in text and "0,911 ist mit n0 = 10 **unmöglich**" in text and "jedes h" in text
    art, text = V.verdict_zweipunkt(0.9382, 0.9886, 20, True)
    assert art == "warning" and "unter 95 %" in text and "allein erklärt den Fehlbetrag nicht" in text
    art, text = V.verdict_zweipunkt(0.9639, 0.9999, 80, True)
    assert art == "info" and "nicht unter 95 %" in text and "Normalannahme ist trotzdem verletzt" in text
    assert "mit dem gewählten h" in V.verdict_zweipunkt(0.96, 0.99, 40, False)[1]
    assert V.verdict_zweipunkt(0.95, 0.99, 40, True)[0] == "info"                     # die 95 % selbst sind nicht "unter"


def test_lauf_zweige():
    assert V.verdict_lauf("beste", True, True, 0.0, "V3")[0] == "success"
    art, text = V.verdict_lauf("V3", False, True, 0.5, "V3")
    assert art == "info" and "gute Wahl" in text
    art, text = V.verdict_lauf("V3", False, False, 1.0, "beste")
    assert art == "warning" and "1,00·δ" in text


@pytest.mark.parametrize("pa,gap,n0", [(0.05, 0.15, 20), (0.15, 0.10, 40), (0.20, 0.05, 40)])
def test_zweipunkt_knapp_unter_95_wird_nicht_als_0950_angezeigt(pa, gap, n0):
    """Drei Reglerstellungen mit exakter PCS zwischen 0,9495 und 0,95: Auf drei Stellen gerundet stünde dort "0,950 ... unter 95 %"."""
    import slf_zweipunkt as ZP

    pcs, _ = ZP.pcs_exakt(n0, ZP.rinott_h_zwei(n0), pa, pa + gap)
    assert 0.9495 <= pcs < 0.95
    text = V.verdict_zweipunkt(pcs, ZP.schranke(n0, pa, pa + gap), n0, True)[1]
    assert "Exakt 0,950" not in text and "Exakt 0,949" in text and "unter 95 %" in text


def test_zweipunkt_schranke_knapp_unter_95_wird_nicht_als_0950_angezeigt():
    text = V.verdict_zweipunkt(0.90, 0.94996, 10, True)[1]
    assert "0,950 ist" not in text and "0,94996 ist mit n0 = 10 **unmöglich**" in text
    text = V.verdict_zweipunkt(0.90, 0.95004, 10, True)[1]
    assert "bei 0,95004, also über 95 %" in text


def test_quoten_knapp_unter_95_zeigen_so_viele_stellen_dass_sie_unter_95_bleiben():
    art, text = V.verdict_zusage("Rinott", kz(0.949775, 0.00109, M=40_000), NORMAL, True)
    assert art == "info" and "An der Marke" in text and "95,0 %" not in text and "94,98 %" in text
    art, text = V.verdict_hilfe("Mittel aus 10 Läufen", kz(0.82, 0.0027), kz(0.9495, 0.00155, laeufe=500))
    assert "an der Marke" in text and "95,0 %" not in text and "94,95 %" in text
    z = kz(0.80, n_g=5_000, pcs_g=0.949976, pcs_g_se=0.003, pgs=0.949976, pgs_se=0.003)
    text = V.verdict_zusage("Rinott", z, NORMAL, True)[1]
    assert "95,0 %" not in text and "95,00 %" not in text and "94,998 %" in text


@pytest.mark.parametrize("p", [0.80, 0.9445, 0.962, 0.90])
def test_jedes_urteil_nennt_das_n0_der_normaldaten(p):
    text = V.verdict_zusage("Rinott", kz(p, 0.002), NORMAL, True)[1]
    assert "Normaldaten gleicher Mittel und Streuungen, n0 = 10 mit einzelnen Läufen: 96,4 %" in text


def test_kontrolle_unter_der_zusage_spricht_nicht_nur_von_der_schiefe():
    text = V.verdict_zusage("Rinott", kz(0.80), kz(0.93, 0.002), True)[1]
    assert "n0 = 10" in text and "Abweichung von der Normalverteilung" in text and "Schiefe" not in text
