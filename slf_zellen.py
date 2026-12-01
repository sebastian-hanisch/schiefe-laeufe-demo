"""Messzellen: eine Zelle ist (Einstellung, Form, Lage, k, Verfahren, n0, b, Datenquelle, Satz). `messe` zählt in einer Portion von
Wiederholungen, wie oft die beste bzw. eine gute Variante gewählt wird, und wie viele Läufe das kostet. Die App rechnet damit live,
`tools/slf_make_tables.py` rechnet damit die eingefrorenen Zellen.

Zählweise: PCS = die beste gewählt; PGS(δ) = eine Variante **weniger als** δ hinter der besten gewählt (zusätzlich `pgs_hoechstens`: höchstens δ).
"PCS bei gültiger Zusage" zählt nur Wiederholungen, in denen alle anderen mindestens δ zurückliegen. Läufe sind **rohe** Läufe (bei Mitteln aus b
Läufen zählen alle b), je Wiederholung über alle Varianten summiert."""

from typing import NamedTuple

import numpy as np

import slf_constants as C
import slf_hilfen as H
import slf_kn as KN
import slf_kontrolle as KO
import slf_lagen as L
import slf_mm1 as T
import slf_rinott as RI

ZWECK_SD = 12
KN_ROH_JE_FUELLUNG = 2_000_000
KN_PUFFER_MIN = 6
ZAEHLER = ("M", "pcs", "pgs", "pgs_hoechstens", "gueltig", "pcs_gueltig", "laeufe", "laeufe_quadrat", "abgeschnitten")
SD_PUNKTE = tuple([0.0] + [j / 8 for j in range(1, 41)] + [6.0, 7.0, 8.0, 9.0])
SD_PUNKTE_UNG = (0.0, 1.0)


class Zelle(NamedTuple):
    einstellung: str
    form: str            # "tor" oder "konstruiert"
    lage: str
    k: int
    verfahren: str       # "R", "KN", "teil" (Rinott mit Stichprobenteilung), "fest" (n0 = Läufe je Variante)
    n0: int
    b: int = 1
    quelle: str = "tor"  # "tor" (schiefe Läufe) oder "normal" (Normal-Kontrolle gleicher Mittel und Streuungen)
    satz: int = 0        # 0 = Hauptmessung, 1 = zweiter, unabhängiger Satz

    @property
    def schluessel(self) -> str:
        return f"{self.einstellung}/{self.form}/{self.lage}/k{self.k}/{self.verfahren}/n0={self.n0}/b={self.b}/{self.quelle}/s{self.satz}"


def _index(einstellung: str, lage: str, form: str):
    return list(C.EINSTELLUNGEN).index(einstellung), list(C.LAGE_NAMEN).index(lage), ("tor", "konstruiert").index(form)


def mess_seed(z: Zelle) -> int:
    """Eigener Zufalls-Seed je (Einstellung, Lage, Form, k, Satz): Verfahren und Hilfen derselben Zelle sehen dieselben Läufe."""
    e, lg, f = _index(z.einstellung, z.lage, z.form)
    return C.MESS_SEED + 10_000_000 * z.satz + 100_000 * e + 1_000 * lg + 100 * f + z.k


def lagen_seed(z: Zelle) -> int:
    e, lg, _ = _index(z.einstellung, z.lage, z.form)
    return C.LAGEN_SEED + 10_000_000 * z.satz + 100_000 * e + 1_000 * lg + z.k


def streuungen(einstellung: str, punkte, laeufe: int, seed: int = C.SD_SEED) -> dict:
    """Streuung eines Laufs je Überschuss (aus frischen Läufen mit eigenem Zufalls-Seed); Schlüssel ist der Überschuss als Text."""
    N = L.tor_basis(einstellung)[0]
    e = list(C.EINSTELLUNGEN).index(einstellung)
    aus = {}
    for x in punkte:
        rho = L.rho_zu_ueberschuss(einstellung, float(x))
        start = T.R.strom_start(seed, ZWECK_SD, e, int(round(x * 8)))
        aus[f"{x:g}"] = float(T.laeufe(start, np.arange(laeufe), rho, N).std())
    return aus


