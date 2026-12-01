"""Orakel gegen die Definition, jeweils auf einem anderen Rechenweg als die Demo.

* Wahrheit (Rekursion über die Zahl im System) gegen frisch simulierte Läufe aus getrennten Ankunfts- und Abfertigungszeiten (numpy-Generator,
  eigene Lindley-Schleife).
* Rinotts h gegen seine Definition per Monte Carlo.
* Vektorisiertes Rinott und KN gegen Schleifen über Einzelbeobachtungen, mehrere Wiederholungen je Stapel.
* Normal-Kontrolle: Mit Normaldaten gleicher Mittel und Streuungen liegt Rinott nicht unter der Zusage.
* PCS und PGS aus den wahren Mitteln neu gezählt.
* Zwei-Werte-Abzählung gegen Aufzählung mit math.comb und gegen Simulation mit dem Verfahren.
"""

import math

import numpy as np
import pytest

import slf_kn as KN
import slf_konstanten as K
import slf_lagen as L
import slf_mm1 as T
import slf_rinott as RI
import slf_zellen as Z
import slf_zweipunkt as ZP
from conftest import kn_naiv, rinott_naiv


def _simuliere_getrennt(rho, N, anzahl, seed, tau):
    """Abfertigungs- und Zwischenankunftszeiten getrennt gezogen (numpy PCG64), eigene Schleife."""
    g = np.random.default_rng(seed)
    w = np.zeros(anzahl)
    summe = np.zeros(anzahl)
    ueber = np.zeros(anzahl)
    for _ in range(N - 1):
        w = np.maximum(w + rho * g.standard_exponential(anzahl) - g.standard_exponential(anzahl), 0.0)
        summe += w
        ueber += w > tau
    return summe / N, ueber / N


@pytest.mark.parametrize("rho,N", [(0.7, 100), (0.9, 20), (1.2, 30), (0.5, 3)])
def test_wahrheit_gegen_frische_laeufe_mit_getrennten_zeiten(rho, N):
    m, a = _simuliere_getrennt(rho, N, 200_000, 3, 2.0)
    for x, soll in ((m, T.mittlere_wartezeit(rho, N)), (a, T.anteil_laenger(rho, N, 2.0))):
        assert abs(x.mean() - soll) < 4.5 * x.std() / math.sqrt(x.size) + 1e-12


@pytest.mark.parametrize("rho,N", [(0.7, 100), (0.9, 100), (0.73388, 20), (1.1, 100)])
def test_simulation_der_demo_gegen_wahrheit_und_gegen_getrennte_zeiten(rho, N):
    x, a = T.laeufe(T.R.strom_start(1234, 7, np.arange(150_000)), 0, rho, N, tau=3.0)
    se = x.std() / math.sqrt(x.size)
    assert abs(x.mean() - T.mittlere_wartezeit(rho, N)) < 4.5 * se
    assert abs(a.mean() - T.anteil_laenger(rho, N, 3.0)) < 4.5 * a.std() / math.sqrt(a.size)
    y, _ = _simuliere_getrennt(rho, N, 150_000, 11, 3.0)
    assert x.std() == pytest.approx(y.std(), rel=0.03)
    for q in (0.25, 0.5, 0.9):
        assert np.quantile(x, q) == pytest.approx(np.quantile(y, q), rel=0.03)


@pytest.mark.parametrize("k,n0", [(2, 10), (10, 10), (25, 40)])
def test_rinotts_h_erfuellt_seine_definition(k, n0):
    # P(max über i < k von Z_i·sqrt(nu·(1/X_i + 1/Y)) <= h) = 0,95 mit Z normal, X_i, Y Chi-Quadrat
    g = np.random.default_rng(17)
    M = 400_000
    nu = n0 - 1
    y = g.chisquare(nu, M)
    maxi = np.full(M, -np.inf)
    for _ in range(k - 1):
        maxi = np.maximum(maxi, g.standard_normal(M) * np.sqrt(nu * (1 / g.chisquare(nu, M) + 1 / y)))
    p = np.mean(maxi <= K.rinott_h(k, n0))
    assert abs(p - 0.95) < 4.5 * math.sqrt(0.95 * 0.05 / M)


