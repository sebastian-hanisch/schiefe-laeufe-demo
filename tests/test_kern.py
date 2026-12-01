"""Mini-Instanzen je Einheit: Rinotts h und Umfang, Rinott und KN an festen Beobachtungen, Hilfen, Lagen, Zähler, Zwei-Werte-Rechnung."""

import math

import numpy as np
import pytest

import slf_constants as C
import slf_hilfen as H
import slf_kn as KN
import slf_konstanten as K
import slf_lagen as L
import slf_rinott as RI
import slf_zellen as Z
import slf_zweipunkt as ZP


@pytest.mark.parametrize("n0,k,soll", [(10, 2, 2.6141), (20, 2, 2.4525), (40, 2, 2.3856), (10, 10, 4.2895), (20, 10, 3.8753), (40, 10, 3.7157)])
def test_rinotts_h_gegen_tabellenwerte(n0, k, soll):
    # Werte aus einer eigenen Quadratur derselben Gleichung (sechs Stellen genau bis 1,5e-4), keine Literaturtabelle
    assert K.rinott_h(k, n0) == pytest.approx(soll, abs=1.5e-4)


def test_umfang_von_hand():
    # Zwei Werte, n0 = 10, h(2, 10) = 2,6141: m Staus -> S² = 100·m·(10-m)/90
    h = ZP.rinott_h_zwei(10)
    assert [int(ZP.umfang_bei_staus(m, 10, h, 1.0)) for m in range(4)] == [10, 69, 122, 160]
    assert RI.umfang(0.0, h, 1.0, 10) == 10                         # S² = 0 -> n0
    assert RI.umfang(4.0, 2.0, 1.0, 5) == 16                        # ganzzahliger Wert wird nicht aufgerundet


def test_rinott_zwei_varianten_von_hand(feste):
    # Erste Stufe (Erträge) A: 1, 3 (S² = 2), B: 0, 0 (S² = 0). h = 2, delta = 1: N_A = 8, N_B = 2.
    # Zweite Stufe A: sechsmal -4 -> Gesamtmittel (4 - 24)/8 = -2,5 < B = 0: B wird gewählt.
    q = feste([[1, 3] + [-4] * 6, [0, 0]])
    e = RI.rinott(q, 1, 2, 1.0, 2, h=2.0)
    assert e.N[0].tolist() == [8, 2] and e.wahl[0] == 1 and e.mittel[0].tolist() == pytest.approx([-2.5, 0.0])
    assert RI.pruefe_ergebnis(e) == []


def test_kn_zwei_varianten_in_drei_schritten(feste):
    # k = 2, n0 = 2, alpha = 0,05: eta = ½((0,1)^(-2) - 1) = 49,5, h² = 99. Differenzen 1, 3 -> S² = 2, delta = 3:
    # W(r) = max(0, 3/(2r)·(99·2/9 - r)) -> r=2: 15,0; r=3: 9,5; r=4: 6,75 ... Mit Summen: r·W = max(0, 33 - 1,5 r).
    daten_a = [1, 3] + [20] * 100                      # KN liest bis zu 63 Beobachtungen im Voraus
    daten_b = [0, 0] + [0] * 100
    q = feste([daten_a, daten_b])
    e = KN.kn(q, 1, 2, 3.0, 2, spur=True)
    assert KN.kn_h2(2, 2) == pytest.approx(99.0)
    assert KN.kn_grenze(np.array([[0.0, 2.0], [2.0, 0.0]]), 2, 99.0, 3.0)[0, 1] == pytest.approx(15.0)
    # r=2: Mittel 2 gegen 0, Abstand 2 < 15; r=3: Mittel 8 gegen 0, Abstand 8 < 9,5; r=4: Mittel 11 gegen 0 > 6,75 -> B scheidet aus
    assert [s["r"] for s in e.spur] == [2, 3, 4]
    assert e.wahl[0] == 0 and e.N[0].tolist() == [4, 4] and e.spur[-1]["ausgeschieden"] == [1]


def test_blockmittel_von_hand(feste):
    q = H.BlockQuelle(feste([[1, 3, 5, 7, 9, 11]]), 2)
    x = q.aus_start(np.zeros(3, np.uint64), np.zeros(3, np.int64), np.arange(3))
    assert x.tolist() == [2.0, 6.0, 10.0]
    assert H.rohe_laeufe(np.array([10, 12]), 5).tolist() == [50, 60]
    with pytest.raises(ValueError):
        H.BlockQuelle(feste([[1]]), 0)


