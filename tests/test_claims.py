"""Jede Zahl der README (und die festen Angaben der App): Gemessenes aus der eingefrorenen Tabelle, Exaktes neu gerechnet.

Die Formulierungen werden aus den Werten gebildet und müssen wörtlich in der README stehen. An den zwei knappsten Zellen (Rinott mit n0 = 160 bei
N = 20; KN mit Mitteln aus 10 Läufen in der konstruierten Form bei N = 20) hängt keine Prüfung auf "unter der Zusage", nur ein Band um den Wert."""

from pathlib import Path

import pytest

import slf_constants as C
import slf_evaluation as ev
import slf_make_tables as MT
import slf_mm1 as T
import slf_zellen as Z
import slf_zweipunkt as ZP
from slf_format import anteil, anteil_neben_marke, faktor, ganz, zahl
from slf_lagen import tor_basis

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
FLACH = " ".join(README.split())                       # Zeilenumbrüche zählen nicht


def steht(*stuecke):
    for s in stuecke:
        assert " ".join(s.split()) in FLACH, s


def w(einstellung="basis", form="tor", lage="ung", k=10, verfahren="R", n0=10, b=1, quelle="tor", satz=0):
    kz = ev.werte(Z.Zelle(einstellung, form, lage, k, verfahren, n0, b, quelle, satz))
    assert kz is not None
    return kz


def q(kz):
    return anteil(kz["pcs"])


def qs(kz):
    return f"{anteil(kz['pcs'])} ± {zahl(100 * kz['pcs_se'], 2)}"


def unter(kz):
    return ev.unter(kz["pcs"], kz["pcs_se"])


def test_alle_zellen_haben_mindestens_20000_wiederholungen():
    t = ev.tabellen()["zellen"]
    assert len(t) == 264 and min(e["M"] for e in t.values()) == 20_000 and max(e["M"] for e in t.values()) == 100_000
    steht("264 Zellen", "(40 000 bis 100 000)")


def test_wahrheit_und_gleichgewicht():
    N, rho, E, delta = tor_basis("basis")
    assert (N, rho) == (100, 0.7)
    steht(f"sind es {zahl(E, 3)}, im Gleichgewicht {zahl(ev.gleichgewicht(rho), 3)}", f"in der Beispielzelle {zahl(delta, 4)}")
    assert sum(1 for g in C.EINSTELLUNGEN.values() if g[2] == 0.5) == 2
    from slf_lagen import rho_zu_ueberschuss
    assert rho_zu_ueberschuss("basis", 9.0) < 1.0 < rho_zu_ueberschuss("n20", 9.0)          # Treppen reichen bis über Auslastung 1


def test_kernaussage():
    r, k = w(), w(verfahren="KN")
    steht(f"trifft in der ungünstigsten Lage Rinott {q(r)} und KN {q(k)} statt 95 %",
          f"in der Beispielzelle bei {q(w(quelle='normal'))} (Rinott) und {q(w(verfahren='KN', quelle='normal'))} (KN)")
    assert unter(r) and unter(k)
    for v in ("R", "KN"):
        for n0, b in ((160, 1), (10, 10)):
            assert not unter(w(verfahren=v, n0=n0, b=b))                 # die zwei Hilfen in der Beispielzelle


