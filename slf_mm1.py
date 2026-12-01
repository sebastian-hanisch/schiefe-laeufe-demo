"""Das einzelne Tor als M/M/1-Warteschlange: exakte Wahrheit und vektorisierte Simulation (Original; Kopien nur mit Kopier-Test).

Modell: Ankunftsrate 1, eine Abfertigung mit exponentieller Dauer vom Mittel rho (gleich der Auslastung), Bedienung in Ankunftsreihenfolge,
leeres Tor zu Beginn. Ein **Lauf** sind die ersten N Lkw. Gemessen wird je Lkw die Wartezeit **vor** Beginn seiner Abfertigung.

Wahrheit (exakt, ohne Zufall): `systemverteilung(rho, N)` rechnet Lkw für Lkw die Verteilung der Zahl L der Lkw, die ein ankommender Lkw
vorfindet. Wer L Lkw vorfindet, wartet die Summe von L exponentiellen Dauern mit Mittel rho (die laufende Abfertigung ist gedächtnislos).
Daraus folgen die mittlere Wartezeit (`mittlere_wartezeit`) und der Anteil der Lkw, die länger als tau warten (`anteil_laenger`).

Simulation: Lindley-Rekursion W(n+1) = max(0, W(n) + D(n)) mit D(n) = S(n) - A(n+1), Abfertigungsdauer S minus Zwischenankunftszeit A.
D ist der Unterschied zweier unabhängiger Exponentialzahlen und lässt sich mit **einer** Gleichverteilung u erzeugen (`differenzen`):
mit p = rho/(1+rho) ist D = -rho·ln(u/p) für u < p, sonst D = ln((1-u)/(1-p)). Je SplitMix64-Ausgabe (64 Bit) gibt es zwei Lkw:
zuerst aus den oberen, dann aus den unteren 32 Bit, davon jeweils die oberen 23 Bit, u = (bits + 0,5)·2^-23 (exakt in float32).
Dadurch ist ein einzelnes D auf rund 16,6 Mittelwerte begrenzt; das ist weit jenseits aller hier gezeigten Werte.
Die Rechnung läuft in float32 mit numpy-Logarithmus; die letzten Binärstellen können zwischen Rechnern abweichen (Tests mit Toleranz).

Für gemeinsame Zufallszahlen mit getrennten Strömen für Ankünfte und Abfertigungen ist diese Simulation **nicht** geeignet (beide stecken
in einer Zahl).

Lauf j eines Teilstroms hat den Startzustand `strom_start(start, j)`; er hängt nur an (start, j), nicht an rho. `TorQuelle` liefert den
Verfahren die **Erträge** -mittlere Wartezeit (größer ist besser); gedreht wird nur in `ertrag`."""

import numpy as np

import slf_rng as R

ZWECK_TOR = 11
BLOCK = 32_768            # Läufe je Rechenblock der Simulation (Speicher und Cache)

_G = np.uint64(0x9E3779B97F4A7C15)
_A = np.uint64(0xBF58476D1CE4E5B9)
_B = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31 = (np.uint64(v) for v in (30, 27, 31))
_S9 = np.uint32(9)


# --- Wahrheit ------------------------------------------------------------------------------------------------------------------------------
def systemverteilung(rho: float, N: int) -> np.ndarray:
    """g[L] = Anteil (Erwartungswert) der ersten N Lkw, die L Lkw im System vorfinden; Form (N,), Summe 1.

    Nach einer Ankunft sind m = L+1 Lkw da. Bis zur nächsten Ankunft ist jedes Ereignis mit Wahrscheinlichkeit p = 1/(1+rho) ein Abgang:
    mit Wahrscheinlichkeit p^i·(1-p) gehen i < m Lkw ab, mit p^m alle."""
    if rho <= 0 or N < 1:
        raise ValueError("verlangt rho > 0 und N >= 1")
    p = 1.0 / (1.0 + rho)
    q = 1.0 - p
    v = [1.0]
    summe = [0.0] * N
    for n in range(N):
        for L, w in enumerate(v):
            summe[L] += w
        if n == N - 1:
            break
        neu = [0.0] * (len(v) + 1)
        # rest[j] = Summe über m >= j von v[m-1]·p^(m-j): rückwärts in einem Durchlauf
        rest = 0.0
        for j in range(len(v), 0, -1):
            rest = v[j - 1] + p * rest
            neu[j] = q * rest
        neu[0] = p * rest
        v = neu
    return np.array(summe) / N