def sd_bei(sd: dict, ueberschuss) -> np.ndarray:
    """Lineare Interpolation der gemessenen Streuungen; Überschüsse außerhalb der Stützstellen sind ein Fehler."""
    x = np.array(sorted(float(k) for k in sd))
    y = np.array([sd[f"{v:g}"] for v in x])
    e = np.asarray(ueberschuss, dtype=np.float64)
    if e.min() < x[0] - 1e-9 or e.max() > x[-1] + 1e-9:
        raise ValueError("Überschuss außerhalb der gemessenen Streuungen")
    return np.interp(e, x, y)


def aufgaben(z: Zelle, M: int, lage_seed: int):
    """Überschüsse (M, k) und wahre Wartezeiten (M, k) der Wiederholungen."""
    u = L.ziehe_lage(z.lage, M, z.k, lage_seed)
    return u, L.wahre_wartezeiten(z.einstellung, u)


def baue_quelle(z: Zelle, ueberschuss, seed: int, sd: dict | None = None, tor_fabrik=None):
    """Beobachtungsquelle der Zelle (liefert Erträge). `tor_fabrik(rho, N, seed)` ersetzt die Tor-Quelle (Zwischenspeicher im Werkzeug)."""
    N = L.tor_basis(z.einstellung)[0]
    zeilen = ueberschuss[:1] if z.lage in ("ung", "treppe") else ueberschuss
    rho = L.auslastungen(z.einstellung, zeilen)
    mu = L.wahre_wartezeiten(z.einstellung, zeilen)
    if z.quelle == "normal":
        if sd is None:
            raise ValueError("die Normal-Kontrolle braucht die gemessenen Streuungen")
        s = sd_bei(sd, zeilen)
        if z.form == "konstruiert":
            s = s.copy()
            s[:, 1:] = sd["1"]
            s[:, 0] = sd["1"] / 4.0
        q = KO.NormalJeQuelle(mu, s, seed)
    else:
        q = (tor_fabrik or T.TorQuelle)(rho, N, seed)
        if z.form == "konstruiert":
            if sd is None:
                raise ValueError("die konstruierte Form braucht die gemessene Streuung")
            q = KO.KonstruiertQuelle(q, float(mu[0, 0]), sd["1"] / 4.0, seed)
    return H.BlockQuelle(q, z.b) if z.b > 1 else q


def zaehle(wahl, ueberschuss, laeufe_roh, abgeschnitten=None) -> dict:
    """Aus Wahl, Überschüssen und rohen Läufen je Wiederholung die Zähler bilden."""
    wahl = np.asarray(wahl)
    u = np.asarray(ueberschuss)
    gew = u[np.arange(wahl.size), wahl]
    gueltig = L.zusage_gueltig(u)
    lr = np.asarray(laeufe_roh, dtype=np.float64)
    return {"M": int(wahl.size), "pcs": int((wahl == 0).sum()), "pgs": int((gew < 1.0 - 1e-9).sum()),
            "pgs_hoechstens": int((gew <= 1.0 + 1e-9).sum()), "gueltig": int(gueltig.sum()),
            "pcs_gueltig": int(((wahl == 0) & gueltig).sum()), "laeufe": float(lr.sum()), "laeufe_quadrat": float((lr * lr).sum()),
            "abgeschnitten": 0 if abgeschnitten is None else int(np.sum(abgeschnitten))}


def addiere(a: dict | None, b: dict) -> dict:
    return dict(b) if a is None else {s: a[s] + b[s] for s in ZAEHLER}