def test_sieben_einstellungen():
    zeilen = ev.sieben_zeilen()
    for z in zeilen:
        N, rho, gap = C.EINSTELLUNGEN[z["einstellung"]]
        r, k = z["R", "n0=10"], z["KN", "n0=10"]
        kn_text = qs(k) + (" (40 000)" if k["M"] == 40_000 else "")
        marke = " (Beispielzelle)" if (z["einstellung"], z["k"]) == ("basis", 10) else ""
        steht(f"| N = {N}, ρ = {str(rho).replace('.', ',')}, δ = {round(100 * gap)} %, k = {z['k']}{marke} | {qs(r)} | {kn_text} | "
              f"{ganz(r['laeufe_je_variante'])} / {ganz(k['laeufe_je_variante'])} |")
        assert unter(r) and unter(k), z
        assert not unter(z["R", "normal"]) and not unter(z["KN", "normal"])
    rs = [z["R", "n0=10"]["pcs"] for z in zeilen]
    ks = [z["KN", "n0=10"]["pcs"] for z in zeilen]
    steht(f"Rinott ({anteil(min(rs))} bis {anteil(max(rs))}) und KN ({anteil(min(ks))} bis {anteil(max(ks))})",
          f"(k = 2: {q(w(k=2))} und {q(w(k=2, verfahren='KN'))})",
          f"In der Beispielzelle (ungünstigste Lage) wuchs der Fehlbetrag mit der Zahl der Varianten, gemessen bei k = 2 / 10 / 25 (Rinott {q(w(k=2))} / "
          f"{q(w())} / {q(w(k=25))}; KN {q(w(k=2, verfahren='KN'))} / {q(w(verfahren='KN'))} / {q(w(k=25, verfahren='KN'))})")
    for v in ("R", "KN"):
        assert w(k=2, verfahren=v)["pcs"] > w(verfahren=v)["pcs"] > w(k=25, verfahren=v)["pcs"]


def test_leiter_beispielzelle():
    for name, n0, b in C.HILFEN:
        r, k = w(n0=n0, b=b), w(verfahren="KN", n0=n0, b=b)
        titel = {"keine": "n0 = 10", "b=5": "Mittel aus 5", "b=10": "Mittel aus 10", "b=20": "Mittel aus 20"}.get(name, f"n0 = {n0}")
        steht(f"| {titel} | {q(r)} / {ganz(r['laeufe_je_variante'])} | {q(k)} / {ganz(k['laeufe_je_variante'])} |")
    leiter = [w(n0=n0) for n0 in (20, 40, 80)]
    assert all(unter(x) for x in leiter)
    steht(f"auch mit n0 = 20 bis 80 darunter ({q(leiter[0])} bis {q(leiter[2])})", f"KN mit n0 = 80 nicht mehr ({q(w(verfahren='KN', n0=80))})")
    assert not unter(w(verfahren="KN", n0=80))


def test_konstruierte_form():
    a, b = w(form="konstruiert", verfahren="KN"), w(form="konstruiert", verfahren="KN", n0=80)
    steht(f"KN mit n0 = 10 bei {q(a)} und noch mit n0 = 80 bei {q(b)}")
    assert unter(a) and unter(b)
    k160 = w("n20", "konstruiert", verfahren="KN", n0=160)
    k10 = w("n20", "konstruiert", verfahren="KN", b=10)
    steht(f"(n0 = 160: {q(k160)}, Mittel aus 10: {q(k10)}, je {ganz(k160['M'])} Wiederholungen)")
    assert unter(k160) and k160["M"] == k10["M"] == 40_000
    assert 0.936 <= k10["pcs"] <= 0.948                                   # knappe Zelle: nur ein Band
    steht(f"jetzt klar darunter ({q(k10)}, früher nur 0,3 Standardfehler jenseits der Grenze)")


def test_vorab_festgelegte_lagen():
    namen = {"treppe": "Treppe", "weit": "weit", "eng": "eng"}
    zeilen = ev.vorab_zeilen()
    for z in zeilen:
        N, rho, _ = C.EINSTELLUNGEN[z["einstellung"]]
        r, k = z["R"], z["KN"]
        steht(f"| N = {N}, ρ = {str(rho).replace('.', ',')}, k = {z['k']}, {namen[z['lage']]} | {anteil(r['pcs_gueltig'])} ({ganz(r['n_gueltig'])}) | "
              f"{anteil(k['pcs_gueltig'])} ({ganz(k['n_gueltig'])}) | {anteil(r['pgs'])} |")
    befund = ev.vorab_befund()
    assert befund["verletzungen"] == [] and befund["zellen"] == 8 and befund["teilgueltig"] == 5
    assert befund["wenige_R"] == befund["wenige_KN"]
    steht(f"({ganz(befund['wenige_R'][0])} bis {ganz(befund['wenige_R'][1])} von 20 000 Wiederholungen)",
          f"In zwei Zellen liegt eine zugesagte Quote nominell unter 95 % (kleinste {anteil(min(v[5] for v in befund['nominell']))})")
    assert len(befund["nominell_zellen"]) == 2
    diff = sorted((100 * (z["R_normal"]["pcs"] - z["R"]["pcs"]), z["lage"], z) for z in zeilen)
    groesste = diff[-1][2]
    assert diff[-1][1] == "eng"
    steht(f"liegt sie in den acht Lagen {zahl(diff[0][0], 1)} bis {zahl(diff[-1][0], 1)} Prozentpunkte unter der Normal-Kontrolle (am größten bei „eng“: "
          f"{anteil(groesste['R']['pcs'])} gegen {anteil(groesste['R_normal']['pcs'])})")


