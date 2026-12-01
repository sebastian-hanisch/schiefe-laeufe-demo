"""Eigenschaften, die für die Verfahren gelten müssen, ohne das richtige Ergebnis zu kennen; dazu Randfälle und der Zweig-Test."""

import numpy as np
import pytest

import slf_hilfen as H
import slf_kn as KN
import slf_lagen as L
import slf_quellen as Q
import slf_rinott as RI
import slf_zellen as Z


def _zelle(**kw):
    basis = dict(einstellung="n20", form="tor", lage="stetig", k=6, verfahren="R", n0=10, b=1)
    basis.update(kw)
    return Z.Zelle(**basis)


def _quelle_und_delta(z, M=40, seed=11):
    u, _ = Z.aufgaben(z, M, seed)
    return Z.baue_quelle(z, u, seed), L.tor_basis(z.einstellung)[3]


def test_block_eins_ist_das_grundverfahren():
    z = _zelle()
    q, delta = _quelle_und_delta(z)
    a = RI.rinott(q, 40, 6, delta, 10)
    b = RI.rinott(H.BlockQuelle(q, 1), 40, 6, delta, 10)
    assert np.array_equal(a.wahl, b.wahl) and np.array_equal(a.N, b.N)


class _Skaliert:
    def __init__(self, q, c):
        self.q, self.c = q, c

    def starts(self, wdh, var):
        return self.q.starts(wdh, var)

    def aus_start(self, start, var, j, wdh=None):
        return self.c * self.q.aus_start(start, var, j, wdh)


@pytest.mark.parametrize("verfahren", ["R", "KN"])
def test_skalieren_aller_werte_samt_delta_aendert_die_wahl_nicht(verfahren):
    z = _zelle(verfahren=verfahren)
    q, delta = _quelle_und_delta(z)
    f = RI.rinott if verfahren == "R" else KN.kn
    a = f(q, 40, 6, delta, 10)
    b = f(_Skaliert(q, 8.0), 40, 6, 8.0 * delta, 10)
    assert np.array_equal(a.wahl, b.wahl) and np.array_equal(a.N, b.N)


class _Umnummeriert:
    """Variante i dieser Quelle ist Variante perm[i] der Grundquelle (mit ihren Läufen)."""

    def __init__(self, q, perm):
        self.q, self.perm = q, np.asarray(perm)

    def starts(self, wdh, var):
        return self.q.starts(wdh, self.perm[np.asarray(var)])

    def aus_start(self, start, var, j, wdh=None):
        return self.q.aus_start(start, self.perm[np.asarray(var)], j, wdh)


@pytest.mark.parametrize("verfahren", ["R", "KN"])
def test_umnummerieren_der_varianten(verfahren):
    z = _zelle(verfahren=verfahren)
    q, delta = _quelle_und_delta(z)
    perm = [3, 0, 5, 1, 2, 4]
    f = RI.rinott if verfahren == "R" else KN.kn
    a = f(q, 40, 6, delta, 10)
    b = f(_Umnummeriert(q, perm), 40, 6, delta, 10)
    assert np.array_equal(np.array(perm)[b.wahl], a.wahl)
    assert np.array_equal(b.N, a.N[:, perm])


def test_gleichstaende_werden_zufaellig_gebrochen(feste):
    q = feste([[1.0] * 200, [1.0] * 200])
    wahl = RI.rinott(q, 400, 2, 1.0, 5, tie_seed=3).wahl
    assert 120 < (wahl == 0).sum() < 280


@pytest.mark.parametrize("verfahren", ["R", "KN"])
def test_gleicher_seed_gleiches_ergebnis_in_jeder_portionierung(verfahren):
    z = _zelle(verfahren=verfahren)
    a = Z.messe(z, 60, seed=9)
    b = Z.messe(z, 60, seed=9)
    teile = None
    for von in range(0, 60, 25):
        teile = Z.addiere(teile, Z.messe(z, 60, wdh0=von, m=min(25, 60 - von), seed=9))
    assert a == b == teile


def test_mess_seeds_sind_verschieden_je_gruppe_und_gleich_je_verfahren():
    a = _zelle(verfahren="R")
    assert Z.mess_seed(a) == Z.mess_seed(a._replace(verfahren="KN", n0=160, b=10, quelle="normal"))
    andere = [a._replace(einstellung="basis"), a._replace(lage="ung"), a._replace(k=10), a._replace(satz=1), a._replace(form="konstruiert")]
    assert len({Z.mess_seed(z) for z in andere + [a]}) == 6


@pytest.mark.parametrize("b", [1, 5, 10])
def test_kurzes_vorauslesen_und_gruppen_aendern_bei_kn_nichts(b):
    z = _zelle(verfahren="KN", lage="ung", k=10, einstellung="n20", b=b)
    u, _ = Z.aufgaben(z, 12, 31)
    q = Z.baue_quelle(z, u, 31)
    delta = L.tor_basis("n20")[3]
    voll = KN.kn(q, 12, 10, delta, 10, tie_seed=31)                       # Standard: 64 im Voraus, eine Gruppe
    kurz_ = Z._kn_mit_kurzem_vorauslesen(z, q, 12, delta, 0, 31)
    assert np.array_equal(voll.wahl, kurz_.wahl) and np.array_equal(voll.N, kurz_.N)
    ohne = KN.kn(q, 12, 10, delta, 10, tie_seed=31, stueck=5, vorauslesen=5)
    assert np.array_equal(voll.wahl, ohne.wahl) and np.array_equal(voll.N, ohne.N)


