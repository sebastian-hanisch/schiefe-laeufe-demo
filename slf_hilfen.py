"""Die Hilfen und die zwei Vergleiche der Falle. Alle Verfahren maximieren Erträge (Beobachtungen aus einer Quelle, siehe slf_quellen).

* `BlockQuelle` (Blockmittel, englisch batching): Beobachtung j ist das Mittel aus den Läufen j·b bis j·b+b-1 derselben Variante.
  Jedes Verfahren läuft unverändert darauf; ein "Lauf" des Verfahrens kostet dann b rohe Läufe (`rohe_laeufe`).
* `rinott_teilung` (Stichprobenteilung): Die erste Stufe bestimmt nur den Umfang N_i; gewählt wird mit N_i **neuen** Läufen.
  Das kostet je Variante n0 + N_i rohe Läufe. Rinotts Zusage ist für diese Abwandlung hier nicht bewiesen.
* `fester_umfang`: jede Variante gleich viele Läufe, größtes Mittel. Ohne Zusage; die passende Zahl kennt man vorher nicht."""

import numpy as np

import slf_konstanten as K
import slf_quellen as Q
import slf_rinott as RI

STUECK_ROH = 1_000_000


class BlockQuelle:
    """Mittel aus b aufeinanderfolgenden Beobachtungen der Grundquelle; die Teilströme sind die der Grundquelle."""

    def __init__(self, grund, b: int):
        if b < 1:
            raise ValueError("b muss mindestens 1 sein")
        self.grund, self.b = grund, int(b)

    def starts(self, wdh, var):
        return self.grund.starts(wdh, var)

    def aus_start(self, start, var, j, wdh=None):
        if self.b == 1:
            return self.grund.aus_start(start, var, j, wdh)
        start, var, j = np.broadcast_arrays(np.asarray(start), np.asarray(var), np.asarray(j))
        form = start.shape
        start, var, j = start.ravel(), var.ravel(), j.ravel()
        w = None if wdh is None else np.broadcast_to(np.asarray(wdh), form).ravel()
        aus = np.empty(start.size)
        schritt = max(1, STUECK_ROH // self.b)                 # höchstens so viele rohe Läufe gleichzeitig (Speicher)
        for a in range(0, start.size, schritt):
            s = slice(a, a + schritt)
            roh = j[s][:, None] * self.b + np.arange(self.b)
            aus[s] = self.grund.aus_start(start[s][:, None], var[s][:, None], roh, None if w is None else w[s][:, None]).mean(axis=-1)
        return aus.reshape(form)


def rohe_laeufe(beobachtungen, b: int):
    """Rohe Läufe zu einer Zahl von Beobachtungen aus Blöcken der Länge b."""
    return np.asarray(beobachtungen) * b


def rinott_teilung(quelle, M: int, k: int, delta: float, n0: int, alpha: float = 0.05, wdh0: int = 0, tie_seed: int = 0):
    """Rinott mit Stichprobenteilung. Gibt (wahl (M,), N (M, k) = Läufe der zweiten Stichprobe, Läufe je Wiederholung samt erster Stufe)."""
    h = K.rinott_h(k, n0, 1.0 - alpha)
    wahl = np.empty(M, dtype=np.int64)
    N = np.empty((M, k), dtype=np.int64)
    for teil in RI._stuecke(M, k, n0):
        wdh = wdh0 + np.arange(teil.start, teil.stop, dtype=np.int64)
        _, s2 = RI.kennwerte(Q.block(quelle, wdh, k, 0, n0))
        Nm = RI.umfang(s2, h, delta, n0)
        W = np.repeat(wdh, k)
        V = np.tile(np.arange(k, dtype=np.int64), wdh.size)
        neu = Q.summen(quelle, W, V, n0, n0 + Nm.ravel()).reshape(wdh.size, k)       # Beobachtungen n0 .. n0+N-1: nicht die erste Stufe
        wahl[teil] = RI.waehle(neu / Nm, RI.gleichstand_zahlen(tie_seed, wdh, k))
        N[teil] = Nm
    return wahl, N, N.sum(axis=1) + n0 * k


def fester_umfang(quelle, M: int, k: int, n: int, wdh0: int = 0, tie_seed: int = 0):
    """Jede Variante n Beobachtungen, gewählt wird das größte Mittel. Gibt (wahl, Läufe je Wiederholung)."""
    if n < 1:
        raise ValueError("n muss mindestens 1 sein")
    wdh = wdh0 + np.arange(M, dtype=np.int64)
    W = np.repeat(wdh, k)
    V = np.tile(np.arange(k, dtype=np.int64), M)
    mittel = Q.summen(quelle, W, V, 0, n).reshape(M, k) / n
    wahl = np.empty(M, dtype=np.int64)
    for a in range(0, M, 20_000):
        s = slice(a, min(a + 20_000, M))
        wahl[s] = RI.waehle(mittel[s], RI.gleichstand_zahlen(tie_seed, wdh[s], k))
    return wahl, np.full(M, n * k)
