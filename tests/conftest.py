"""Gemeinsame Hilfen: Importpfad, eine Quelle mit festen Beobachtungen (zum Nachrechnen von Hand) und naive Schleifenfassungen."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


class FesteQuelle:
    """Beobachtung j der Variante i ist daten[i][j] (ein Ertrag, gleich in jeder Wiederholung)."""

    def __init__(self, daten):
        laenge = max(len(z) for z in daten)
        self.daten = np.array([list(z) + [np.nan] * (laenge - len(z)) for z in daten], dtype=float)

    def starts(self, wdh, var):
        wdh, var = np.broadcast_arrays(np.asarray(wdh), np.asarray(var))
        return np.zeros(wdh.shape, dtype=np.uint64)

    def aus_start(self, start, var, j, wdh=None):
        start, var, j = np.broadcast_arrays(np.asarray(start), np.asarray(var), np.asarray(j))
        x = self.daten[var, j]
        assert not np.any(np.isnan(x)), "Quelle über ihr Ende hinaus gelesen"
        return x


def beobachtung(quelle, wdh: int, var: int, j: int) -> float:
    """Eine einzelne Beobachtung einer Quelle."""
    start = quelle.starts(np.array(wdh), np.array(var))
    return float(quelle.aus_start(start, np.array(var), np.array(j), np.array(wdh)))


def rinott_naiv(quelle, wdh, k, delta, n0, h):
    """Rinott als Schleife über Beobachtungen: (wahl, Läufe je Variante). Ohne Gleichstände."""
    N, mittel = [], []
    for i in range(k):
        x = [beobachtung(quelle, wdh, i, j) for j in range(n0)]
        m = sum(x) / n0
        s2 = sum((v - m) ** 2 for v in x) / (n0 - 1)
        n = max(n0, math.ceil(h * h * s2 / delta ** 2 * (1 - 1e-12)))
        x += [beobachtung(quelle, wdh, i, j) for j in range(n0, n)]
        N.append(n)
        mittel.append(sum(x) / n)
    return max(range(k), key=lambda i: mittel[i]), N


def kn_naiv(quelle, wdh, k, delta, n0, alpha=0.05):
    """KN als Schleife: (wahl, Läufe je Variante)."""
    eta = 0.5 * ((2 * alpha / (k - 1)) ** (-2 / (n0 - 1)) - 1)
    h2 = 2 * eta * (n0 - 1)
    x = [[beobachtung(quelle, wdh, i, j) for j in range(n0)] for i in range(k)]
    S2 = [[float(np.var(np.subtract(x[i], x[o]), ddof=1)) for o in range(k)] for i in range(k)]
    aktiv, N, r = list(range(k)), [n0] * k, n0
    while True:
        m = {i: sum(x[i][:r]) / r for i in aktiv}
        bleibt = [i for i in aktiv if all(m[i] >= m[o] - max(0.0, delta / (2 * r) * (h2 * S2[i][o] / delta ** 2 - r)) for o in aktiv if o != i)]
        for i in aktiv:
            N[i] = r
        aktiv = bleibt
        if len(aktiv) <= 1:
            return aktiv[0], N
        if all(r >= h2 * S2[i][o] / delta ** 2 for i in aktiv for o in aktiv if o != i):   # alle Grenzen zu: gleichauf, der Zufall wählt
            return aktiv[0], N                                                            # welche, ist offen; bei stetigen Läufen nie
        for i in aktiv:
            x[i].append(beobachtung(quelle, wdh, i, r))
        r += 1


@pytest.fixture
def feste():
    return FesteQuelle