def test_nachtraegliche_lagen():
    zeilen = ev.nachtrag_zeilen()
    namen = {"raster2": "Raster δ bis 2δ", "raster5": "Raster δ bis 5δ", "stetig": "stufenlos δ bis 2δ"}
    for z in zeilen:
        N, rho, _ = C.EINSTELLUNGEN[z["einstellung"]]
        zweit = "–" if z["R_zweit"] is None else q(z["R_zweit"])
        r20 = "–" if z["R20"] is None else q(z["R20"])
        steht(f"| N = {N}, ρ = {str(rho).replace('.', ',')}, k = {z['k']} | {namen[z['lage']]} | {q(z['R'])} | {zweit} | {q(z['KN'])} | {r20} | "
              f"{q(z['R_normal'])} |")
        assert not unter(z["R_normal"]) and not unter(z["KN_normal"])
    b = ev.nachtrag_befund(zeilen)
    assert b["raster2_R"] == (2, 3) and b["raster2_KN"] == (0, 3) and b["stetig_R"] == (3, 5) and b["stetig_KN"] == (0, 5)
    assert b["stetig_R20"] == (0, 5) and not unter(b["raster5_R"])
    r2 = {z["einstellung"]: z for z in zeilen if z["lage"] == "raster2"}
    st = {(z["einstellung"], z["k"]): z for z in zeilen if z["lage"] == "stetig"}
    for e in ("basis", "n20"):
        assert unter(r2[e]["R"]) and unter(r2[e]["R_zweit"])
    assert not unter(r2["rho09"]["R"]) and not unter(r2["rho09"]["R_zweit"])
    assert unter(st["basis", 10]["R"]) and unter(st["basis", 10]["R_zweit"])
    assert [k for k, z in st.items() if not unter(z["R"])] == [("rho09", 10), ("basis", 2)]
    lo, hi = b["stetig_R_spanne"]
    lo20, hi20 = b["stetig_R20_spanne"]
    steht(f"in zwei von drei Tor-Zellen darunter ({q(r2['basis']['R'])} und {q(r2['n20']['R'])}",
          f"mit neu gezogenen Aufgaben und Läufen {q(r2['basis']['R_zweit'])} und {q(r2['n20']['R_zweit'])}",
          f"bei ρ = 0,9 nicht ({q(r2['rho09']['R'])})", f"δ bis 5δ mit k = 25: nicht darunter ({q(b['raster5_R'])})",
          f"in drei darunter ({anteil(lo)} bis {anteil(hi)}; N = 100, ρ = 0,7: {q(st['basis', 10]['R'])}, auch mit neuem Satz "
          f"{q(st['basis', 10]['R_zweit'])}), bei ρ = 0,9 und bei k = 2 nicht ({q(st['rho09', 10]['R'])} und {q(st['basis', 2]['R'])})",
          f"Mit n0 = 20 in keiner der fünf ({anteil(lo20)} bis {anteil(hi20)})")
    raster = r2["basis"]["R"]
    steht(f"(PGS(δ) {anteil(raster['pgs'])}); mit „höchstens δ“ wären es {anteil(raster['pgs_hoechstens'])}")


