"""Lagen: wie weit die anderen Varianten hinter der besten liegen, in Vielfachen von delta ("Überschuss").

Spalte 0 ist immer die beste (Überschuss 0). Jede Funktion gibt eine Matrix (M, k) zurück. Zufällige Lagen ziehen je Wiederholung neue
Überschüsse; sie hängen an (Seed, Wiederholung) und nicht am Verfahren, sodass Verfahren auf denselben Aufgaben verglichen werden."""

from functools import lru_cache

import numpy as np

import slf_constants as C
import slf_mm1 as T
import slf_rng as R

ZWECK_LAGE = 21
STETIG_PUNKTE = 33           # Stützstellen der Tabelle Überschuss -> Auslastung für die stufenlose Lage


def lage_ung(M: int, k: int) -> np.ndarray:
    """Ungünstigste Lage (least favorable configuration): alle anderen genau delta zurück."""
    e = np.ones((M, k))
    e[:, 0] = 0.0
    return e


def lage_treppe(M: int, k: int) -> np.ndarray:
    """Treppe: delta, 2 delta, ..., (k-1) delta."""
    return np.tile(np.arange(k, dtype=np.float64), (M, 1))


def _ziehen(seed: int, schluessel, M: int, k: int):
    start = R.strom_start(seed, ZWECK_LAGE, *schluessel, np.arange(M, dtype=np.int64)[:, None])
    return np.broadcast_to(start, (M, 1)), np.arange(k - 1, dtype=np.int64)[None, :]


def lage_stetig(M: int, k: int, seed: int, schluessel=(), lo: float = 1.0, hi: float = 2.0) -> np.ndarray:
    """Jeder Gegner gleichverteilt (stufenlos) in [lo, hi] delta zurück."""
    start, j = _ziehen(seed, schluessel, M, k)
    e = np.zeros((M, k))
    e[:, 1:] = lo + (hi - lo) * R.uniform_bei(start, j)
    return e


def lage_raster(M: int, k: int, seed: int, schluessel=(), zaehler=(8, 16)) -> np.ndarray:
    """Jeder Gegner gleichverteilt auf dem Raster {lo/8, ..., hi/8} delta (mit Punktmasse auf jedem Rasterwert)."""
    lo, hi = zaehler
    start, j = _ziehen(seed, schluessel, M, k)
    e = np.zeros((M, k))
    e[:, 1:] = (lo + R.ganzzahl_bei(start, j, hi - lo + 1)) / 8.0
    return e


def ziehe_lage(lage: str, M: int, k: int, seed: int, schluessel=()) -> np.ndarray:
    if lage == "ung":
        return lage_ung(M, k)
    if lage == "treppe":
        return lage_treppe(M, k)
    if lage == "stetig":
        return lage_stetig(M, k, seed, schluessel)
    if lage in C.RASTER:
        return lage_raster(M, k, seed, schluessel, C.RASTER[lage])
    raise ValueError(f"unbekannte Lage {lage!r}")


def zusage_gueltig(ueberschuss) -> np.ndarray:
    """Je Aufgabe: liegt die beste mindestens delta vorn (alle anderen mindestens 1 delta zurück)? Nur dann ist die PCS zugesagt."""
    e = np.asarray(ueberschuss, dtype=np.float64)
    return e[:, 1:].min(axis=1) >= 1.0 - 1e-9


# --- Überschuss -> wahre Wartezeit -> Auslastung --------------------------------------------------------------------------------------------
@lru_cache(maxsize=16)
def tor_basis(einstellung: str):
    """(N, Auslastung der besten, wahre Wartezeit der besten, delta)."""
    N, rho, gap = C.EINSTELLUNGEN[einstellung]
    e = T.mittlere_wartezeit(rho, N)
    return N, rho, e, gap * e


@lru_cache(maxsize=1024)
def rho_zu_ueberschuss(einstellung: str, x: float) -> float:
    """Auslastung, deren wahre Wartezeit x·delta über der besten liegt (exakt per Bisektion)."""
    N, rho, e, delta = tor_basis(einstellung)
    if x == 0:
        return rho
    return T.rho_zu_mittel(e + x * delta, N, lo=rho)


@lru_cache(maxsize=16)
def _tabelle_stetig(einstellung: str):
    x = np.linspace(1.0, 2.0, STETIG_PUNKTE)
    return x, np.array([rho_zu_ueberschuss(einstellung, float(v)) for v in x])


def auslastungen(einstellung: str, ueberschuss) -> np.ndarray:
    """Auslastung je Eintrag der Überschussmatrix. Stufenlose Werte werden in [1, 2] linear aus einer Tabelle exakter Werte gelesen
    (die wahre Wartezeit zur gelesenen Auslastung weicht um weniger als 1e-5 relativ vom Ziel ab), alle anderen exakt gerechnet."""
    e = np.asarray(ueberschuss, dtype=np.float64)
    werte = np.unique(e)
    if werte.size <= 64:
        lut = np.array([rho_zu_ueberschuss(einstellung, float(v)) for v in werte])
        return lut[np.searchsorted(werte, e)]
    x, r = _tabelle_stetig(einstellung)
    aus = np.interp(e, x, r)
    aus[e == 0] = rho_zu_ueberschuss(einstellung, 0.0)
    ausserhalb = (e != 0) & ((e < 1.0) | (e > 2.0))
    if ausserhalb.any():
        raise ValueError("stufenlose Überschüsse sind nur zwischen 1 und 2 delta vorgesehen")
    return aus


def wahre_wartezeiten(einstellung: str, ueberschuss) -> np.ndarray:
    """Wahre mittlere Wartezeit je Variante: beste + Überschuss·delta (so sind die Auslastungen definiert)."""
    _, _, e, delta = tor_basis(einstellung)
    return e + np.asarray(ueberschuss, dtype=np.float64) * delta