@pytest.mark.parametrize("b,breite", [(1, 64), (5, 12), (10, 6), (20, 6)])
def test_vorauslesen_geht_als_parameter_an_kn_und_das_modul_bleibt_unveraendert(b, breite):
    """Das Modul von KN gehört allen Sitzungen der App gemeinsam: Während eines Laufs darf niemand darin einen Wert umstellen."""
    z = _zelle(verfahren="KN", lage="ung", k=3, einstellung="n20", b=b)
    u, _ = Z.aufgaben(z, 2, 31)
    q = Z.baue_quelle(z, u, 31)
    gesehen, breiten = [], []

    class Beobachtet:
        def starts(self, wdh, var):
            return q.starts(wdh, var)

        def aus_start(self, start, var, j, wdh=None):
            gesehen.append(KN.PUFFER)
            breiten.append(np.shape(j)[-1])
            return q.aus_start(start, var, j, wdh)

    Z._kn_mit_kurzem_vorauslesen(z, Beobachtet(), 2, L.tor_basis("n20")[3], 0, 31)
    assert set(gesehen) == {64}
    assert breiten[0] == 10 and max(breiten[1:]) == breite                # erste Stufe (n0 = 10), dann die Blöcke


# --- Randfälle -----------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("verfahren", ["R", "KN"])
def test_k_zwei_und_n0_zwei(verfahren):
    z = _zelle(lage="ung", k=2, verfahren=verfahren, n0=2)
    kz = Z.kennzahlen(Z.messe(z, 50, seed=1), 2)
    assert 0 <= kz["pcs"] <= 1 and kz["laeufe_je_variante"] >= 2


def test_alle_ersten_stufen_gleich(feste):
    # lauter gleiche Beobachtungen: S² = 0, also N = n0 bei Rinott; bei KN ist die Grenze W = 0 und alle liegen gleichauf: Ende nach der ersten Stufe,
    # der Zufall entscheidet (kein Abbruch)
    q = feste([[0.0] * 200, [0.0] * 200, [0.0] * 200])
    e = RI.rinott(q, 1, 3, 0.5, 10)
    assert e.N[0].tolist() == [10, 10, 10] and (e.s2 == 0).all()
    k = KN.kn(q, 1, 3, 0.5, 10, max_r=40)
    assert k.N[0].tolist() == [10, 10, 10] and not k.abgeschnitten[0]


def test_verschiedene_gleiche_erste_stufen_ohne_streuung(feste):
    # S² = 0 bei beiden, verschiedene Mittel: KN streicht die schlechtere sofort (W = 0)
    k = KN.kn(feste([[1.0] * 200, [0.0] * 200]), 1, 2, 0.5, 10)
    assert k.wahl[0] == 0 and k.N[0].tolist() == [10, 10]


# --- Zweig-Test: jede Variante weicht auf mindestens einer Instanz ab ----------------------------------------------------------------------------
def test_zweige_wirken():
    z = _zelle(lage="ung", k=10, einstellung="basis")
    u, _ = Z.aufgaben(z, 60, 21)
    q = Z.baue_quelle(z, u, 21)
    delta = L.tor_basis("basis")[3]
    r = RI.rinott(q, 60, 10, delta, 10)
    k = KN.kn(q, 60, 10, delta, 10)
    block = RI.rinott(H.BlockQuelle(q, 10), 60, 10, delta, 10)
    teil_wahl = H.rinott_teilung(q, 60, 10, delta, 10)[0]
    assert not np.array_equal(r.wahl, k.wahl)
    assert not np.array_equal(r.wahl, block.wahl)
    assert not np.array_equal(r.wahl, teil_wahl)
    assert not np.array_equal(r.N, k.N)


def test_normal_und_konstruiert_unterscheiden_sich_vom_tor():
    sd = {"0": 0.9, "1": 1.05}
    z = _zelle(lage="ung", k=5)
    tor = Z.messe(z, 200, seed=4)
    normal = Z.messe(z._replace(quelle="normal"), 200, sd=sd, seed=4)
    konstr = Z.messe(z._replace(form="konstruiert"), 200, sd=sd, seed=4)
    assert tor != normal and tor != konstr


def test_konstruierte_form_beste_ist_normal_die_anderen_tor():
    sd = {"0": 0.9, "1": 1.0}
    z = _zelle(lage="ung", k=3, form="konstruiert")
    u, mu = Z.aufgaben(z, 1, 2)
    q = Z.baue_quelle(z, u, 2, sd)
    x = Q.block(q, np.array([0]), 3, 0, 20_000)[0]
    assert (-x[0]).mean() == pytest.approx(mu[0, 0], abs=0.01) and (-x[0]).std() == pytest.approx(0.25, rel=0.03)
    tor = Z.baue_quelle(_zelle(lage="ung", k=3), u, 2)
    assert np.array_equal(x[1:], Q.block(tor, np.array([0]), 3, 0, 20_000)[0][1:])


def test_normalquelle_je_wiederholung():
    z = _zelle(lage="stetig", k=4, quelle="normal")
    sd = {f"{x:g}": 1.0 + x for x in (0.0, 1.0, 2.0)}
    u, mu = Z.aufgaben(z, 3, 8)
    q = Z.baue_quelle(z, u, 8, sd)
    x = Q.block(q, np.arange(3), 4, 0, 40_000)
    assert (-x).mean(axis=2) == pytest.approx(mu, abs=0.05)
    assert x.std(axis=2) == pytest.approx(Z.sd_bei(sd, u), rel=0.03)
    with pytest.raises(ValueError):
        Z.sd_bei(sd, np.array([3.0]))
    with pytest.raises(ValueError):
        Z.baue_quelle(z, u, 8, None)
