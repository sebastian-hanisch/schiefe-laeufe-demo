"""Vergleichsquellen: die Normal-Kontrolle (gleiche Mittel und Streuungen wie die Tor-Läufe) und die konstruierte Form.

Beide liefern Erträge (größer ist besser), wie `slf_mm1.TorQuelle`."""

import numpy as np

import slf_mm1 as T
import slf_rng as R

ZWECK_NORMAL_JE = 1          # derselbe Zweck wie die Normalquelle des Kerns; hier mit Mittel und Streuung je Wiederholung


class NormalJeQuelle:
    """Unabhängige Normalbeobachtungen. mittel_wartezeit und sigma haben die Form (k,) oder (M, k); gegeben werden Wartezeiten,
    zurück kommen Erträge."""

    def __init__(self, mittel_wartezeit, sigma, seed: int, zweck: int = ZWECK_NORMAL_JE):
        mu, sd = np.broadcast_arrays(np.atleast_2d(np.asarray(mittel_wartezeit, dtype=np.float64)),
                                     np.atleast_2d(np.asarray(sigma, dtype=np.float64)))
        self.mu, self.sigma = np.array(mu), np.array(sd)
        self.k = self.mu.shape[1]
        self.seed, self.zweck = int(seed), int(zweck)

    def starts(self, wdh, var):
        return R.strom_start(self.seed, self.zweck, wdh, var)

    def aus_start(self, start, var, j, wdh=None):
        var = np.asarray(var)
        if self.mu.shape[0] == 1:
            mu, sd = self.mu[0][var], self.sigma[0][var]
        else:
            if wdh is None:
                raise ValueError("bei Werten je Wiederholung braucht aus_start die Wiederholung")
            mu, sd = self.mu[np.asarray(wdh), var], self.sigma[np.asarray(wdh), var]
        return T.ertrag(mu + sd * R.normal_bei(start, j))


class KonstruiertQuelle:
    """Konstruierte Form (**keine** Warteschlange für die beste Variante): Die beste (Spalte 0) ist normalverteilt mit ihrem wahren
    Mittel und der Streuung `sigma_beste`; alle anderen sind Tor-Läufe. Eine normale Wartezeit kann hier auch negativ werden."""

    def __init__(self, tor: T.TorQuelle, mittel_beste: float, sigma_beste: float, seed: int, zweck: int = ZWECK_NORMAL_JE):
        self.tor = tor
        self.k = tor.k
        self.mittel_beste, self.sigma_beste = float(mittel_beste), float(sigma_beste)
        self.seed, self.zweck = int(seed), int(zweck)

    def starts(self, wdh, var):
        return self.tor.starts(wdh, var)

    def aus_start(self, start, var, j, wdh=None):
        start, var, j = np.broadcast_arrays(np.asarray(start), np.asarray(var), np.asarray(j))
        aus = np.empty(start.shape)
        beste = var == 0
        if beste.any():
            aus[beste] = T.ertrag(self.mittel_beste + self.sigma_beste * R.normal_bei(start[beste], j[beste]))
        if (~beste).any():
            w = None if wdh is None else np.broadcast_to(np.asarray(wdh), start.shape)[~beste]
            aus[~beste] = self.tor.aus_start(start[~beste], var[~beste], j[~beste], w)
        return aus
