"""Auswertung: vorgerechnete Zellen, ein einzelner Lauf, Live-Quoten, Daten für die Experimente. Die Verdikte stehen in `slf_verdikte`
und werden hier weitergereicht."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import slf_constants as C
import slf_kn as KN
import slf_lagen as L
import slf_mm1 as T
import slf_quellen as Q
import slf_rinott as RI
import slf_rng as R
import slf_zellen as Z
import slf_zweipunkt as ZP
from slf_format import anteil, anteil_neben_marke, faktor, ganz, kurz, zahl
from slf_verdikte import (  # noqa: F401  (hier weitergereicht)
    an_der_marke,
    satz_nachtraeglich,
    unter,
    verdict_falle,
    verdict_hilfe,
    verdict_kopplung,
    verdict_lauf,
    verdict_nicht_vorgerechnet,
    verdict_schiefe,
    verdict_zusage,
    verdict_zweipunkt,
)

TABELLEN = Path(__file__).resolve().parent / "data" / "slf_tabellen.json"
ZWECK_E1 = 13


@dataclass(frozen=True)
class Settings:
    lage: str = C.DEFAULT_LAGE
    k: int = C.DEFAULT_K
    n0: int = C.DEFAULT_N0
    verfahren: str = C.DEFAULT_VERFAHREN
    seed: int = C.DEFAULT_SEED

    @property
    def k_wirksam(self) -> int:
        return C.K_FEST.get(self.lage, self.k)


def zelle_von(s: Settings) -> Z.Zelle:
    """Die Zelle zu den Einstellungen der Seitenleiste (Beispielzelle: N = 100, Auslastung 0,7, δ = 20 %)."""
    return Z.Zelle(C.BASIS, "tor", s.lage, s.k_wirksam, s.verfahren, s.n0)


# --- vorgerechnete Werte ---------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def tabellen() -> dict:
    return json.loads(TABELLEN.read_text(encoding="utf-8"))


def roh(z: Z.Zelle) -> dict | None:
    return tabellen()["zellen"].get(z.schluessel)


def werte(z: Z.Zelle) -> dict | None:
    """Kennzahlen einer vorgerechneten Zelle (mit Anteil der Aufgaben mit gültiger Zusage und h) oder None."""
    e = roh(z)
    if e is None:
        return None
    kz = Z.kennzahlen(e, z.k)
    kz["gueltig_anteil"] = e["gueltig"] / e["M"]
    kz["h"] = e.get("h")
    return kz


def kleinste_teilgueltige_anzahl() -> int:
    """Kleinste Zahl von Aufgaben mit gültiger Zusage über alle vorgerechneten Tor-Zellen, in denen die Zusage nur in einem Teil der
    Aufgaben gilt; über genau so viele Aufgaben wird die PCS dort beurteilt."""
    return min(e["gueltig"] for schluessel, e in tabellen()["zellen"].items() if schluessel.split("/")[7] == "tor" and 0 < e["gueltig"] < e["M"])


def mit_normal(z: Z.Zelle):
    """(Kennzahlen der Zelle, Kennzahlen der Normal-Kontrolle mit n0 = 10 und einzelnen Läufen bzw. mit derselben Einstellung, wenn
    vorhanden). Die Normal-Kontrolle ist je (Einstellung, Form, Lage, k, Verfahren) nur mit n0 = 10 gerechnet."""
    return werte(z), werte(z._replace(n0=10, b=1, quelle="normal", satz=0))


def verdikt_experiment2(s: Settings, m_live: int) -> tuple[str, str]:
    z = zelle_von(s)
    kz, normal = mit_normal(z)
    zusatz = satz_nachtraeglich(vorab_befund()) if s.lage in C.NACHTRAEGLICH else ""
    return verdict_zusage(C.VERFAHREN_NAMEN[s.verfahren], kz, normal, s.verfahren == "R", m_live, zusatz)


def vorab_befund() -> dict:
    """Befund der vorab festgelegten gestreuten Lagen aus den vorgerechneten Zellen. Verletzung: eine zugesagte Quote (PCS in Aufgaben mit
    gültiger Zusage für Rinott und KN, PGS(δ) nur für Rinott) liegt unter 0,95 - 3 SE, dieselbe Quote der Normal-Kontrolle nicht."""
    verletzungen, wenige, nominell = [], {"R": [], "KN": []}, []
    kleinste_pgs = 1.0
    for einstellung, k, lage in C.VORAB_ZELLEN:
        for v in C.VERFAHREN:
            z = Z.Zelle(einstellung, "tor", lage, k, v, 10)
            kz, n = werte(z), werte(z._replace(quelle="normal"))
            groessen = [("PCS bei gültiger Zusage", "pcs_gueltig", "pcs_gueltig_se")]
            if v == "R":
                groessen.append(("PGS(δ)", "pgs", "pgs_se"))
                kleinste_pgs = min(kleinste_pgs, kz["pgs"])
            for name, wert, se in groessen:
                if kz[wert] is not None and unter(kz[wert], kz[se]) and not (n[wert] is not None and unter(n[wert], n[se])):
                    verletzungen.append((einstellung, k, lage, v, name, kz[wert]))
                elif kz[wert] is not None and an_der_marke(kz[wert], kz[se]):
                    nominell.append((einstellung, k, lage, v, name, kz[wert]))
            if kz["n_gueltig"] < kz["M"]:
                wenige[v].append(kz["n_gueltig"])
    M = werte(Z.Zelle("basis", "tor", "weit", 10, "R", 10))["M"]
    return {"wiederholungen": M, "zellen": len(C.VORAB_ZELLEN), "verletzungen": verletzungen, "verletzte_zellen": sorted({v[:3] for v in verletzungen}),
            "wenige_R": (min(wenige["R"]), max(wenige["R"])), "wenige_KN": (min(wenige["KN"]), max(wenige["KN"])),
            "teilgueltig": len(wenige["R"]), "kleinste_pgs_rinott": kleinste_pgs, "nominell": nominell,
            "nominell_zellen": sorted({v[:3] for v in nominell})}


def vorab_satz(befund: dict) -> str:
    """Der Befund der vorab festgelegten gestreuten Lagen als Satz (mit den Zahlen aus den vorgerechneten Zellen)."""
    if befund["verletzungen"]:
        return "Unter der Zusage liegen: " + "; ".join(f"{e}, k = {k}, {lg}, {C.VERFAHREN_NAMEN[v]}, {gr} {anteil(q)}"
                                                      for e, k, lg, v, gr, q in befund["verletzungen"]) + "."
    r, kn = befund["wenige_R"], befund["wenige_KN"]
    anzahl = f"{ganz(r[0])} bis {ganz(r[1])}" if r == kn else f"Rinott {ganz(r[0])} bis {ganz(r[1])}, KN {ganz(kn[0])} bis {ganz(kn[1])}"
    text = (f"In keiner der {befund['zellen']} Zellen liegt eine **zugesagte** Quote unter der Zusage (Rinotts kleinste PGS(δ): "
            f"{anteil(befund['kleinste_pgs_rinott'])}). **Aber:** Für die PCS gilt die Zusage in {befund['teilgueltig']} Zellen nur in einem Teil der "
            f"Aufgaben; dort zählen nur {anzahl} von {ganz(befund['wiederholungen'])} Wiederholungen, und bei wenigen kann die Messung nur große "
            "Fehlbeträge erkennen.")
    if befund["nominell"]:
        kleinste = min(v[5] for v in befund["nominell"])
        text += (f" In {len(befund['nominell_zellen'])} Zellen liegt eine zugesagte Quote nominell unter 95 % (kleinste {anteil(kleinste)}), aber "
                 "nicht um mehr als 3 Standardfehler.")
    return text + " Wo nicht alle Aufgaben eine gültige Zusage haben, ist die PCS über alle Aufgaben **nicht** zugesagt."


def nachtrag_zeilen() -> list[dict]:
    """Die nachträglich ausgewählten gestreuten Lagen: Quote je Zelle für Rinott und KN (n0 = 10), Normal-Kontrolle, zweiter Satz."""
    aus = []
    for einstellung, k, lage in C.NACHTRAG_RASTER + tuple((e, k, "stetig") for e, k in C.NACHTRAG_STETIG):
        z = Z.Zelle(einstellung, "tor", lage, k, "R", 10)
        aus.append({"einstellung": einstellung, "k": k, "lage": lage, "R": werte(z), "R_normal": werte(z._replace(quelle="normal")),
                    "R_zweit": werte(z._replace(satz=C.ZWEITSATZ)), "KN": werte(z._replace(verfahren="KN")),
                    "KN_normal": werte(z._replace(verfahren="KN", quelle="normal")), "R20": werte(z._replace(n0=20)),
                    "KN20": werte(z._replace(verfahren="KN", n0=20))})
    return aus


def _zaehle_unter(kennzahlen_liste) -> tuple[int, int]:
    vorhanden = [kz for kz in kennzahlen_liste if kz is not None]
    return sum(unter(kz["pcs"], kz["pcs_se"]) for kz in vorhanden), len(vorhanden)


def _spanne(kennzahlen_liste, nur_unter: bool = False) -> tuple[float, float]:
    q = [kz["pcs"] for kz in kennzahlen_liste if kz is not None and (not nur_unter or unter(kz["pcs"], kz["pcs_se"]))]
    return (min(q), max(q)) if q else (float("nan"), float("nan"))


def nachtrag_befund(zeilen: list[dict] | None = None) -> dict:
    """Zählungen zu den nachträglich gewählten Lagen, getrennt nach Achtelraster (δ bis 2δ, k = 10; δ bis 5δ, k = 25) und stufenlos."""
    zeilen = nachtrag_zeilen() if zeilen is None else zeilen
    raster2 = [z for z in zeilen if z["lage"] == "raster2"]
    raster5 = [z for z in zeilen if z["lage"] == "raster5"]
    stetig = [z for z in zeilen if z["lage"] == "stetig"]
    return {
        "raster2_R": _zaehle_unter([z["R"] for z in raster2]), "raster2_R_spanne": _spanne([z["R"] for z in raster2], True),
        "raster2_KN": _zaehle_unter([z["KN"] for z in raster2]), "raster5_R": raster5[0]["R"], "raster5_KN": raster5[0]["KN"],
        "stetig_R": _zaehle_unter([z["R"] for z in stetig]), "stetig_R_spanne": _spanne([z["R"] for z in stetig], True),
        "stetig_R20": _zaehle_unter([z["R20"] for z in stetig]), "stetig_R20_spanne": _spanne([z["R20"] for z in stetig]),
        "stetig_KN": _zaehle_unter([z["KN"] for z in stetig]),
        "zweit": [(z["einstellung"], z["lage"], z["R"]["pcs"], z["R_zweit"]["pcs"]) for z in zeilen if z["R_zweit"] is not None],
    }


def nachtrag_satz(b: dict) -> str:
    """Der Befund der nachträglich gewählten Lagen als Sätze, aus den vorgerechneten Zellen."""
    u2, n2 = b["raster2_R"]
    us, ns = b["stetig_R"]
    u20, n20 = b["stetig_R20"]
    text = f"**Achtelraster δ bis 2δ (k = 10):** Rinott mit n0 = 10 liegt in {u2} von {n2} Zellen unter der Zusage"
    if u2:
        text += f" ({anteil(b['raster2_R_spanne'][0])} bis {anteil(b['raster2_R_spanne'][1])})"
    text += f", KN in {b['raster2_KN'][0]} von {b['raster2_KN'][1]}. "
    r5 = b["raster5_R"]
    text += (f"**δ bis 5δ (k = 25):** Rinott {anteil(r5['pcs'])}, {'unter der' if unter(r5['pcs'], r5['pcs_se']) else 'nicht unter der'} Zusage. "
             f"**Stufenlos δ bis 2δ** (ohne Punktmasse bei δ): Rinott mit n0 = 10 in {us} von {ns} Zellen darunter")
    if us:
        text += f" ({anteil(b['stetig_R_spanne'][0])} bis {anteil(b['stetig_R_spanne'][1])})"
    text += (f", mit n0 = 20 in {u20} von {n20} ({anteil(b['stetig_R20_spanne'][0])} bis {anteil(b['stetig_R20_spanne'][1])}), KN mit n0 = 10 in "
             f"{b['stetig_KN'][0]} von {b['stetig_KN'][1]}.")
    return text


def hilfen_befund(zeilen: list[dict] | None = None) -> dict:
    """Die zwei Hilfen n0 = 160 und Mittel aus 10 Läufen über die sieben Tor-Einstellungen und die zwei konstruierten Formen."""
    zeilen = sieben_zeilen() if zeilen is None else zeilen
    aus = {}
    for v in C.VERFAHREN:
        for h in ("n0=160", "b=10"):
            kz = [(z["einstellung"], z["k"], z[v, h]) for z in zeilen]
            kleinste = min(kz, key=lambda t: t[2]["pcs"])
            konstr = []
            for zelle in ("basis|konstruiert", "n20|konstruiert"):
                w = werte(e4_zelle(zelle, v, h))
                if unter(w["pcs"], w["pcs_se"]):
                    konstr.append((zelle, w))
            aus[v, h] = {"unter": [(e, k, w) for e, k, w in kz if unter(w["pcs"], w["pcs_se"])], "kleinste": kleinste, "konstruiert": konstr}
    return aus


def hilfen_satz(b: dict) -> str:
    """Wo n0 = 160 bzw. Mittel aus 10 Läufen nach dem Maß darunter liegen (sieben Tor-Einstellungen, dann konstruierte Form)."""
    saetze = []
    for v in C.VERFAHREN:
        for h in ("n0=160", "b=10"):
            d = b[v, h]
            name = f"{C.VERFAHREN_NAMEN[v]} mit {C.HILFE_NAMEN[h] if h != 'b=10' else 'Mitteln aus 10 Läufen'}"
            if d["unter"]:
                orte = "; ".join(f"{_kurz_einstellung(e, k)}: {anteil(w['pcs'])} ± {zahl(100 * w['pcs_se'], 2)} bei {ganz(w['M'])} Wiederholungen"
                                for e, k, w in d["unter"])
                saetze.append(f"{name}: unter der Zusage in {len(d['unter'])} von {len(C.SIEBEN)} Tor-Einstellungen ({orte})")
            else:
                e, k, w = d["kleinste"]
                saetze.append(f"{name}: in keiner der {len(C.SIEBEN)} Tor-Einstellungen darunter (kleinste Quote {anteil(w['pcs'], 2)}, "
                              f"{_kurz_einstellung(e, k)})")
            for zelle, w in d["konstruiert"]:
                ort = "N = 20" if zelle.startswith("n20") else "Beispielzelle"
                saetze[-1] += f"; **in der konstruierten Form** ({ort}) darunter: {anteil(w['pcs'])} ± {zahl(100 * w['pcs_se'], 2)}"
    return ". ".join(saetze) + "."


def _kurz_einstellung(einstellung: str, k: int) -> str:
    N, rho, gap = C.EINSTELLUNGEN[einstellung]
    return f"N = {N}, ρ = {kurz(rho)}, δ = {kurz(100 * gap)} %, k = {k}"


def vorab_zeilen() -> list[dict]:
    aus = []
    for einstellung, k, lage in C.VORAB_ZELLEN:
        z = Z.Zelle(einstellung, "tor", lage, k, "R", 10)
        aus.append({"einstellung": einstellung, "k": k, "lage": lage, "R": werte(z), "R_normal": werte(z._replace(quelle="normal")),
                    "KN": werte(z._replace(verfahren="KN")), "KN_normal": werte(z._replace(verfahren="KN", quelle="normal"))})
    return aus


def sieben_zeilen() -> list[dict]:
    """Die sieben Tor-Einstellungen der ungünstigsten Lage: n0 = 10, n0 = 160 und Mittel aus 10 Läufen."""
    aus = []
    for einstellung, k in C.SIEBEN:
        z = Z.Zelle(einstellung, "tor", "ung", k, "R", 10)
        zeile = {"einstellung": einstellung, "k": k}
        for v in C.VERFAHREN:
            for name, n0, b in (("n0=10", 10, 1), ("n0=160", 160, 1), ("b=10", 10, 10)):
                zeile[v, name] = werte(z._replace(verfahren=v, n0=n0, b=b))
            zeile[v, "normal"] = werte(z._replace(verfahren=v, quelle="normal"))
        aus.append(zeile)
    return aus


def exp2_kurve(s: Settings) -> dict:
    """Vorgerechnete Quoten über n0 für Lage und k der Seitenleiste (beide Verfahren) und die Normal-Kontrolle (n0 = 10)."""
    z = zelle_von(s)
    aus = {"normal": {}, "R": [], "KN": []}
    for v in C.VERFAHREN:
        for n0 in C.N0_WERTE:
            kz = werte(z._replace(verfahren=v, n0=n0))
            if kz is not None:
                aus[v].append((n0, kz))
        n = werte(z._replace(verfahren=v, n0=10, quelle="normal"))
        if n is not None:
            aus["normal"][v] = n
    return aus


# --- Live ------------------------------------------------------------------------------------------------------------------------------------
def geschaetzte_laeufe(z: Z.Zelle) -> float:
    """Rohe Läufe je Variante, für die Wahl der Live-Wiederholungen: aus der vorgerechneten Zelle, sonst aus Rinott bei gleicher Lage."""
    for kandidat in (z, z._replace(verfahren="R"), z._replace(verfahren="R", n0=10)):
        e = roh(kandidat)
        if e is not None:
            return e["laeufe"] / e["M"] / kandidat.k
    return 400.0


def live_wiederholungen(z: Z.Zelle) -> int:
    N = L.tor_basis(z.einstellung)[0]
    aufschlag = C.LIVE_KN_AUFSCHLAG if z.verfahren == "KN" else 1.0
    m = int(C.LIVE_LKW_BUDGET / (z.k * geschaetzte_laeufe(z) * N * aufschlag))
    return int(min(C.LIVE_M_MAX, max(C.LIVE_M_MIN, 50 * (m // 50))))


def live_quote(z: Z.Zelle, seed: int) -> dict:
    """Frische Wiederholungen mit dem Zufalls-Seed der Seitenleiste."""
    m = live_wiederholungen(z)
    kz = Z.kennzahlen(Z.messe(z, m, seed=seed), z.k)
    return kz


@dataclass
class Lauf:
    zelle: Z.Zelle
    delta: float
    ueberschuss: np.ndarray       # (k,) in Vielfachen von delta
    wahr: np.ndarray              # (k,) wahre mittlere Wartezeit
    rho: np.ndarray               # (k,)
    mittel1: np.ndarray           # (k,) Mittel der ersten Stufe (Wartezeit)
    s1: np.ndarray                # (k,) Streuung der ersten Stufe
    N: np.ndarray                 # (k,) Läufe je Variante insgesamt
    mittel: np.ndarray            # (k,) Mittel über alle Läufe der Variante
    wahl: int
    h: float | None

    @property
    def namen(self):
        return ["beste" if i == 0 else f"V{i + 1}" for i in range(self.zelle.k)]

    @property
    def ist_beste(self):
        return self.wahl == 0

    @property
    def ist_gut(self):
        return bool(self.ueberschuss[self.wahl] < 1.0 - 1e-9)

    @property
    def erste(self):
        return int(np.argmin(self.mittel1))


def ein_lauf(s: Settings) -> Lauf:
    """Eine Auswahl mit dem Zufalls-Seed der Seitenleiste. Die Verfahren bekommen Erträge (minus Wartezeit); angezeigt werden Wartezeiten."""
    z = zelle_von(s)
    u, wahr = Z.aufgaben(z, 1, s.seed)
    q = Z.baue_quelle(z, u, s.seed)
    delta = L.tor_basis(z.einstellung)[3]
    erste = Q.block(q, np.array([0]), z.k, 0, z.n0)[0]              # (k, n0) Erträge
    if z.verfahren == "R":
        e = RI.rinott(q, 1, z.k, delta, z.n0, alpha=C.ALPHA, tie_seed=s.seed)
        N, mittel, wahl, h = e.N[0], -e.mittel[0], int(e.wahl[0]), e.h
    else:
        e = KN.kn(q, 1, z.k, delta, z.n0, alpha=C.ALPHA, tie_seed=s.seed)
        N, wahl, h = e.N[0], int(e.wahl[0]), None
        summe = Q.summen(q, np.zeros(z.k, np.int64), np.arange(z.k), np.zeros(z.k, np.int64), N)
        mittel = -summe / N
    rho = L.auslastungen(z.einstellung, u)[0] if z.lage == "stetig" else np.array(
        [L.rho_zu_ueberschuss(z.einstellung, float(x)) for x in u[0]])
    return Lauf(z, delta, u[0], wahr[0], rho, -erste.mean(axis=1), erste.std(axis=1, ddof=1), N, mittel, wahl, h)


# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------
def _raenge(x: np.ndarray) -> np.ndarray:
    ordnung = np.argsort(x, kind="stable")
    r = np.empty(x.size)
    r[ordnung] = np.arange(x.size)
    werte_, inv = np.unique(x, return_inverse=True)
    if werte_.size < x.size:                                      # Gleichstände: mittlerer Rang
        summe = np.bincount(inv, weights=r)
        r = summe[inv] / np.bincount(inv)[inv]
    return r


def spearman(x, y) -> float:
    """Rangkorrelation nach Spearman."""
    a, b = _raenge(np.asarray(x, dtype=np.float64)), _raenge(np.asarray(y, dtype=np.float64))
    a, b = a - a.mean(), b - b.mean()
    return float((a @ b) / np.sqrt((a @ a) * (b @ b)))


def schiefe(x) -> float:
    x = np.asarray(x, dtype=np.float64)
    z = x - x.mean()
    return float(np.mean(z ** 3) / np.mean(z ** 2) ** 1.5)


def einzellauf_daten(N: int, rho: float, seed: int, anzahl: int = C.E1_LAEUFE, n0: int = C.E1_N0) -> dict:
    """Viele Läufe einer Variante: Kennzahlen der Verteilung und die ersten Stufen zu je n0 Läufen (aufeinanderfolgende Läufe)."""
    start = R.strom_start(seed, ZWECK_E1)
    x = T.laeufe(start, np.arange(anzahl), rho, N)
    stufen = x[: anzahl - anzahl % n0].reshape(-1, n0)
    m, s = stufen.mean(axis=1), stufen.std(axis=1, ddof=1)
    unten = m <= np.median(m)
    return {"werte": x, "mittel": float(x.mean()), "median": float(np.median(x)), "streuung": float(x.std()), "schiefe": schiefe(x),
            "wahr": T.mittlere_wartezeit(rho, N), "stufen_mittel": m, "stufen_s": s, "rangkorrelation": spearman(m, s),
            "s_unten": float(np.median(s[unten])), "s_oben": float(np.median(s[~unten])), "anteil_beide_unten": float(np.mean(s[unten] <= np.median(s))),
            "n0": n0, "stufen": int(m.size)}


def gleichgewicht(rho: float) -> float:
    """Mittlere Wartezeit eines M/M/1-Systems im Gleichgewicht (Ankunftsrate 1): rho²/(1-rho)."""
    return rho * rho / (1.0 - rho)


# --- Experiment 3 und 4 -----------------------------------------------------------------------------------------------------------------------
def falle_zellen() -> dict:
    basis = Z.Zelle("basis", "tor", "ung", 10, "R", 10)
    return {"basis": werte(basis), "teil": werte(basis._replace(verfahren="teil")),
            "fest": werte(basis._replace(verfahren="fest", n0=tabellen()["meta"]["fest_n"])), "fest_n": tabellen()["meta"]["fest_n"]}


def preis_zusammenfassung() -> dict:
    """Preis der Hilfen n0 = 160 und Mittel aus 10 Läufen: über die sieben Tor-Einstellungen (nur wo n0 = 10 unter der Zusage liegt und die Hilfe
    nicht) und über die nachträglich gewählten Rasterzellen, in denen Rinott mit n0 = 10 unter der Zusage liegt."""
    faelle = []
    for zeile in sieben_zeilen():
        for v in C.VERFAHREN:
            ref = zeile[v, "n0=10"]
            for hilfe in ("n0=160", "b=10"):
                kz = zeile[v, hilfe]
                if unter(ref["pcs"], ref["pcs_se"]) and not unter(kz["pcs"], kz["pcs_se"]):
                    faelle.append({"einstellung": zeile["einstellung"], "k": zeile["k"], "verfahren": v, "hilfe": hilfe,
                                   "faktor": kz["laeufe_je_variante"] / ref["laeufe_je_variante"], "ref": ref["laeufe_je_variante"],
                                   "hilfe_laeufe": kz["laeufe_je_variante"], "pcs": kz["pcs"], "marke": an_der_marke(kz["pcs"], kz["pcs_se"])})
    gestreut = {"n0=160": [], "b=10": []}
    for einstellung, k, lage in C.NACHTRAG_RASTER:
        z = Z.Zelle(einstellung, "tor", lage, k, "R", 10)
        ref = werte(z)
        if unter(ref["pcs"], ref["pcs_se"]):
            for name, n0, b in (("n0=160", 160, 1), ("b=10", 10, 10)):
                gestreut[name].append(werte(z._replace(n0=n0, b=b))["laeufe_je_variante"] / ref["laeufe_je_variante"])
    spanne = {s: ((min(v), max(v)) if v else None) for s, v in gestreut.items()}
    return {"faelle": faelle, "max": max(faelle, key=lambda f: f["faktor"]), "min": min(faelle, key=lambda f: f["faktor"]),
            "gestreut_n160": spanne["n0=160"], "gestreut_b10": spanne["b=10"], "gestreut_zellen": len(gestreut["n0=160"])}


def preis_satz(preis: dict) -> str:
    """Satz zum Preis der Hilfen n0 = 160 und Mittel aus 10 Läufen in den sieben Tor-Einstellungen; liegt der günstigste oder teuerste Fall
    an der Marke, steht das dabei."""
    def fall(f: dict) -> str:
        return (f"{C.VERFAHREN_NAMEN[f['verfahren']]}, {C.HILFE_NAMEN[f['hilfe']]}, {_einstellung_mit_k(f)}: {ganz(f['ref'])} → "
                f"{ganz(f['hilfe_laeufe'])} Läufe je Variante")

    def marke(f: dict) -> str:
        return f"; dort liegt die Quote an der Marke, nominell unter 95 % ({anteil_neben_marke(f['pcs'])})" if f["marke"] else ""

    hoch, tief = preis["max"], preis["min"]
    return (f"Wo n0 = 10 die Zusage verfehlt und die Hilfe nach dem Maß nicht darunter liegt, kosten diese zwei Hilfen höchstens das "
            f"**{faktor(hoch['faktor'])}-Fache** ({fall(hoch)}{marke(hoch)}), im günstigsten Fall das {faktor(tief['faktor'])}-Fache "
            f"({fall(tief)}{marke(tief)}).")


def _einstellung_mit_k(f: dict) -> str:
    return _kurz_einstellung(f["einstellung"], f["k"])


def preis_gestreut_satz(preis: dict) -> str:
    """Satz zum Preis der Hilfen in den nachträglich gewählten Rasterzellen, in denen Rinott mit n0 = 10 unter der Zusage liegt."""
    if not preis["gestreut_zellen"]:
        return "In den nachträglich gewählten gestreuten Rasterzellen lag Rinott mit n0 = 10 nie unter der Zusage; dort war nichts zu beheben."
    (a, b), (c, d) = preis["gestreut_n160"], preis["gestreut_b10"]
    zellen = "In der einen nachträglich gewählten Rasterzelle" if preis["gestreut_zellen"] == 1 else \
        f"In den {preis['gestreut_zellen']} nachträglich gewählten Rasterzellen"
    return (f"{zellen}, in denen Rinott mit n0 = 10 darunter lag, kostete n0 = 160 das {faktor(a)}- bis {faktor(b)}-Fache von n0 = 10, Mittel "
            f"aus 10 Läufen das {faktor(c)}- bis {faktor(d)}-Fache.")


def e4_zelle(zelle_name: str, verfahren: str, hilfe: str) -> Z.Zelle:
    einstellung, form = zelle_name.split("|")
    n0, b = next((n, bb) for name, n, bb in C.HILFEN if name == hilfe)
    return Z.Zelle(einstellung, form, "ung", 10, verfahren, n0, b)


def e4_zeilen(zelle_name: str) -> list[dict]:
    aus = []
    for v in C.VERFAHREN:
        ref = werte(e4_zelle(zelle_name, v, "keine"))
        for name, n0, b in C.HILFEN:
            kz = werte(e4_zelle(zelle_name, v, name))
            aus.append({"verfahren": v, "hilfe": name, "kz": kz, "faktor": kz["laeufe_je_variante"] / ref["laeufe_je_variante"]})
    return aus


def verdikt_experiment4(zelle_name: str, verfahren: str, hilfe: str) -> tuple[str, str]:
    z = e4_zelle(zelle_name, verfahren, hilfe)
    kz = werte(z)
    ref = werte(e4_zelle(zelle_name, verfahren, "keine"))
    if hilfe == "keine":
        normal = werte(z._replace(quelle="normal"))
        return verdict_zusage(C.VERFAHREN_NAMEN[verfahren], kz, normal, verfahren == "R")
    return verdict_hilfe(C.HILFE_NAMEN[hilfe], ref, kz)


# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------
def zweipunkt(p_a: float, gap: float, n0: int, h_wahl: str) -> dict:
    p_b = round(p_a + gap, 10)
    h_rinott = ZP.rinott_h_zwei(n0)
    h = h_rinott if h_wahl == "rinott" else float(h_wahl)
    pcs, laeufe = ZP.pcs_exakt(n0, h, p_a, p_b)
    pcs_t, laeufe_t = ZP.pcs_exakt(n0, h, p_a, p_b, teilung=True)
    n_fest = max(1, int(round(laeufe)))
    return {"p_a": p_a, "p_b": p_b, "n0": n0, "h": h, "h_rinott": h_rinott, "delta": ZP.delta_von(p_a, p_b), "pcs": pcs, "laeufe": laeufe,
            "pcs_teil": pcs_t, "laeufe_teil": laeufe_t, "n_fest": n_fest, "pcs_fest": ZP.pcs_fest(n_fest, p_a, p_b),
            "schranke": ZP.schranke(n0, p_a, p_b), "tabelle": ZP.handtabelle(n0, h, p_a, p_b)}