def test_gestreut_ist_kleiner_als_unguenstig():
    """Alle gestreuten Quoten mit n0 = 10, in denen die Zusage gilt (PCS bei gültiger Zusage für Rinott und KN, PGS(δ) für Rinott), liegen
    über der ungünstigsten Lage derselben Einstellung."""
    for v in ("R", "KN"):
        for z in ev.nachtrag_zeilen():
            assert z[v]["pcs"] > w(z["einstellung"], k=z["k"], verfahren=v)["pcs"], z
        for z in ev.vorab_zeilen():
            assert z[v]["pcs_gueltig"] > w(z["einstellung"], k=z["k"], verfahren=v)["pcs"], z
    for z in ev.nachtrag_zeilen() + ev.vorab_zeilen():
        assert z["R"]["pgs"] > w(z["einstellung"], k=z["k"])["pcs"], z
    steht("liegen bei Rinott und bei KN über der ungünstigsten Lage derselben Einstellung, ebenso Rinotts PGS(δ)",
          "lag mit n0 = 10 jede zugesagte Quote höher als in der ungünstigsten Lage derselben Einstellung")


def test_kernaussage_zu_den_vorab_lagen():
    """Verletzungen einer Zusage nur nachträglich; die zwei kleinsten Aufgabenzahlen und die kleinste PCS über alle Aufgaben stehen dabei."""
    zeilen = ev.vorab_zeilen()
    anzahlen = sorted({z["R"]["n_gueltig"] for z in zeilen if z["R"]["n_gueltig"] < z["R"]["M"]})
    kleinste_alle = min(z[v]["pcs"] for z in zeilen for v in ("R", "KN"))
    assert ev.vorab_befund()["verletzungen"] == []
    assert any(ev.unter(z["R"]["pcs"], z["R"]["pcs_se"]) for z in ev.nachtrag_zeilen())
    steht(f"teils nur {ganz(anzahlen[0])} bzw. {ganz(anzahlen[1])} Aufgaben", f"bei nur {ganz(anzahlen[0])} bzw. {ganz(anzahlen[1])} gültigen Aufgaben",
          f"(kleinste {anteil(kleinste_alle)})")
    assert ev.kleinste_teilgueltige_anzahl() == anzahlen[0] == 103


def test_welche_hilfen_gestreut_gerechnet_sind():
    """Ehrliche Grenzen: welche Hilfen (n0, Blockmittel) in welchen gestreuten Zellen gerechnet sind, aus den Zellschlüsseln gelesen."""
    gerechnet = {}
    for schluessel in ev.tabellen()["zellen"]:
        e, form, lage, k, v, n0, b, quelle, satz = schluessel.split("/")
        if quelle != "tor" or lage == "ung" or (n0, b) == ("n0=10", "b=1"):
            continue
        gerechnet.setdefault((n0, b), set()).add((e, int(k[1:]), lage))
    gestreut = set(C.VORAB_ZELLEN) | set(C.NACHTRAG_RASTER)
    assert set(gerechnet) == {("n0=20", "b=1"), ("n0=40", "b=1"), ("n0=160", "b=1"), ("n0=10", "b=10")}
    assert gerechnet["n0=10", "b=10"] == gestreut
    assert gerechnet["n0=160", "b=1"] == gestreut | {("basis", 10, "stetig")}
    assert gerechnet["n0=40", "b=1"] == {("basis", 10, "stetig")}
    assert gerechnet["n0=20", "b=1"] == {(e, k, "stetig") for e, k in C.NACHTRAG_STETIG}
    steht("Mittel aus 10 Läufen ist gestreut nur in den vorab festgelegten Zellen und im Raster gerechnet, n0 = 160 dort und außerdem stufenlos in der "
          "Beispielzelle. Stufenlos sind sonst nur n0 = 20 (alle fünf Zellen) und n0 = 40 (nur Beispielzelle) gerechnet.")


def test_hilfen():
    n20 = w("n20", n0=160)
    k25 = w(k=25, n0=160)
    assert 0.941 <= n20["pcs"] <= 0.949 and n20["M"] == 100_000          # knappe Zelle: nur ein Band
    assert ev.an_der_marke(k25["pcs"], k25["pcs_se"]) and k25["M"] == 40_000
    k25_text = anteil_neben_marke(k25["pcs"])
    steht(f"(N = 20: {q(n20)} bei {ganz(n20['M'])} Wiederholungen)", f"bei k = 25 ist es an der Marke ({k25_text} bei {ganz(k25['M'])}",
          f"mit 40 000 Wiederholungen {k25_text}, an der Marke")
    zeilen = ev.sieben_zeilen()
    hb = ev.hilfen_befund(zeilen)
    assert [x[:2] for x in hb["R", "n0=160"]["unter"] if x[:2] != ("n20", 10)] == []
    assert hb["R", "b=10"]["unter"] == hb["KN", "n0=160"]["unter"] == hb["KN", "b=10"]["unter"] == []
    kleinste = hb["R", "b=10"]["kleinste"]
    assert kleinste[:2] == ("n20", 10)
    steht(f"(kleinste Quote {anteil(kleinste[2]['pcs'], 2)}, N = 20)")