def mittlere_wartezeit(rho: float, N: int) -> float:
    """E[mittlere Wartezeit der ersten N Lkw ab leerem Tor]: wer L Lkw vorfindet, wartet im Mittel L·rho."""
    g = systemverteilung(rho, N)
    return float(rho * (g @ np.arange(g.size)))


def anteil_laenger(rho: float, N: int, tau: float) -> float:
    """E[Anteil der ersten N Lkw, die länger als tau warten]: P(Summe von L Exponentialzahlen > tau) = P(Poisson(tau/rho) < L)."""
    g = systemverteilung(rho, N)
    lt = tau / rho
    glied, kum, aus = np.exp(-lt), 0.0, 0.0
    for L in range(g.size):
        aus += g[L] * kum                    # kum = P(Poisson(lt) < L)
        kum += glied
        glied *= lt / (L + 1)
    return float(aus)


def rho_zu_mittel(ziel: float, N: int, lo: float = 0.05, hi: float = 1.0, tol: float = 1e-12) -> float:
    """Auslastung rho mit mittlere_wartezeit(rho, N) = ziel (Bisektion; die Wartezeit wächst mit rho)."""
    if not ziel > mittlere_wartezeit(lo, N):
        raise ValueError("Ziel liegt unter dem kleinsten rho")
    while mittlere_wartezeit(hi, N) < ziel:
        hi *= 1.5
        if hi > 100:
            raise ValueError("Ziel nicht erreichbar")
    while hi - lo > tol * hi:
        mitte = (lo + hi) / 2.0
        lo, hi = (mitte, hi) if mittlere_wartezeit(mitte, N) < ziel else (lo, mitte)
    return (lo + hi) / 2.0


# --- Simulation ----------------------------------------------------------------------------------------------------------------------------
def differenzen(u, rho):
    """D = Abfertigungsdauer minus Zwischenankunftszeit aus einer Gleichverteilung u in (0, 1) (Umkehrverfahren)."""
    u = np.asarray(u, dtype=np.float64)
    rho = np.asarray(rho, dtype=np.float64)
    p = rho / (1.0 + rho)
    oben = u < p
    v = np.where(oben, u / p, (1.0 - u) / (1.0 - p))
    return np.log(v) * np.where(oben, -rho, 1.0)


def lindley(zwischenankunft, dienst) -> np.ndarray:
    """Wartezeiten aus gegebenen Zeiten, letzte Achse = Lkw: W(1) = 0, W(n) = max(0, W(n-1) + dienst(n-1) - zwischenankunft(n)).

    `zwischenankunft[..., n]` ist der Abstand zum vorigen Lkw (der erste Wert wird nicht benutzt)."""
    a = np.asarray(zwischenankunft, dtype=np.float64)
    s = np.asarray(dienst, dtype=np.float64)
    w = np.zeros(np.broadcast_shapes(a.shape, s.shape))
    for n in range(1, w.shape[-1]):
        w[..., n] = np.maximum(w[..., n - 1] + s[..., n - 1] - a[..., n], 0.0)
    return w