def test_blockmittel_in_teilen_ohne_wirkung(feste, monkeypatch):
    q = H.BlockQuelle(feste([[float(i) for i in range(40)]]), 4)
    j = np.arange(10)
    a = q.aus_start(np.zeros(10, np.uint64), np.zeros(10, np.int64), j)
    monkeypatch.setattr(H, "STUECK_ROH", 8)
    assert q.aus_start(np.zeros(10, np.uint64), np.zeros(10, np.int64), j).tolist() == a.tolist() == [4 * i + 1.5 for i in range(10)]


def test_teilung_zaehlt_die_erste_stufe_zusaetzlich():
    # gleiche Quelle -> gleiche erste Stufe -> gleicher Umfang wie Rinott; Teilung kostet je Variante genau n0 rohe Läufe mehr
    z = Z.Zelle("n20", "tor", "ung", 10, "R", 10)
    u, _ = Z.aufgaben(z, 30, 7)
    q = Z.baue_quelle(z, u, 7)
    delta = L.tor_basis("n20")[3]
    e = RI.rinott(q, 30, 10, delta, 10)
    _, N, laeufe = H.rinott_teilung(q, 30, 10, delta, 10)
    assert np.array_equal(N, e.N)
    assert np.array_equal(laeufe, e.laeufe + 10 * 10)


def test_teilung_waehlt_nur_mit_neuen_laeufen(feste):
    # erste Stufe spricht klar für A, die neuen Läufe für B: mit Teilung wird B gewählt, ohne Teilung A.
    # h(2, 2) = 12,63, S² = 2 bei beiden, delta = 2: N = 80. Rinott: A (202 + 78·0)/80 = 2,5 gegen B (2 + 78)/80 = 1,0.
    q = feste([[100, 102] + [0] * 100, [0, 2] + [1] * 100])
    wahl, N, _ = H.rinott_teilung(q, 1, 2, 2.0, 2)
    assert N[0].tolist() == [80, 80] and wahl[0] == 1
    assert RI.rinott(q, 1, 2, 2.0, 2).wahl[0] == 0


def test_fester_umfang_von_hand(feste):
    wahl, laeufe = H.fester_umfang(feste([[0, 0, 9], [2, 2, 2]]), 1, 2, 2)
    assert wahl[0] == 1 and laeufe[0] == 4
    assert H.fester_umfang(feste([[0, 0, 9], [2, 2, 2]]), 1, 2, 3)[0][0] == 0          # mit drei Läufen gewinnt A (3 > 2)


def test_lagen_liegen_in_ihren_bereichen():
    assert L.lage_ung(3, 4).tolist() == [[0, 1, 1, 1]] * 3
    assert L.lage_treppe(2, 4).tolist() == [[0, 1, 2, 3]] * 2
    e = L.lage_stetig(2000, 10, 1)
    assert (e[:, 0] == 0).all() and e[:, 1:].min() >= 1.0 and e[:, 1:].max() <= 2.0 and np.unique(e[:, 1:]).size > 10_000
    for lage, (lo, hi) in C.RASTER.items():
        r = L.ziehe_lage(lage, 3000, 10, 2)
        assert set(np.unique(r[:, 1:]) * 8) == set(range(lo, hi + 1))
    with pytest.raises(ValueError):
        L.ziehe_lage("x", 1, 2, 0)


def test_raster_hat_eine_punktmasse_bei_delta_stetig_nicht():
    r = L.ziehe_lage("raster2", 20_000, 10, 3)[:, 1:]
    assert (r == 1.0).mean() == pytest.approx(1 / 9, abs=0.01)
    assert (r.min(axis=1) == 1.0).mean() == pytest.approx(1 - (8 / 9) ** 9, abs=0.02)
    assert (L.ziehe_lage("stetig", 20_000, 10, 3)[:, 1:] == 1.0).sum() == 0


def test_zusage_gueltig():
    e = np.array([[0, 1.0, 2.0], [0, 0.875, 3.0], [0, 1.0 - 1e-12, 1.0]])
    assert L.zusage_gueltig(e).tolist() == [True, False, True]


