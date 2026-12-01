"""Erzeugt `data/slf_tabellen.json` (vorgerechnete Messzellen) und prüft sie.

Aufruf (aus dem Repo-Ordner):
    python tools/slf_make_tables.py --budget 420     rechnet fehlende Zellen, höchstens so viele Sekunden, und schreibt Teilergebnisse
                                                    nach data/teile/ (mehrfach aufrufen, bis "alle Zellen fertig" erscheint)
    python tools/slf_make_tables.py --merge          setzt die Teilergebnisse zu data/slf_tabellen.json zusammen
    python tools/slf_make_tables.py --check          prüft Datenform, Prüfsumme, alle h (neu gerechnet) und simuliert kleine Teilmengen nach

Alle Läufe sind frisch simuliert (kein Vorrat); je Zelle gelten die festen Zufalls-Seeds aus `slf_zellen.mess_seed`."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import slf_constants as C  # noqa: E402
import slf_konstanten as K  # noqa: E402
import slf_lagen as L  # noqa: E402
import slf_mm1 as T  # noqa: E402
import slf_zellen as Z  # noqa: E402

TEILE = ROOT / "data" / "teile"
ZIEL = ROOT / "data" / "slf_tabellen.json"
M_STANDARD = 20_000
SD_LAEUFE_UNG, SD_LAEUFE_RASTER = 2_000_000, 400_000
PORTION = 1_000

VORAB = (("basis", 10, "treppe"), ("basis", 10, "weit"), ("basis", 10, "eng"), ("n20", 10, "treppe"), ("n20", 10, "weit"),
         ("rho09", 10, "treppe"), ("rho09", 10, "weit"), ("basis", 25, "weit"))
NACHTRAG_RASTER = (("basis", 10, "raster2"), ("n20", 10, "raster2"), ("rho09", 10, "raster2"), ("basis", 25, "raster5"))
NACHTRAG_STETIG = (("basis", 10), ("n20", 10), ("rho09", 10), ("basis", 2), ("basis", 25))
DREI_HILFEN = ((10, 1), (160, 1), (10, 10))
# Zellen nahe an der Grenze 0,95 - 3 Standardfehler bekommen mehr Wiederholungen (Schlüssel: Einstellung, Form, Lage, k, Verfahren, n0, b)
MEHR = {
    ("n20", "tor", "ung", 10, "R", 160, 1): 100_000,
    ("n20", "konstruiert", "ung", 10, "KN", 10, 10): 40_000,
    ("n20", "konstruiert", "ung", 10, "KN", 160, 1): 40_000,
    ("basis", "tor", "ung", 25, "R", 160, 1): 40_000,
    ("n20_rho09_gap50", "tor", "ung", 10, "KN", 10, 1): 40_000,
}


def zellen_liste():
    """Alle Zellen mit ihrer Zahl von Wiederholungen, in Rechenreihenfolge (ohne den festen Umfang, der aus einer Zelle abgeleitet wird)."""
    aus, gesehen = [], set()

    def neu(z: Z.Zelle, M=None):
        if z.schluessel in gesehen:
            return
        gesehen.add(z.schluessel)
        aus.append((z, M or MEHR.get((z.einstellung, z.form, z.lage, z.k, z.verfahren, z.n0, z.b), M_STANDARD)))

    def paar(einstellung, form, lage, k, einstellungen, normal=True, satz=0):
        for v in C.VERFAHREN:
            for n0, b in einstellungen:
                neu(Z.Zelle(einstellung, form, lage, k, v, n0, b, "tor", satz))
            if normal:
                neu(Z.Zelle(einstellung, form, lage, k, v, 10, 1, "normal", satz))

    # 1. Beispielzelle, ungünstigste Lage: volle Leiter, Falle
    voll = [(n0, b) for _, n0, b in C.HILFEN]
    paar("basis", "tor", "ung", 10, voll)
    neu(Z.Zelle("basis", "tor", "ung", 10, "teil", 10))
    # 2. die übrigen Tor-Einstellungen der ungünstigsten Lage
    for einstellung, k in C.SIEBEN:
        if (einstellung, k) != ("basis", 10) and (einstellung, k) != ("n20", 10) and (einstellung, k) != ("gap50", 10):
            paar(einstellung, "tor", "ung", k, DREI_HILFEN)
    # 3. nachträglich gewählte gestreute Lagen (Raster und stufenlos) mit zweitem Satz für Rinott
    for einstellung, k, lage in NACHTRAG_RASTER:
        paar(einstellung, "tor", lage, k, DREI_HILFEN)
        if k == 10:                          # nur die knappen Zellen bekommen einen zweiten Satz
            neu(Z.Zelle(einstellung, "tor", lage, k, "R", 10, 1, "tor", C.ZWEITSATZ))
    paar("basis", "tor", "stetig", 10, [(10, 1), (20, 1), (40, 1), (160, 1)])
    neu(Z.Zelle("basis", "tor", "stetig", 10, "R", 10, 1, "tor", C.ZWEITSATZ))
    for einstellung, k in NACHTRAG_STETIG[1:]:
        paar(einstellung, "tor", "stetig", k, [(10, 1), (20, 1)])
    # 4. vorab festgelegte gestreute Lagen
    for einstellung, k, lage in VORAB:
        paar(einstellung, "tor", lage, k, DREI_HILFEN)
    # 5. restliche Leitern (Experimente 2 und 4)
    for einstellung, form in C.E4_ZELLEN[1:]:
        paar(einstellung, form, "ung", 10, voll)
    paar("basis", "tor", "ung", 2, [(20, 1), (40, 1), (80, 1)], normal=False)
    return aus


def fest_zelle(ergebnisse: dict) -> tuple:
    """Fester Umfang wie Rinotts mittlerer Umfang (n0 = 10) an der Beispielzelle, auf ganze Läufe gerundet."""
    ref = ergebnisse[Z.Zelle("basis", "tor", "ung", 10, "R", 10).schluessel]
    n = int(round(Z.kennzahlen(ref, 10)["laeufe_je_variante"]))
    return Z.Zelle("basis", "tor", "ung", 10, "fest", n), M_STANDARD


def _teil_pfad(z: Z.Zelle) -> Path:
    return TEILE / (z.schluessel.replace("/", "__").replace("=", "") + ".json")


def _lies(pfad: Path):
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.is_file() else None


def _schreib(pfad: Path, daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    tmp.replace(pfad)


def sd_fuer(einstellung: str) -> dict:
    """Gemessene Streuungen je Einstellung (einmal rechnen, dann aus data/teile/)."""
    pfad = TEILE / f"sd_{einstellung}.json"
    d = _lies(pfad)
    if d is None:
        d = Z.streuungen(einstellung, Z.SD_PUNKTE_UNG, SD_LAEUFE_UNG)
        rest = [x for x in Z.SD_PUNKTE if x not in Z.SD_PUNKTE_UNG]
        if einstellung in ("basis", "n20", "rho09"):
            d.update(Z.streuungen(einstellung, rest, SD_LAEUFE_RASTER))
        _schreib(pfad, d)
    return d


class Speicher:
    """Zwischenspeicher der Tor-Läufe einer Portion: Verfahren und Hilfen derselben Zelle brauchen dieselben Läufe (gleiche Seeds), die
    hier nur einmal simuliert werden. Ändert keine Zahl (tests/test_daten.py vergleicht mit der Rechnung ohne Speicher)."""

    def __init__(self, wdh0: int, anzahl: int, k: int, tiefe: int = 1024, schritt: int = 64):
        self.wdh0, self.anzahl, self.k, self.tiefe, self.schritt = wdh0, anzahl, k, tiefe, schritt
        self.werte = np.empty((anzahl * k, tiefe))
        self.stand = np.zeros(anzahl * k, np.int64)

    def quelle(self, rho, N: int, seed: int):
        return _SpeicherQuelle(self, rho, N, seed)


class _SpeicherQuelle(T.TorQuelle):
    def __init__(self, speicher: Speicher, rho, N: int, seed: int):
        super().__init__(rho, N, seed)
        self.s = speicher

    def aus_start(self, start, var, j, wdh=None):
        s = self.s
        start, var, j, wdh = np.broadcast_arrays(np.asarray(start), np.asarray(var), np.asarray(j), np.asarray(wdh))
        form = start.shape
        start, var, j, wdh = start.ravel(), var.ravel().astype(np.int64), j.ravel().astype(np.int64), wdh.ravel().astype(np.int64)
        lokal = wdh - s.wdh0
        drin = (lokal >= 0) & (lokal < s.anzahl) & (j < s.tiefe)
        aus = np.empty(start.size)
        if (~drin).any():
            aus[~drin] = T.TorQuelle.aus_start(self, start[~drin], var[~drin], j[~drin], wdh[~drin])
        zelle = (lokal * s.k + var)[drin]
        jj = j[drin]
        bedarf = np.zeros(s.stand.size, np.int64)
        np.maximum.at(bedarf, zelle, jj + 1)
        neu = np.nonzero(bedarf > s.stand)[0]
        if neu.size:
            bis = np.minimum((bedarf[neu] + s.schritt - 1) // s.schritt * s.schritt, s.tiefe)
            anz = bis - s.stand[neu]
            for a in range(0, neu.size, 2_000):
                t = slice(a, a + 2_000)
                c = np.repeat(neu[t], anz[t])
                versatz = np.arange(c.size) - np.repeat(np.cumsum(anz[t]) - anz[t], anz[t])
                spalte = np.repeat(s.stand[neu[t]], anz[t]) + versatz
                w, v = s.wdh0 + c // s.k, c % s.k
                s.werte[c, spalte] = T.TorQuelle.aus_start(self, self.starts(w, v), v, spalte, w)
            s.stand[neu] = bis
        aus[drin] = s.werte[zelle, jj]
        return aus.reshape(form)


def _stand(z: Z.Zelle, M: int) -> dict:
    s = _lies(_teil_pfad(z))
    if not s or s["M_ziel"] != M:
        s = {"M_ziel": M, "z": None}
    return s


def _fertig(stand: dict) -> int:
    return stand["z"]["M"] if stand["z"] else 0


def _gruppe(z: Z.Zelle) -> tuple:
    """Zellen mit denselben Aufgaben und demselben Mess-Seed (sie benutzen dieselben Läufe)."""
    return (z.einstellung, z.form, z.lage, z.k, z.satz, z.quelle)


def rechne_gruppe(zellen: list, ende: float) -> bool:
    """Rechnet die Zellen einer Gruppe Portion für Portion weiter; True, wenn alle fertig sind, False, wenn die Zeit um ist."""
    staende = {z.schluessel: _stand(z, M) for z, M in zellen}
    M_max = max(M for _, M in zellen)
    z0 = zellen[0][0]
    for wdh0 in range(0, M_max, PORTION):
        offen = [(z, M) for z, M in zellen if _fertig(staende[z.schluessel]) == wdh0 and wdh0 < M]
        if not offen:
            continue
        if time.time() > ende:
            return False
        speicher = Speicher(wdh0, min(PORTION, M_max - wdh0), z0.k) if z0.quelle == "tor" else None
        for z, M in offen:
            sd = sd_fuer(z.einstellung) if (z.quelle == "normal" or z.form == "konstruiert") else None
            m = min(PORTION, M - wdh0)
            t = time.perf_counter()
            stand = staende[z.schluessel]
            neu = Z.messe(z, M, wdh0=wdh0, m=m, sd=sd, tor_fabrik=None if speicher is None else speicher.quelle)
            stand["z"] = Z.addiere(stand["z"], neu)
            stand["sekunden"] = round(stand.get("sekunden", 0.0) + time.perf_counter() - t, 1)
            _schreib(_teil_pfad(z), stand)
    return all(_fertig(staende[z.schluessel]) == M for z, M in zellen)


def _zeige(z: Z.Zelle) -> None:
    s = _lies(_teil_pfad(z))
    kz = Z.kennzahlen(s["z"], z.k)
    g = "-" if kz["pcs_gueltig"] is None else f"{kz['pcs_gueltig']:.4f} (n={kz['n_gueltig']})"
    print(f"{z.schluessel}: M={kz['M']} PCS {kz['pcs']:.4f}±{kz['pcs_se']:.4f} PGS {kz['pgs']:.4f}/{kz['pgs_hoechstens']:.4f} gültig {g} "
          f"Läufe/Var {kz['laeufe_je_variante']:.1f} abg {kz['abgeschnitten']}  ({s.get('sekunden', 0):.0f} s)", flush=True)


def _alle_ergebnisse():
    aus = {}
    for z, M in zellen_liste():
        s = _stand(z, M)
        if _fertig(s) == M:
            aus[z.schluessel] = s["z"]
    return aus


def rechenlauf(budget: float) -> None:
    ende = time.time() + budget
    liste = zellen_liste()
    gruppen: dict = {}
    for z, M in liste:
        gruppen.setdefault(_gruppe(z), []).append((z, M))
    for zellen in gruppen.values():
        if all(_fertig(_stand(z, M)) == M for z, M in zellen):
            continue
        if time.time() > ende:
            break
        t = time.perf_counter()
        if rechne_gruppe(zellen, ende):
            for z, _ in zellen:
                _zeige(z)
            print(f"-- Gruppe fertig ({time.perf_counter() - t:.0f} s in diesem Aufruf)", flush=True)
    offen = sum(_fertig(_stand(z, M)) != M for z, M in liste)
    if offen == 0:
        z, M = fest_zelle(_alle_ergebnisse())
        if _fertig(_stand(z, M)) == M or rechne_gruppe([(z, M)], ende + 200):
            _zeige(z)
            print("alle Zellen fertig", flush=True)
        else:
            print("noch offen: die Zelle mit festem Umfang", flush=True)
    else:
        print(f"noch offen: {offen} von {len(liste)} Zellen", flush=True)


# --- Zusammensetzen und Prüfen ------------------------------------------------------------------------------------------------------------
def pruefsumme(daten: dict) -> str:
    kern = {s: daten[s] for s in ("zellen", "sd", "meta")}
    return hashlib.sha256(json.dumps(kern, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def merge() -> None:
    erg = _alle_ergebnisse()
    liste = zellen_liste()
    fehlt = [z.schluessel for z, _ in liste if z.schluessel not in erg]
    if fehlt:
        raise SystemExit(f"{len(fehlt)} Zellen fehlen, z. B. {fehlt[:3]}")
    fz, fM = fest_zelle(erg)
    s = _lies(_teil_pfad(fz))
    if not (s and s["z"] and s["z"]["M"] == fM):
        raise SystemExit("die Zelle mit festem Umfang fehlt")
    zellen = {}
    for z, _ in liste + [(fz, fM)]:
        zaehler = erg.get(z.schluessel) or s["z"]
        eintrag = {n: (round(v, 1) if isinstance(v, float) else v) for n, v in zaehler.items()}
        if z.verfahren in ("R", "teil"):
            eintrag["h"] = round(K.rinott_h(z.k, z.n0, 1.0 - C.ALPHA), 8)
        zellen[z.schluessel] = eintrag
    sd = {e: {k: round(v, 6) for k, v in sd_fuer(e).items()} for e in C.EINSTELLUNGEN}
    meta = {"mess_seed": C.MESS_SEED, "lagen_seed": C.LAGEN_SEED, "sd_seed": C.SD_SEED, "fest_n": fz.n0,
            "wahrheit": {e: {"E": round(L.tor_basis(e)[2], 10), "delta": round(L.tor_basis(e)[3], 10)} for e in C.EINSTELLUNGEN}}
    daten = {"meta": meta, "zellen": zellen, "sd": sd}
    daten["pruefsumme"] = pruefsumme(daten)
    ZIEL.parent.mkdir(exist_ok=True)
    ZIEL.write_bytes((json.dumps(daten, ensure_ascii=False, indent=0, sort_keys=True) + "\n").encode("utf-8"))
    print(f"geschrieben: {ZIEL} ({ZIEL.stat().st_size / 1024:.0f} KB, {len(zellen)} Zellen)")


def schluessel_zu_zelle(s: str) -> Z.Zelle:
    einstellung, form, lage, k, verfahren, n0, b, quelle, satz = s.split("/")
    return Z.Zelle(einstellung, form, lage, int(k[1:]), verfahren, int(n0.split("=")[1]), int(b.split("=")[1]), quelle, int(satz[1:]))


# kleine Teilmengen, die --check neu simuliert: (Zelle, Wiederholungen); verglichen wird als Band
NACHRECHNEN = (
    (Z.Zelle("basis", "tor", "ung", 10, "R", 10), 400),
    (Z.Zelle("n20", "tor", "ung", 10, "R", 160), 600),
    (Z.Zelle("basis", "tor", "ung", 2, "KN", 10), 1_000),
    (Z.Zelle("gap50", "tor", "ung", 10, "KN", 10), 600),
    (Z.Zelle("n20", "konstruiert", "ung", 10, "KN", 10, 10), 300),
    (Z.Zelle("basis", "tor", "stetig", 10, "R", 20), 300),
    (Z.Zelle("n20", "tor", "weit", 10, "R", 10, 1, "normal"), 600),
)


def check() -> int:
    daten = json.loads(ZIEL.read_text(encoding="utf-8"))
    fehler = []
    erwartet = {z.schluessel: M for z, M in zellen_liste()}
    fz = Z.Zelle("basis", "tor", "ung", 10, "fest", daten["meta"]["fest_n"])
    erwartet[fz.schluessel] = M_STANDARD
    if set(erwartet) != set(daten["zellen"]):
        fehler.append(f"Zellen passen nicht: fehlt {sorted(set(erwartet) - set(daten['zellen']))[:3]}, "
                      f"zu viel {sorted(set(daten['zellen']) - set(erwartet))[:3]}")
    for s, e in daten["zellen"].items():
        if e["M"] != erwartet.get(s):
            fehler.append(f"{s}: M = {e['M']}")
        if not (0 <= e["pcs"] <= e["pgs"] <= e["pgs_hoechstens"] <= e["M"] and 0 <= e["pcs_gueltig"] <= e["gueltig"] <= e["M"]):
            fehler.append(f"{s}: Zähler widersprüchlich")
        z = schluessel_zu_zelle(s)
        if z.verfahren in ("R", "teil") and abs(e["h"] - K.rinott_h(z.k, z.n0, 1.0 - C.ALPHA)) > 1e-6:
            fehler.append(f"{s}: h passt nicht")
    if pruefsumme(daten) != daten["pruefsumme"]:
        fehler.append("Prüfsumme stimmt nicht")
    print(f"Form, Zähler, h und Prüfsumme: {len(daten['zellen'])} Zellen geprüft")
    for z, m in NACHRECHNEN:
        e = daten["zellen"][z.schluessel]
        voll = e["M"]
        sd = daten["sd"][z.einstellung] if (z.quelle == "normal" or z.form == "konstruiert") else None
        # die ersten m Wiederholungen der eingefrorenen Zelle (gleiche Seeds): die Quote muss im Zufallsband der vollen Zelle liegen
        neu = Z.kennzahlen(Z.messe(z, voll, wdh0=0, m=m, sd=sd), z.k)
        alt = Z.kennzahlen(e, z.k)
        band = 4.5 * Z.standardfehler(min(max(alt["pcs"], 0.02), 0.98), m)
        ok = abs(neu["pcs"] - alt["pcs"]) <= band and abs(neu["laeufe_je_variante"] / alt["laeufe_je_variante"] - 1.0) <= 0.15
        print(f"  {z.schluessel} (erste {m}): PCS {neu['pcs']:.4f} gegen {alt['pcs']:.4f}, Läufe {neu['laeufe_je_variante']:.0f} gegen "
              f"{alt['laeufe_je_variante']:.0f} {'ok' if ok else 'FEHLER'}")
        if not ok:
            fehler.append(f"{z.schluessel}: nachgerechnete Teilmenge außerhalb des Bands")
    for f in fehler:
        print("FEHLER:", f)
    print(f"GESAMT: {len(fehler)} Fehler")
    return 1 if fehler else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=0.0, help="Sekunden Rechenzeit für fehlende Zellen")
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--liste", action="store_true", help="nur die Zellen zählen")
    a = ap.parse_args()
    if a.liste:
        liste = zellen_liste()
        print(len(liste), "Zellen,", sum(M for _, M in liste), "Wiederholungen")
        return 0
    if a.budget > 0:
        rechenlauf(a.budget)
    if a.merge:
        merge()
    if a.check:
        return check()
    return 0


if __name__ == "__main__":
    sys.exit(main())