def _zelle(verfahren, lage="stetig", k=5, n0=8, einstellung="n20", b=1, form="tor"):
    return Z.Zelle(einstellung, form, lage, k, verfahren, n0, b)


@pytest.mark.parametrize("zelle", [_zelle("R"), _zelle("R", "ung", 3, 5), _zelle("R", "raster2", 4, 6, "rho09"), _zelle("R", b=3)])
def test_rinott_vektorisiert_gegen_schleife(zelle):
    u, _ = Z.aufgaben(zelle, 4, 5)
    q = Z.baue_quelle(zelle, u, 5)
    delta = L.tor_basis(zelle.einstellung)[3]
    h = K.rinott_h(zelle.k, zelle.n0)
    e = RI.rinott(q, 4, zelle.k, delta, zelle.n0, tie_seed=5)          # mehrere Wiederholungen in einem Stapel
    for m in range(4):
        wahl, N = rinott_naiv(q, m, zelle.k, delta, zelle.n0, h)
        assert e.wahl[m] == wahl and e.N[m].tolist() == N, m


@pytest.mark.parametrize("zelle", [_zelle("KN"), _zelle("KN", "ung", 3, 5), _zelle("KN", "stetig", 10, 10), _zelle("KN", b=4)])
def test_kn_vektorisiert_gegen_schleife(zelle):
    u, _ = Z.aufgaben(zelle, 5, 6)
    q = Z.baue_quelle(zelle, u, 6)
    delta = L.tor_basis(zelle.einstellung)[3]
    e = KN.kn(q, 5, zelle.k, delta, zelle.n0, tie_seed=6, stueck=3)     # zwei Gruppen mit mehreren Wiederholungen
    for m in range(5):
        wahl, N = kn_naiv(q, m, zelle.k, delta, zelle.n0)
        assert e.wahl[m] == wahl and e.N[m].tolist() == N, m


@pytest.mark.parametrize("verfahren", ["R", "KN"])
def test_normalkontrolle_nicht_unter_der_zusage(verfahren):
    z = Z.Zelle("basis", "tor", "ung", 10, verfahren, 10, quelle="normal")
    sd = {"0": 0.958, "1": 1.213}
    kz = Z.kennzahlen(Z.messe(z, 3_000, sd=sd, seed=42), 10)
    assert kz["pcs"] >= 0.95 - 3 * kz["pcs_se"]


@pytest.mark.parametrize("lage", ["ung", "treppe", "weit", "eng", "raster2", "raster5", "stetig"])
def test_pcs_und_pgs_aus_den_wahren_wartezeiten_neu_gezaehlt(lage):
    z = Z.Zelle("n20", "tor", lage, 10, "R", 10)
    u, mu = Z.aufgaben(z, 400, 3)
    delta = L.tor_basis("n20")[3]
    wahl = np.random.default_rng(1).integers(0, 10, 400)
    zl = Z.zaehle(wahl, u, np.ones(400))
    beste = mu.min(axis=1)
    gew = mu[np.arange(400), wahl]
    assert zl["pcs"] == int(np.sum(gew == beste))
    assert zl["pgs"] == int(np.sum(gew - beste < delta * (1 - 1e-9)))
    assert zl["pgs_hoechstens"] == int(np.sum(gew - beste <= delta * (1 + 1e-9)))
    zweit = np.sort(mu, axis=1)[:, 1]
    gueltig = zweit - beste >= delta * (1 - 1e-9)
    assert zl["gueltig"] == int(gueltig.sum()) and zl["pcs_gueltig"] == int(np.sum(gueltig & (gew == beste)))
    if lage in ("ung", "treppe", "raster2", "raster5", "stetig"):
        assert zl["gueltig"] == 400