def test_preis():
    p = ev.preis_zusammenfassung()
    m = p["max"]
    assert (m["einstellung"], m["verfahren"], m["hilfe"]) == ("gap50", "KN", "n0=160")
    steht(f"das {faktor(p['min']['faktor'])}-Fache bis **{faktor(m['faktor'])}-Fache** der Läufe von n0 = 10",
          f"{ganz(m['ref'])} → {ganz(m['hilfe_laeufe'])} Läufe je Variante")
    tief = p["min"]
    assert (tief["einstellung"], tief["k"], tief["verfahren"], tief["hilfe"]) == ("basis", 25, "R", "n0=160")
    assert tief["marke"] and not m["marke"] and {f["hilfe"] for f in p["faelle"]} == {"n0=160", "b=10"}
    steht(f"Das {faktor(tief['faktor'])}-Fache: Rinott, n0 = 160, k = 25; dort liegt die Quote an der Marke, nominell unter 95 % "
          f"({anteil_neben_marke(tief['pcs'])})")
    # die übrigen Stufen der Leiter liegen außerhalb dieser Spanne, deshalb steht die Einschränkung auf die zwei Hilfen im Satz
    alle = []
    for e, k in C.SIEBEN:
        for v in C.VERFAHREN:
            ref = w(e, k=k, verfahren=v)
            for name, n0, b in C.HILFEN[1:]:
                kz = ev.werte(Z.Zelle(e, "tor", "ung", k, v, n0, b))
                if kz is not None and unter(ref) and not unter(kz):
                    alle.append(kz["laeufe_je_variante"] / ref["laeufe_je_variante"])
    assert min(alle) < tief["faktor"] and max(alle) > m["faktor"]
    assert p["gestreut_zellen"] == 2
    (a, b), (c, d) = p["gestreut_n160"], p["gestreut_b10"]
    steht(f"kosteten n0 = 160 das {faktor(a)}- bis {faktor(b)}-Fache, Mittel aus 10 das {faktor(c)}- bis {faktor(d)}-Fache")


def test_falle_teilung():
    f = ev.falle_zellen()
    a, t, fest = f["basis"], f["teil"], f["fest"]
    anteil_weg = (t["pcs"] - a["pcs"]) / (0.95 - a["pcs"])
    steht(f"**{q(a)} → {q(t)}** mit Stichprobenteilung ({ganz(a['laeufe_je_variante'])} → {ganz(t['laeufe_je_variante'])} Läufe je Variante)",
          f"verschwinden {zahl(100 * anteil_weg, 0)} %", f"Ein fester Umfang von {f['fest_n']} (Rinotts Mittel) träfe {q(fest)}")
    assert unter(a) and unter(t) and t["pcs"] > a["pcs"] and not unter(fest)
    assert f["fest_n"] == round(a["laeufe_je_variante"])
    assert t["laeufe_je_variante"] == pytest.approx(a["laeufe_je_variante"] + 10, abs=0.01)


def test_einzellauf_und_kopplung():
    d = ev.einzellauf_daten(100, 0.7, C.DEFAULT_SEED)
    steht(f"Schiefe {zahl(d['schiefe'], 1)}, Mittel {zahl(d['mittel'], 3)}, Median {zahl(d['median'], 3)}, Streuung {zahl(d['streuung'], 3)}",
          f"Rangkorrelation {zahl(d['rangkorrelation'], 2)}", f"Median bei {zahl(d['s_unten'], 2)} in der Hälfte mit dem kleineren Mittel",
          f"bei {zahl(d['s_oben'], 2)} in der anderen")
    assert C.KOPPLUNG_SCHWELLE == 0.5 and d["rangkorrelation"] > 0.5
    alle = {(N, rho): ev.einzellauf_daten(N, rho, C.DEFAULT_SEED)["rangkorrelation"] for N in C.E1_N_WERTE for rho in C.E1_RHO_WERTE}
    darunter = {k: v for k, v in alle.items() if v < 0.5}
    assert len(alle) == 30 and list(darunter) == [(500, 0.5)] and 0.45 < darunter[500, 0.5] < 0.5
    steht("Über die 30 Einstellungen der Regler (N = 20 bis 500, ρ = 0,5 bis 0,95) liegt die Korrelation in 29 über der Schwelle", "darunter (0,48)")