def test_auslastungen_treffen_die_zielwerte():
    e = L.ziehe_lage("stetig", 40, 5, 9)
    rho = L.auslastungen("n20", e)
    assert (rho[:, 0] == 0.7).all()
    from slf_mm1 import mittlere_wartezeit
    for r, x in zip(rho[:3, 1:].ravel(), e[:3, 1:].ravel()):
        # lineare Interpolation zwischen exakten Stützstellen: Abweichung der wahren Wartezeit unter 1e-5 (relativ)
        assert mittlere_wartezeit(float(r), 20) == pytest.approx(L.tor_basis("n20")[2] + x * L.tor_basis("n20")[3], rel=1e-5)
    with pytest.raises(ValueError):
        L.auslastungen("n20", np.linspace(0, 3, 200).reshape(1, -1))


def test_zaehler_von_hand():
    u = np.array([[0, 1.0, 0.5], [0, 1.0, 0.5], [0, 2.0, 1.0]])
    z = Z.zaehle(np.array([0, 2, 2]), u, np.array([30, 40, 50]))
    # Aufgabe 1: beste; Aufgabe 2: Variante 0,5 zurück (gute Wahl, aber nicht die beste); Aufgabe 3: genau 1 zurück (nur "höchstens")
    assert (z["M"], z["pcs"], z["pgs"], z["pgs_hoechstens"], z["gueltig"], z["pcs_gueltig"], z["laeufe"]) == (3, 1, 2, 3, 1, 0, 120.0)
    kz = Z.kennzahlen(Z.addiere(z, z), 3)
    assert kz["M"] == 6 and kz["pcs"] == pytest.approx(1 / 3) and kz["laeufe_je_variante"] == pytest.approx(240 / 6 / 3)


def test_standardfehler_und_kennzahlen_ohne_gueltige_aufgabe():
    assert Z.standardfehler(0.5, 100) == pytest.approx(0.05)
    kz = Z.kennzahlen({"M": 10, "pcs": 5, "pgs": 7, "pgs_hoechstens": 8, "gueltig": 0, "pcs_gueltig": 0, "laeufe": 100.0,
                       "laeufe_quadrat": 1000.0, "abgeschnitten": 0}, 2)
    assert kz["pcs_gueltig"] is None and kz["n_gueltig"] == 0


# --- Zwei Werte ----------------------------------------------------------------------------------------------------------------------------
def test_zweipunkt_schranke_von_hand():
    assert (0.8 ** 10) == pytest.approx(0.1074, abs=5e-5)
    assert ZP.schranke(10, 0.1, 0.2) == pytest.approx(1 - 0.8 ** 10 * (1 - 0.9 ** 10 / 2))
    assert ZP.schranke(10, 0.1, 0.2) == pytest.approx(0.9113, abs=5e-5)


def test_zweipunkt_werte_und_teilung():
    pcs, laeufe = ZP.pcs_exakt(10, ZP.rinott_h_zwei(10), 0.1, 0.2)
    pcs_t, laeufe_t = ZP.pcs_exakt(10, ZP.rinott_h_zwei(10), 0.1, 0.2, teilung=True)
    assert pcs == pytest.approx(0.8946, abs=5e-5) and laeufe == pytest.approx(88.2, abs=0.05)
    assert pcs_t == pytest.approx(0.9059, abs=5e-5) and laeufe_t == pytest.approx(laeufe + 10, abs=1e-6)
    assert ZP.pcs_fest(88, 0.1, 0.2) == pytest.approx(0.9698, abs=5e-5)


def test_zweipunkt_p_a_gewinnt_mit_gleichstand():
    # beide mit 1 Lauf: A Stau 0,5, B Stau 0,5: A gewinnt nur bei (0, 1) = 0,25, Gleichstand 0,5 -> 0,25 + 0,25
    v = ZP.binom_vektor(1, 0.5)
    assert ZP.p_a_gewinnt(0, v, 1, 0, v, 1) == pytest.approx(0.5)


def test_binomvektor_gegen_math_comb():
    for n, p in ((0, 0.3), (7, 0.25), (300, 0.05)):
        soll = [math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
        assert ZP.binom_vektor(n, p) == pytest.approx(soll, rel=1e-9, abs=1e-15)


def test_handtabelle():
    t = ZP.handtabelle(10, ZP.rinott_h_zwei(10), 0.1, 0.2)
    assert [z["laeufe"] for z in t] == [10, 69, 122, 160]
    assert t[0]["p_b"] == pytest.approx(0.8 ** 10)