def _zweipunkt_naiv(n0, h, pa, pb, teilung):
    """Eigene Aufzählung mit math.comb und doppelten Schleifen über alle Stauzahlen."""
    delta = 10 * (pb - pa)

    def pmf(n, p, i):
        return math.comb(n, i) * p ** i * (1 - p) ** (n - i)

    def umfang(m):
        werte = [10] * m + [0] * (n0 - m)
        mw = sum(werte) / n0
        s2 = sum((v - mw) ** 2 for v in werte) / (n0 - 1)
        return max(n0, math.ceil(h * h * s2 / delta ** 2 * (1 - 1e-12)))

    gesamt = 0.0
    for ma in range(n0 + 1):
        for mb in range(n0 + 1):
            w = pmf(n0, pa, ma) * pmf(n0, pb, mb)
            na, nb = umfang(ma), umfang(mb)
            extra_a, extra_b = (na, nb) if teilung else (na - n0, nb - n0)
            basis_a, basis_b = (0, 0) if teilung else (ma, mb)
            p = 0.0
            for i in range(extra_a + 1):
                for j in range(extra_b + 1):
                    links, rechts = (basis_a + i) * nb, (basis_b + j) * na
                    if links < rechts:
                        p += pmf(extra_a, pa, i) * pmf(extra_b, pb, j)
                    elif links == rechts:
                        p += 0.5 * pmf(extra_a, pa, i) * pmf(extra_b, pb, j)
            gesamt += w * p
    return gesamt


@pytest.mark.parametrize("n0,h,pa,pb,teilung", [(3, 2.0, 0.2, 0.4, False), (4, 1.5, 0.3, 0.5, True), (5, 1.2, 0.1, 0.3, False)])
def test_zweipunkt_gegen_eigene_aufzaehlung(n0, h, pa, pb, teilung):
    soll = _zweipunkt_naiv(n0, h, pa, pb, teilung)
    assert ZP.pcs_exakt(n0, h, pa, pb, teilung)[0] == pytest.approx(soll, abs=1e-9)


@pytest.mark.parametrize("teilung", [False, True])
def test_zweipunkt_gegen_simulation_mit_dem_verfahren(teilung):
    import slf_hilfen as H
    n0, pa, pb, M = 10, 0.1, 0.2, 20_000
    h = ZP.rinott_h_zwei(n0)
    q = ZP.ZweipunktQuelle(pa, pb, 8)
    delta = ZP.delta_von(pa, pb)
    if teilung:
        wahl = H.rinott_teilung(q, M, 2, delta, n0, tie_seed=8)[0]
    else:
        wahl = RI.rinott(q, M, 2, delta, n0, h=h, tie_seed=8).wahl
    soll = ZP.pcs_exakt(n0, h, pa, pb, teilung)[0]
    assert abs((wahl == 0).mean() - soll) < 4.5 * math.sqrt(soll * (1 - soll) / M)


def test_schranke_gilt_fuer_jedes_h_und_wird_erreicht():
    for pa, pb, n0 in ((0.1, 0.2, 10), (0.05, 0.1, 10), (0.2, 0.4, 20), (0.3, 0.35, 10)):
        s = ZP.schranke(n0, pa, pb)
        for h in (1.0, ZP.rinott_h_zwei(n0), 5.0, 12.0):
            assert ZP.pcs_exakt(n0, h, pa, pb)[0] <= s + 1e-9
    assert ZP.pcs_exakt(10, 12.0, 0.1, 0.2)[0] == pytest.approx(ZP.schranke(10, 0.1, 0.2), abs=1e-5)


def test_schranke_haengt_nicht_an_delta():
    # dieselben Anteile, anderer Stauwert (also anderes delta): Rinotts Umfänge und die PCS bleiben gleich, weil S² mit delta² skaliert
    h = ZP.rinott_h_zwei(10)
    for wert in (1.0, 10.0, 7.5):
        assert np.array_equal(ZP.umfang_bei_staus(np.arange(11), 10, h, wert * 0.1, wert), ZP.umfang_bei_staus(np.arange(11), 10, h, 1.0))
