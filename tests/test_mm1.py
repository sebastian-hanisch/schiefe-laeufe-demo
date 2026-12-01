"""Das Tor: Wahrheit und Simulation an von Hand rechenbaren Fällen (Kern-Einheiten)."""

import math

import numpy as np
import pytest

import slf_mm1 as T
import slf_rng as R


@pytest.mark.parametrize("rho", [0.5, 0.7, 0.9, 1.3])
def test_zwei_lkw_von_hand(rho):
    # Lkw 2 wartet nur, wenn er vor dem Ende der Abfertigung von Lkw 1 kommt (rho/(1+rho)), dann im Mittel rho; Mittel beider = Hälfte
    assert T.mittlere_wartezeit(rho, 2) == pytest.approx(0.5 * rho / (1 + rho) * rho, abs=1e-14)
    g = T.systemverteilung(rho, 2)
    p_leer = 1 / (1 + rho)                         # Lkw 1 ist fertig, bevor Lkw 2 kommt
    assert g == pytest.approx([0.5 * (1 + p_leer), 0.5 * (1 - p_leer)], abs=1e-14)


@pytest.mark.parametrize("rho,tau", [(0.7, 1.0), (0.81, 5.0), (1.2, 2.0)])
def test_anteil_ueber_tau_zwei_lkw(rho, tau):
    # Lkw 2 kommt vor dem Ende von Lkw 1 UND die Restzeit übersteigt tau
    assert T.anteil_laenger(rho, 2, tau) == pytest.approx(0.5 * rho / (1 + rho) * math.exp(-tau / rho), rel=1e-12)


def test_anteil_bei_tau_null_ist_wahrscheinlichkeit_zu_warten():
    g = T.systemverteilung(0.7, 30)
    assert T.anteil_laenger(0.7, 30, 0.0) == pytest.approx(1 - g[0], rel=1e-12)


def test_systemverteilung_ist_eine_verteilung():
    for rho, N in ((0.3, 1), (0.7, 50), (1.4, 80)):
        g = T.systemverteilung(rho, N)
        assert g.sum() == pytest.approx(1.0, abs=1e-12) and (g >= 0).all() and g.size == N


def test_wahrheit_der_beispielzelle():
    assert T.mittlere_wartezeit(0.7, 100) == pytest.approx(1.45317, abs=5e-6)
    assert T.mittlere_wartezeit(0.7, 20) == pytest.approx(0.96944, abs=5e-6)


def test_wartezeit_waechst_mit_rho_und_naehert_sich_dem_gleichgewicht():
    werte = [T.mittlere_wartezeit(r, 60) for r in (0.3, 0.5, 0.7, 0.9)]
    assert werte == sorted(werte)
    assert T.mittlere_wartezeit(0.5, 600) == pytest.approx(0.5 ** 2 / 0.5, rel=0.02)     # Gleichgewicht rho²/(1-rho)


def test_rho_zu_mittel_kehrt_die_wahrheit_um():
    ziel = T.mittlere_wartezeit(0.83, 40)
    assert T.rho_zu_mittel(ziel, 40) == pytest.approx(0.83, abs=1e-9)
    with pytest.raises(ValueError):
        T.rho_zu_mittel(1e-9, 40)


def test_ungueltige_eingaben():
    for rho, N in ((0.0, 10), (-1.0, 10), (0.7, 0)):
        with pytest.raises(ValueError):
            T.systemverteilung(rho, N)


def test_lindley_drei_lkw_von_hand():
    # Lkw 1 braucht 3, Lkw 2 kommt nach 1 (wartet 2) und braucht 1, Lkw 3 kommt 5 später: W2 + S2 - A3 = 2 + 1 - 5 < 0 -> 0
    w = T.lindley([0.0, 1.0, 5.0], [3.0, 1.0, 2.0])
    assert w.tolist() == [0.0, 2.0, 0.0]
    w = T.lindley([0.0, 1.0, 1.0], [3.0, 2.0, 2.0])
    assert w.tolist() == [0.0, 2.0, 3.0]