def _simuliere_block(zustand: np.ndarray, rho: np.ndarray, N: int, tau):
    """Ein Block Läufe: zustand = uint64-Startzustände (wird verbraucht), rho = float32 je Lauf. Gibt (Mittel, Anteil oder None)."""
    m = zustand.size
    eins = np.float32(1.0)
    halb, schritt = np.float32(2.0 ** -24), np.float32(2.0 ** -23)
    p = rho / (eins + rho)
    c1 = eins / p
    c2 = eins / (eins - p)
    minus_rho = -rho
    w = np.zeros(m, np.float32)
    summe = np.zeros(m, np.float32)
    ueber = None if tau is None else np.zeros(m, np.int32)
    z = np.empty(m, np.uint64)
    tmp = np.empty(m, np.uint64)
    u = np.empty(m, np.float32)
    v = np.empty(m, np.float32)
    rest = N - 1
    while rest > 0:
        with np.errstate(over="ignore"):
            zustand += _G
            np.right_shift(zustand, _S30, out=z)
            z ^= zustand
            z *= _A
            np.right_shift(z, _S27, out=tmp)
            z ^= tmp
            z *= _B
            np.right_shift(z, _S31, out=tmp)
            z ^= tmp
        halbe = z.view(np.uint32)             # little-endian: [2i] untere, [2i+1] obere 32 Bit
        for teil in (1, 0):
            if rest == 0:
                break
            np.copyto(u, halbe[teil::2] >> _S9, casting="unsafe")
            u *= schritt
            u += halb
            oben = u < p
            np.subtract(eins, u, out=v)
            v *= c2
            v = np.where(oben, u * c1, v)
            np.log(v, out=v)
            v *= np.where(oben, minus_rho, eins)
            w += v
            np.maximum(w, np.float32(0.0), out=w)
            summe += w
            if ueber is not None:
                ueber += w > np.float32(tau)
            rest -= 1
    mittel = summe.astype(np.float64) / N
    return mittel, (None if ueber is None else ueber.astype(np.float64) / N)


def laeufe(start, j, rho, N: int, tau=None):
    """Läufe j der Teilströme `start` mit Auslastung rho (alles wird gebroadcastet).

    Gibt die mittleren Wartezeiten zurück, mit tau zusätzlich je Lauf den Anteil der N Lkw, die länger als tau warten."""
    start, j, rho = np.broadcast_arrays(np.asarray(start, dtype=np.uint64), np.asarray(j), np.asarray(rho, dtype=np.float32))
    form = start.shape
    start, j, rho = start.ravel(), j.ravel(), rho.ravel()
    mittel = np.empty(start.size)
    anteil = None if tau is None else np.empty(start.size)
    for a in range(0, start.size, BLOCK):
        b = min(a + BLOCK, start.size)
        zustand = np.array(R.strom_start(start[a:b], j[a:b]), dtype=np.uint64)      # eigener Teilstrom je Lauf (Kopie, wird verbraucht)
        mi, an = _simuliere_block(zustand, rho[a:b], N, tau)
        mittel[a:b] = mi
        if anteil is not None:
            anteil[a:b] = an
    if tau is None:
        return mittel.reshape(form)
    return mittel.reshape(form), anteil.reshape(form)


# --- Beobachtungsquelle für die Verfahren ---------------------------------------------------------------------------------------------------
def ertrag(wartezeit):
    """Die Verfahren maximieren: Ertrag = minus Wartezeit. Nur hier wird das Vorzeichen gedreht."""
    return -np.asarray(wartezeit)


class TorQuelle:
    """Beobachtung j der Variante i in Wiederholung m = Ertrag eines frisch simulierten Laufs.

    rho: (k,) für alle Wiederholungen gleich oder (M, k) je Wiederholung (dann braucht aus_start die Wiederholung)."""

    def __init__(self, rho, N: int, seed: int, zweck: int = ZWECK_TOR):
        self.rho = np.atleast_2d(np.asarray(rho, dtype=np.float64))
        self.k = self.rho.shape[1]
        self.N, self.seed, self.zweck = int(N), int(seed), int(zweck)

    def starts(self, wdh, var):
        return R.strom_start(self.seed, self.zweck, wdh, var)

    def rho_bei(self, wdh, var):
        var = np.asarray(var)
        if self.rho.shape[0] == 1:
            return self.rho[0][var]
        if wdh is None:
            raise ValueError("bei Auslastungen je Wiederholung braucht aus_start die Wiederholung")
        return self.rho[np.asarray(wdh), var]

    def aus_start(self, start, var, j, wdh=None):
        return ertrag(laeufe(start, j, self.rho_bei(wdh, var), self.N))