def _kn_mit_kurzem_vorauslesen(z: Zelle, quelle, m: int, delta: float, wdh0: int, tie_seed: int):
    """KN liest je Zelle bis zu 63 Beobachtungen im Voraus und simuliert damit mehr, als es zählt; bei Mitteln aus b Läufen kostet jede davon
    b Läufe. Deshalb ist das Vorauslesen hier bei Blöcken kürzer (und die Gruppe klein, wegen des Speichers). Beides ändert nur die Rechenzeit,
    nicht die Wahl und nicht die Zahl der Läufe (tests/test_eigenschaften_schiefe.py)."""
    vorauslesen = max(KN_PUFFER_MIN, KN.PUFFER // z.b)
    gruppe = max(1, KN_ROH_JE_FUELLUNG // (z.k * vorauslesen * z.b)) if z.quelle == "tor" else None
    return KN.kn(quelle, m, z.k, delta, z.n0, alpha=C.ALPHA, wdh0=wdh0, tie_seed=tie_seed, stueck=gruppe, vorauslesen=vorauslesen)


def verfahre(z: Zelle, quelle, m: int, delta: float, wdh0: int, tie_seed: int):
    """Führt das Verfahren der Zelle für m Wiederholungen (Schlüssel wdh0 .. wdh0+m-1) aus. Gibt (wahl, rohe Läufe, abgeschnitten)."""
    if z.verfahren == "R":
        e = RI.rinott(quelle, m, z.k, delta, z.n0, alpha=C.ALPHA, wdh0=wdh0, tie_seed=tie_seed)
        return e.wahl, H.rohe_laeufe(e.laeufe, z.b), None
    if z.verfahren == "KN":
        e = _kn_mit_kurzem_vorauslesen(z, quelle, m, delta, wdh0, tie_seed)
        return e.wahl, H.rohe_laeufe(e.laeufe, z.b), e.abgeschnitten
    if z.verfahren == "teil":
        wahl, _, laeufe = H.rinott_teilung(quelle, m, z.k, delta, z.n0, alpha=C.ALPHA, wdh0=wdh0, tie_seed=tie_seed)
        return wahl, H.rohe_laeufe(laeufe, z.b), None
    if z.verfahren == "fest":
        wahl, laeufe = H.fester_umfang(quelle, m, z.k, z.n0, wdh0=wdh0, tie_seed=tie_seed)
        return wahl, H.rohe_laeufe(laeufe, z.b), None
    raise ValueError(f"unbekanntes Verfahren {z.verfahren!r}")


def messe(z: Zelle, M_gesamt: int, wdh0: int = 0, m: int | None = None, sd: dict | None = None,
          seed: int | None = None, lage_seed: int | None = None, tor_fabrik=None) -> dict:
    """Zähler für die Wiederholungen wdh0 .. wdh0+m-1 der Zelle mit M_gesamt Wiederholungen insgesamt (die Aufteilung in Portionen ändert nichts).

    Ohne `seed` gelten die festen Mess-Seeds der Zelle (eingefrorene Werte), mit `seed` rechnet die App live."""
    m = M_gesamt - wdh0 if m is None else m
    seed_laeufe = mess_seed(z) if seed is None else int(seed)
    seed_lage = (lagen_seed(z) if seed is None else int(seed)) if lage_seed is None else int(lage_seed)
    u, _ = aufgaben(z, M_gesamt, seed_lage)
    q = baue_quelle(z, u, seed_laeufe, sd, tor_fabrik)
    delta = L.tor_basis(z.einstellung)[3]
    wahl, laeufe, abg = verfahre(z, q, m, delta, wdh0, seed_laeufe)
    return zaehle(wahl, u[wdh0:wdh0 + m], laeufe, abg)


def standardfehler(p: float, n: int) -> float:
    """Standardfehler einer Quote aus n unabhängigen Wiederholungen."""
    return float(np.sqrt(max(p * (1.0 - p), 0.0) / n)) if n > 0 else float("nan")


def kennzahlen(zaehler: dict, k: int) -> dict:
    """Quoten mit Standardfehlern und Läufe je Variante aus den Zählern."""
    M, n_g = zaehler["M"], zaehler["gueltig"]
    pcs, pgs, pgsh = zaehler["pcs"] / M, zaehler["pgs"] / M, zaehler["pgs_hoechstens"] / M
    pg = zaehler["pcs_gueltig"] / n_g if n_g else None
    var = max(zaehler["laeufe_quadrat"] / M - (zaehler["laeufe"] / M) ** 2, 0.0)
    return {"M": M, "pcs": pcs, "pcs_se": standardfehler(pcs, M), "pgs": pgs, "pgs_se": standardfehler(pgs, M),
            "pgs_hoechstens": pgsh, "n_gueltig": n_g, "pcs_gueltig": pg,
            "pcs_gueltig_se": standardfehler(pg, n_g) if n_g else None,
            "laeufe_je_variante": zaehler["laeufe"] / M / k, "laeufe_se": float(np.sqrt(var / M)) / k,
            "abgeschnitten": zaehler["abgeschnitten"]}