def test_differenzen_von_hand():
    rho = 0.5                       # p = 1/3
    d = T.differenzen([1 / 6, 1 / 3, 2 / 3], rho)
    assert d[0] == pytest.approx(-0.5 * math.log(0.5))         # u < p: Abfertigung länger, D = -rho·ln(u/p)
    assert d[1] == pytest.approx(0.0, abs=1e-12)              # genau u = p: D = ln(1) = 0
    assert d[2] == pytest.approx(math.log(0.5))                # u > p: D = ln((1-u)/(1-p))


def test_differenzen_haben_die_verteilung_von_dienst_minus_ankunft():
    rho = 0.7
    u = (np.arange(1, 200_001) - 0.5) / 200_000                # gleichmäßiges Raster = genaue Umkehrung
    d = T.differenzen(u, rho)
    assert d.mean() == pytest.approx(rho - 1.0, abs=2e-4)
    assert (d > 0).mean() == pytest.approx(rho / (1 + rho), abs=1e-4)
    assert d.var() == pytest.approx(rho ** 2 + 1.0, rel=2e-3)


def _lauf_skalar(start_u64: int, rho: float, N: int, tau: float):
    """Eigene Schleife mit der skalaren SplitMix64-Klasse: je Ausgabe erst die oberen, dann die unteren 32 Bit, je 23 Bit."""
    g = R.SplitMix64(start_u64)
    halbe = []
    while len(halbe) < N - 1:
        z = g.next_u64()
        halbe += [(z >> 32) >> 9, (z & 0xFFFFFFFF) >> 9]
    w, summe, ueber = 0.0, 0.0, 0
    for bits in halbe[: N - 1]:
        u = (bits + 0.5) * 2.0 ** -23
        p = rho / (1 + rho)
        d = -rho * math.log(u / p) if u < p else math.log((1 - u) / (1 - p))
        w = max(w + d, 0.0)
        summe += w
        ueber += w > tau
    return summe / N, ueber / N


@pytest.mark.parametrize("rho,N", [(0.7, 100), (0.9, 7), (1.2, 20), (0.7, 2)])
def test_vektorisierte_simulation_gegen_skalare_schleife(rho, N):
    start = R.strom_start(99, 11, np.arange(3))
    mittel, anteil = T.laeufe(start, 5, rho, N, tau=1.0)
    for i in range(3):
        lauf_start = int(R.strom_start(int(start[i]), 5))
        m, a = _lauf_skalar(lauf_start, rho, N, 1.0)
        assert mittel[i] == pytest.approx(m, rel=2e-5, abs=1e-6)
        assert anteil[i] == pytest.approx(a, abs=1.5 / N)


def test_ein_lkw_wartet_nie():
    assert T.laeufe(R.strom_start(1, 2, np.arange(5)), 0, 0.7, 1).tolist() == [0.0] * 5


def test_rechenbloecke_aendern_nichts(monkeypatch):
    start = R.strom_start(3, 4, np.arange(500))
    a = T.laeufe(start, 2, 0.7, 30)
    monkeypatch.setattr(T, "BLOCK", 7)
    b = T.laeufe(start, 2, 0.7, 30)
    assert b == pytest.approx(a, abs=1e-6)


def test_lauf_haengt_nur_an_strom_und_nummer():
    start = R.strom_start(3, 4, np.arange(4))
    alle = T.laeufe(start[:, None], np.arange(6)[None, :], 0.7, 20)
    assert T.laeufe(start[2], 4, 0.7, 20) == pytest.approx(alle[2, 4], abs=1e-6)


def test_ertrag_dreht_nur_das_vorzeichen():
    q = T.TorQuelle([0.7, 0.8], 20, seed=5)
    st = q.starts(np.array([3, 3]), np.array([0, 1]))
    x = q.aus_start(st, np.array([0, 1]), np.array([2, 2]), np.array([3, 3]))
    direkt = T.laeufe(st, 2, np.array([0.7, 0.8]), 20)
    assert x == pytest.approx(-direkt) and (x <= 0).all()
    assert T.ertrag(np.array([1.0, 2.5])).tolist() == [-1.0, -2.5]


def test_torquelle_je_wiederholung_braucht_die_wiederholung():
    q = T.TorQuelle([[0.7, 0.8], [0.5, 0.6]], 10, seed=5)
    with pytest.raises(ValueError):
        q.rho_bei(None, np.array([0]))
    assert q.rho_bei(np.array([1, 0]), np.array([1, 0])).tolist() == [0.6, 0.7]