def test_zwei_werte():
    h = ZP.rinott_h_zwei(10)
    p, laeufe = ZP.pcs_exakt(10, h, 0.1, 0.2)
    p8, l8 = ZP.pcs_exakt(10, 8.0, 0.1, 0.2)
    pt, lt = ZP.pcs_exakt(10, h, 0.1, 0.2, teilung=True)
    n_fest = round(laeufe)
    steht(f"| n0 = 10, Rinott (h = {zahl(h, 4)}) | {zahl(p, 3)} | {zahl(laeufe, 1)} |", f"| n0 = 10, h = 8 | {zahl(p8, 3)} | {ganz(l8)} |",
          f"| n0 = 10, Stichprobenteilung | {zahl(pt, 3)} | {zahl(lt, 1)} |",
          f"| fester Umfang {n_fest} (keine Zusage) | {zahl(ZP.pcs_fest(n_fest, 0.1, 0.2), 3)} | {n_fest} |")
    werte = [ZP.pcs_exakt(n0, ZP.rinott_h_zwei(n0), 0.1, 0.2) for n0 in (20, 40, 80)]
    steht("| n0 = 20 / 40 / 80 | " + " / ".join(zahl(a, 3) for a, _ in werte) + " | " + " / ".join(zahl(b, 1) for _, b in werte) + " |")
    s = ZP.schranke(10, 0.1, 0.2)
    steht(f"(mit {anteil(0.8 ** 10)})", f"= {zahl(s, 3)} bei n0 = 10")
    assert next(n for n in range(10, 300) if ZP.pcs_fest(n, 0.1, 0.2) >= 0.95) == 68
    steht("wäre 68")


def test_fruehere_rechnungen_gegen_neue_werte():
    steht(f"Beispielzelle {q(w(verfahren='KN'))} (früher 89,5 %)")
    letzte = w("n20_rho09_gap50", verfahren="KN")
    steht(f"ist mit 40 000 Wiederholungen {q(letzte)} (früher 94,4 %")
    assert letzte["M"] == 40_000 and unter(letzte)


def test_erzeuger_angaben():
    assert MT.SD_LAEUFE_UNG == 2_000_000 and MT.SD_LAEUFE_RASTER == 400_000
    steht("je 400 000 bzw. 2 000 000 Läufe mit eigenem Seed")
    assert len({C.MESS_SEED, C.LAGEN_SEED, C.SD_SEED}) == 3
    assert T.BLOCK == 32_768


def test_preis_satz_der_app():
    p = ev.preis_zusammenfassung()
    satz = ev.preis_satz(p)
    assert f"**{faktor(p['max']['faktor'])}-Fache**" in satz and f"das {faktor(p['min']['faktor'])}-Fache" in satz
    assert satz.count("an der Marke") == 1 and anteil_neben_marke(p["min"]["pcs"]) in satz and "diese zwei Hilfen" in satz
    ohne = dict(p, min=dict(p["min"], marke=False))
    assert "an der Marke" not in ev.preis_satz(ohne)
    beide = dict(p, max=dict(p["max"], marke=True))
    assert ev.preis_satz(beide).count("an der Marke") == 2


def test_app_feste_angaben():
    quelle = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "20 % (in zwei Einstellungen 50 %)" in quelle and "mindestens 20 000 Wiederholungen" in quelle
    assert "1/9" in quelle and "33 Achteln" in quelle
    assert len(range(C.RASTER["raster2"][0], C.RASTER["raster2"][1] + 1)) == 9
    assert len(range(C.RASTER["raster5"][0], C.RASTER["raster5"][1] + 1)) == 33
