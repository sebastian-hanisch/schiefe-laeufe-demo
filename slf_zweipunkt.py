"""Zwei Varianten, deren Läufe nur zwei Werte annehmen: Rinott exakt abgezählt (konstruiert, **nicht** das Tor).

Ein Lauf ist 0 (glatt) oder STAU_WERT (Stau). Variante A hat mit Wahrscheinlichkeit p_a einen Stau, B mit p_b > p_a; kleiner ist besser, A ist die
beste, und der Abstand delta = STAU_WERT·(p_b - p_a) ist genau der wahre (ungünstigste Lage). Gerechnet wird über alle Stauzahlen der ersten Stufe
(m_a, m_b); die weiteren Läufe sind binomial, verglichen wird mit ganzen Zahlen (Staus_A·N_B gegen Staus_B·N_A), Gleichstand zählt halb."""

import numpy as np

import slf_constants as C
import slf_konstanten as K
import slf_rinott as RI
import slf_rng as R

VERNACHLAESSIGT = 1e-14          # Paare (m_a, m_b) mit kleinerer Wahrscheinlichkeit werden ausgelassen (Summe weit unter 1e-9)
ZWECK_ZWEIPUNKT = 31


def rinott_h_zwei(n0: int, alpha: float = C.ALPHA) -> float:
    return K.rinott_h(2, n0, 1.0 - alpha)


def delta_von(p_a: float, p_b: float, wert: float = C.STAU_WERT) -> float:
    return wert * (p_b - p_a)


def umfang_bei_staus(m, n0: int, h: float, delta: float, wert: float = C.STAU_WERT):
    """Rinotts Umfang, wenn die erste Stufe m Staus unter n0 Läufen sieht: S² = wert²·m·(n0-m)/(n0·(n0-1))."""
    m = np.asarray(m, dtype=np.float64)
    s2 = wert ** 2 * m * (n0 - m) / (n0 * (n0 - 1))
    return RI.umfang(s2, h, delta, n0)


_LOGFAK = np.zeros(1)


def _log_fakultaet(n: int) -> np.ndarray:
    global _LOGFAK
    if _LOGFAK.size <= n:
        neu = max(n + 1, 2 * _LOGFAK.size)
        _LOGFAK = np.concatenate(([0.0], np.cumsum(np.log(np.arange(1, neu, dtype=np.float64)))))
    return _LOGFAK


def binom_vektor(n: int, p: float) -> np.ndarray:
    """Wahrscheinlichkeiten P(X = 0..n) für X ~ Bin(n, p)."""
    lf = _log_fakultaet(n)
    k = np.arange(n + 1)
    return np.exp(lf[n] - lf[k] - lf[n - k] + k * np.log(p) + (n - k) * np.log1p(-p))


def p_a_gewinnt(a0: int, pa: np.ndarray, n_a: int, b0: int, pb: np.ndarray, n_b: int) -> float:
    """P(Mittel A < Mittel B) + halbe Wahrscheinlichkeit des Gleichstands. Staus von A: a0 + Index in pa (aus n_a Läufen), B ebenso."""
    za = (a0 + np.arange(pa.size, dtype=np.int64)) * n_b
    zb = (b0 + np.arange(pb.size, dtype=np.int64)) * n_a
    kum = np.concatenate(([0.0], np.cumsum(pb)))
    links = np.searchsorted(zb, za, side="left")
    rechts = np.searchsorted(zb, za, side="right")
    return float(pa @ ((1.0 - kum[rechts]) + 0.5 * (kum[rechts] - kum[links])))


def pcs_exakt(n0: int, h: float, p_a: float, p_b: float, teilung: bool = False) -> tuple[float, float]:
    """(PCS, erwartete Läufe je Variante) von Rinott, exakt. teilung=True: Die Wahl nutzt N neue Läufe, die erste Stufe bestimmt nur N."""
    delta = delta_von(p_a, p_b)
    w_a, w_b = binom_vektor(n0, p_a), binom_vektor(n0, p_b)
    n_von = umfang_bei_staus(np.arange(n0 + 1), n0, h, delta)
    merk: dict = {}

    def vektor(n, p):
        if (n, p) not in merk:
            merk[n, p] = binom_vektor(n, p)
        return merk[n, p]

    pcs = laeufe = 0.0
    for m_a in range(n0 + 1):
        n_a = int(n_von[m_a])
        for m_b in range(n0 + 1):
            w = w_a[m_a] * w_b[m_b]
            if w < VERNACHLAESSIGT:
                continue
            n_b = int(n_von[m_b])
            if teilung:
                p = p_a_gewinnt(0, vektor(n_a, p_a), n_a, 0, vektor(n_b, p_b), n_b)
                laeufe += w * (2 * n0 + n_a + n_b)
            else:
                p = p_a_gewinnt(m_a, vektor(n_a - n0, p_a), n_a, m_b, vektor(n_b - n0, p_b), n_b)
                laeufe += w * (n_a + n_b)
            pcs += w * p
    return float(pcs), float(laeufe / 2.0)


def schranke(n0: int, p_a: float, p_b: float) -> float:
    """Obere Schranke der PCS ohne Stichprobenteilung, gültig für jedes h und jedes delta: Sieht B in der ersten Stufe keinen Stau (S² = 0),
    bekommt B keinen weiteren Lauf und behält das Mittel 0. Gleichauf ist A nur, wenn A selbst keinen Stau sieht (dann entscheidet der Münzwurf)."""
    return float(1.0 - (1.0 - p_b) ** n0 * (1.0 - (1.0 - p_a) ** n0 / 2.0))


def pcs_fest(n: int, p_a: float, p_b: float) -> float:
    """PCS bei n Läufen je Variante, ohne Zusage."""
    return p_a_gewinnt(0, binom_vektor(n, p_a), n, 0, binom_vektor(n, p_b), n)


def handtabelle(n0: int, h: float, p_a: float, p_b: float, zeilen: int = 4) -> list[dict]:
    """Die ersten Zeilen: Staus in der ersten Stufe, Wahrscheinlichkeit bei A und B, Läufe insgesamt."""
    delta = delta_von(p_a, p_b)
    w_a, w_b = binom_vektor(n0, p_a), binom_vektor(n0, p_b)
    n = umfang_bei_staus(np.arange(zeilen), n0, h, delta)
    return [{"staus": m, "p_a": float(w_a[m]), "p_b": float(w_b[m]), "laeufe": int(n[m])} for m in range(zeilen)]


class ZweipunktQuelle:
    """Beobachtungsquelle für die Verfahren: Erträge 0 oder -STAU_WERT (Variante 0 = A, Variante 1 = B)."""

    def __init__(self, p_a: float, p_b: float, seed: int, zweck: int = ZWECK_ZWEIPUNKT):
        self.p = np.array([p_a, p_b])
        self.k, self.seed, self.zweck = 2, int(seed), int(zweck)

    def starts(self, wdh, var):
        return R.strom_start(self.seed, self.zweck, wdh, var)

    def aus_start(self, start, var, j, wdh=None):
        stau = R.uniform_bei(start, j) < self.p[np.asarray(var)]
        return -float(C.STAU_WERT) * stau
