# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Wenn die Ergebnisse schief sind - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Rinott und KN sagen zu, unter k Varianten mit mindestens 95 % die beste zu wählen, wenn sie mindestens δ vorn liegt - bewiesen für normalverteilte Läufe. Am einzelnen Abfertigungstor
(M/M/1) sind die Läufe rechtsschief. Die Demo zeigt, wo die Quote darunter liegt, wo nicht, welche Hilfen gemessen wurden und was sie kosten.

Lauffähig mit: streamlit run app.py
"""

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas as pd
import streamlit as st

import slf_constants as C
import slf_evaluation as ev
import slf_lagen as L
from slf_format import anteil, anteil_neben_marke, faktor, ganz, kurz, quote_se, stellen_neben_marke, zahl
from slf_layout import dunkles_design, kopf_css
from slf_pdf_export import erstelle_pdf
from slf_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)
from slf_visualization import build_exp2, build_hilfen, build_histogramm, build_lauf, build_streubild, build_zweipunkt

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wenn die Ergebnisse schief sind – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _lauf(settings):
    return ev.ein_lauf(settings)


@st.cache_data(show_spinner=False)
def _einzellaeufe(N, rho, seed):
    return ev.einzellauf_daten(N, rho, seed)


@st.cache_data(show_spinner=False)
def _live(zelle, seed):
    return ev.live_quote(zelle, seed)


@st.cache_data(show_spinner=False)
def _zweipunkt(pa, gap, n0, h):
    return ev.zweipunkt(pa, gap, n0, h)


def _tabelle(df):
    st.dataframe(df, hide_index=True, width="stretch")


def _q(kz, feld="pcs"):
    """Quote mit Standardfehler für Tabellen."""
    se = {"pcs": "pcs_se", "pgs": "pgs_se", "pcs_gueltig": "pcs_gueltig_se"}[feld]
    return "–" if kz is None or kz[feld] is None else quote_se(kz[feld], kz[se], stellen_neben_marke(kz[feld]))


def _einstellung_kurz(einstellung, k=None):
    N, rho, gap = C.EINSTELLUNGEN[einstellung]
    text = f"N = {N}, ρ = {kurz(rho)}, δ = {kurz(100 * gap)} %"
    return text if k is None else text + f", k = {k}"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in slf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("⏳ Wenn die Ergebnisse schief sind")
st.markdown(
    """
Wer unter mehreren Varianten die beste sucht und jede nur an **verrauschten Läufen** sieht, kann mit **Rinott** oder **KN** rechnen: Beide sagen zu, mit mindestens
95 % die beste zu wählen, **wenn sie mindestens δ vorn liegt**. Bewiesen ist das für **normalverteilte** Läufe. An einem einzelnen Abfertigungstor sind die Läufe
**rechtsschief**. Wo liegt die Quote dann darunter, wo nicht, und was kostet eine Hilfe? Unten folgen fünf Experimente, der Abschnitt **🚧 Wo die Annahmen enden** und
der Expander **📐 Mathematische Formulierung**.
"""
)

N_B, RHO_B, E_B, DELTA_B = L.tor_basis(C.BASIS)

with st.expander("So funktioniert die Messung", expanded=True):
    st.markdown(
        f"""
1. **Das Tor** ist eine **M/M/1-Warteschlange**: Lkw kommen zufällig an (im Mittel einer je Zeiteinheit), eine Abfertigung dauert exponentialverteilt mit dem Mittel ρ (zugleich die Auslastung). Zu Beginn ist das Tor leer.
2. **Ein Lauf** ist die mittlere Wartezeit der ersten N Lkw. **Kleiner ist besser.** Eine **Variante** ist eine mittlere Abfertigungsdauer.
3. **Ziel** ist der Erwartungswert dieses **endlichen** Laufs, nicht die Wartezeit im Gleichgewicht: Für N = {N_B} und ρ = {kurz(RHO_B)} sind es {zahl(E_B, 3)}, im Gleichgewicht {zahl(ev.gleichgewicht(RHO_B), 3)}. Die Wahrheit ist **exakt** berechnet (Rekursion über die Zahl der Lkw, die ein ankommender vorfindet).
4. **δ** ist hier 20 % (in zwei Einstellungen 50 %) der wahren Wartezeit der besten, in der Beispielzelle {zahl(DELTA_B, 4)}. **PCS** (probability of correct selection): Wahrscheinlichkeit, die beste zu wählen. **PGS(δ)** (probability of good selection): Wahrscheinlichkeit, eine Variante **weniger als δ** hinter der besten zu wählen. Liegen alle anderen mindestens δ zurück, sind beide dieselbe Zahl.
5. **Unter der Zusage** heißt hier: gemessene Quote unter 95 % **minus 3 Standardfehler**. Eine Quote knapp darunter ohne diesen Abstand heißt **an der Marke**. Urteile stützen sich auf **vorgerechnete** Zellen mit mindestens 20 000 Wiederholungen aus **frisch simulierten** Läufen. Wo die Zusage nur in einem Teil der Aufgaben gilt, wird die PCS nur über diese Aufgaben beurteilt (je nach Zelle ab {ganz(ev.kleinste_teilgueltige_anzahl())} Aufgaben); wie viele es sind, steht im Urteil.
"""
    )
    _tabelle(pd.DataFrame(
        [("Rinott", "zweistufig: erste Stufe mit n0 Läufen je Variante, daraus der Umfang N der Variante, dann Wahl nach dem Mittel aller Läufe", "für normale Läufe: PCS, wenn die beste mindestens δ vorn liegt, und PGS(δ) in jeder Lage"),
         ("KN (Kim und Nelson)", "streicht fortlaufend Varianten, die nach der ersten Stufe immer klarer zurückliegen", "für normale Läufe: nur die PCS, wenn die beste mindestens δ vorn liegt"),
         ("größeres n0", "dasselbe Verfahren mit mehr Läufen in der ersten Stufe (bis 160)", "für schiefe Läufe keine; hier gemessen"),
         ("Mittel aus b Läufen (Batching)", "eine Beobachtung ist das Mittel aus b Läufen, die erste Stufe hat 10 solcher Beobachtungen", "für schiefe Läufe keine; hier gemessen"),
         ("Stichprobenteilung (Experiment 3)", "die erste Stufe bestimmt nur den Umfang N; gewählt wird mit N neuen Läufen", "hier keine; gemessen"),
         ("fester Umfang (Experiment 3 und 5)", "jede Variante gleich viele Läufe, größtes Mittel; die passende Zahl kennt man vorher nicht", "keine"),
         ("Normal-Kontrolle", "dieselben Aufgaben mit normalverteilten Läufen gleicher Mittel und Streuungen, immer mit n0 = 10 und einzelnen Läufen: prüft, ob die Abweichung von der Normalverteilung den Unterschied macht", "Vergleich"),
         ("konstruierte Form (Experiment 4)", "**keine** Warteschlange für die beste: Sie ist normal mit einem Viertel der Streuung, die anderen sind Tor-Läufe", "Vergleich")],
        columns=["Verfahren oder Vergleich", "was es tut", "Zusage"]))
    _tabelle(pd.DataFrame(
        [(C.LAGE_NAMEN["ung"], "alle anderen genau δ hinter der besten (least favorable configuration)", "Hauptfall"),
         (C.LAGE_NAMEN["treppe"], "die anderen liegen δ, 2δ, 3δ, … zurück", "vorab festgelegt"),
         (C.LAGE_NAMEN["weit"], "je Aufgabe gezogen aus den Achteln δ/8 bis 5δ; manche Gegner liegen näher als δ", "vorab festgelegt"),
         (C.LAGE_NAMEN["eng"], "ebenso aus δ/8 bis 2δ", "vorab festgelegt"),
         (C.LAGE_NAMEN["raster2"], "alle Gegner aus den neun Achteln von δ bis 2δ; jeder liegt mit 1/9 genau δ zurück", "nachträglich"),
         (C.LAGE_NAMEN["raster5"], "ebenso aus den 33 Achteln von δ bis 5δ, hier mit 25 Varianten", "nachträglich"),
         (C.LAGE_NAMEN["stetig"], "alle Gegner stufenlos zwischen δ und 2δ", "nachträglich")],
        columns=["Lage", "Abstände der anderen Varianten", "wann festgelegt"]))
    st.caption("„Vorab“ und „nachträglich“: Nach den Aufzeichnungen zu einer früheren Rechnung mit anderem Zufallsgenerator standen die vorab festgelegten Lagen "
               "vor deren erstem Messlauf fest; die nachträglichen wurden erst nach dessen Sicht ausgewählt. Aus diesem Repo ist diese Reihenfolge nicht "
               "nachprüfbar. Alle Zahlen dieser Demo sind neu gemessen; diese Neumessung ändert nichts daran, wie die Lagen ausgewählt wurden.")

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Beispielzelle: eine Auswahl (oben) und Experiment 2**")
    st.caption(f"Tor mit {N_B} Lkw je Lauf, beste Auslastung {kurz(RHO_B)}, δ = 20 %.")
    lage = st.selectbox("Lage", C.LAGEN_SEITE, format_func=lambda x: C.LAGE_NAMEN[x], key="lage_wahl")
    if lage in C.K_FEST:
        st.caption(f"Diese Lage ist nur mit k = {C.K_FEST[lage]} Varianten gerechnet.")
    else:
        seed_widget("k_wahl")
        merke("k_wahl", st.select_slider("Varianten k", C.K_WERTE, key="k_wahl"))
    st.radio("Verfahren", C.VERFAHREN, format_func=lambda x: C.VERFAHREN_NAMEN[x], key="verfahren_wahl", horizontal=True)
    st.select_slider("n0: Läufe je Variante in der ersten Stufe", C.N0_WERTE, key="n0_wahl")
    st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Zufalls-Seed ziehen", width="stretch", on_click=randomize_seed)

sync_query_params()

settings = ev.Settings(lage=wert("lage_wahl"), k=int(wert("k_wahl")), n0=int(wert("n0_wahl")), verfahren=wert("verfahren_wahl"),
                       seed=int(wert("seed_input")))
name_verfahren = C.VERFAHREN_NAMEN[settings.verfahren]

# --- Primäransicht: eine Auswahl ------------------------------------------------------------------------------------------------------------
st.markdown("## 🎯 Eine Auswahl")
st.caption(f"{name_verfahren}, {C.LAGE_NAMEN[settings.lage]}, k = {settings.k_wirksam}, n0 = {settings.n0}. Wartezeiten, kleiner ist besser; die beste "
           f"wartet im Erwartungswert {zahl(E_B, 4)}.")
with st.spinner("Eine Auswahl wird simuliert …"):
    lauf = _lauf(settings)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Gewählt", lauf.namen[lauf.wahl], delta="die beste" if lauf.ist_beste else ("gute Wahl" if lauf.ist_gut else "keine gute Wahl"),
          delta_color="off")
abstand = float(lauf.ueberschuss[lauf.wahl])
m2.metric("Wahre Wartezeit der gewählten", zahl(lauf.wahr[lauf.wahl], 4), delta="beste" if lauf.ist_beste else f"+{zahl(abstand, 2)}·δ zur besten",
          delta_color="off")
m3.metric("Läufe in dieser Auswahl", ganz(lauf.N.sum()), delta="über alle Varianten", delta_color="off")
if lauf.h is not None:
    m4.metric("Rinotts h", zahl(lauf.h, 3), delta=f"k = {settings.k_wirksam}, n0 = {settings.n0}", delta_color="off")
else:
    m4.metric("Längste Variante", ganz(lauf.N.max()), delta="Läufe bis zum Ende", delta_color="off")
kind, text = ev.verdict_lauf(lauf.namen[lauf.wahl], lauf.ist_beste, lauf.ist_gut, abstand, lauf.namen[lauf.erste])
getattr(st, kind)(text)
st.plotly_chart(build_lauf(lauf), width="stretch", key="lauf_chart")
st.caption("Strich: wahre Wartezeit; offener Kreis: Mittel der ersten Stufe mit ± einer Streuung S eines Laufs; Punkt: Mittel aller Läufe der Variante (rot: "
           "gewählt, grün: die beste). Grünes Band: weniger als δ hinter der besten. Unten die Läufe je Variante"
           + (" (Rinott: erste Stufe plus Nachsimulation nach S)." if settings.verfahren == "R" else " (KN: bis zum Ausscheiden bzw. Ende)."))
with st.expander("Zahlen dieser Auswahl"):
    _tabelle(pd.DataFrame({
        "Variante": lauf.namen,
        "Auslastung ρ": [zahl(v, 4) for v in lauf.rho],
        "wahre Wartezeit": [zahl(v, 4) for v in lauf.wahr],
        "Mittel erste Stufe": [zahl(v, 3) for v in lauf.mittel1],
        "S erste Stufe": [zahl(v, 3) for v in lauf.s1],
        "Läufe": [ganz(v) for v in lauf.N],
        "Mittel aller Läufe": [zahl(v, 3) for v in lauf.mittel],
        "gewählt": ["✓" if i == lauf.wahl else "" for i in range(settings.k_wirksam)],
    }))
if st.button("📄 PDF erstellen", key="pdf_knopf"):
    einstellungen = [("Lage", C.LAGE_NAMEN[settings.lage]), ("Verfahren", name_verfahren), ("Varianten", str(settings.k_wirksam)),
                     ("n0", str(settings.n0)), ("Zufalls-Seed", str(settings.seed))]
    zusatz = ["Vorgerechnet zu dieser Einstellung: " + ev.verdikt_experiment2(settings, ev.live_wiederholungen(ev.zelle_von(settings)))[1]]
    st.session_state["pdf"] = (settings, erstelle_pdf("Wenn die Ergebnisse schief sind", einstellungen, lauf, zusatz))
if st.session_state.get("pdf") and st.session_state["pdf"][0] == settings:
    st.download_button("📥 PDF herunterladen", st.session_state["pdf"][1], file_name="schiefe-laeufe.pdf", mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Experiment 1: wie schief ist ein Lauf? ------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 1: Wie schief ist ein Lauf?")
st.markdown(f"Live: {ganz(C.E1_LAEUFE)} frisch simulierte Läufe **einer** Variante mit dem Zufalls-Seed der Seitenleiste. Daneben je {C.E1_N0} aufeinanderfolgende "
            "Läufe als eine **erste Stufe**: Wie hängen ihr Mittel und ihre Streuung S zusammen? Innerhalb eines Laufs hängen die Wartezeiten aufeinanderfolgender "
            "Lkw voneinander ab; die Läufe selbst sind unabhängig. Was die Abhängigkeit innerhalb eines Laufs für Konfidenzintervalle bedeutet, zeigt "
            "[output-analysis-demo](https://github.com/sebastian-hanisch/output-analysis-demo).")
e1a, e1b = st.columns(2)
e1_N = e1a.select_slider("Lkw je Lauf N", C.E1_N_WERTE, key="e1_N")
e1_rho = e1b.select_slider("Auslastung ρ", C.E1_RHO_WERTE, key="e1_rho", format_func=kurz)
with st.spinner("Läufe werden simuliert …"):
    d1 = _einzellaeufe(int(e1_N), float(e1_rho), settings.seed)
w1, w2, w3, w4 = st.columns(4)
w1.metric("Mittelwert (simuliert)", zahl(d1["mittel"], 3), delta=f"exakt {zahl(d1['wahr'], 3)}", delta_color="off")
w2.metric("Median (simuliert)", zahl(d1["median"], 3), delta="halb so viele darunter wie darüber", delta_color="off")
w3.metric("Streuung eines Laufs", zahl(d1["streuung"], 3), delta="Standardabweichung", delta_color="off")
w4.metric("Schiefe", zahl(d1["schiefe"], 1), delta="Normalverteilung: 0", delta_color="off")
g1, g2 = st.columns(2)
g1.plotly_chart(build_histogramm(d1), width="stretch", key="e1_hist")
g2.plotly_chart(build_streubild(d1), width="stretch", key="e1_streu")
kind, text = ev.verdict_schiefe(d1["schiefe"], d1["mittel"], d1["median"], len(d1["werte"]))
getattr(st, kind)(text)
kind, text = ev.verdict_kopplung(d1["rangkorrelation"], C.KOPPLUNG_SCHWELLE, d1["s_unten"], d1["s_oben"], d1["anteil_beide_unten"], d1["stufen"], d1["n0"])
getattr(st, kind)(text)
st.caption(f"Die Schwelle {kurz(C.KOPPLUNG_SCHWELLE)} für die Rangkorrelation (Spearman) ist eine Setzung. Das Streubild zeigt die ersten 2 000 Stufen; "
           "der gestrichelte Strich ist der Median der Mittel. Dass diese Kopplung der Grund für verfehlte Quoten ist, ist damit nicht gezeigt.")

st.markdown("---")

# --- Experiment 2: hält die Zusage? ----------------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 2: Hält die Zusage?")
st.markdown(f"Hier gelten die Einstellungen der Seitenleiste: **{name_verfahren}**, {C.LAGE_NAMEN[settings.lage]}, k = {settings.k_wirksam}, n0 = {settings.n0}. "
            "Das Urteil stützt sich auf die **vorgerechnete** Zelle; die Live-Rechnung darunter ist nur eine Stichprobe dazu.")
kind, text = ev.verdikt_experiment2(settings, ev.live_wiederholungen(ev.zelle_von(settings)))
getattr(st, kind)(text)
zelle2 = ev.zelle_von(settings)
kz2, normal2 = ev.mit_normal(zelle2)
if kz2 is not None:
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("PCS (vorgerechnet)", anteil_neben_marke(kz2["pcs"]), delta=f"Standardfehler {zahl(100 * kz2['pcs_se'], 2)} Punkte", delta_color="off")
    a2.metric("Normaldaten (n0 = 10)", anteil_neben_marke(normal2["pcs"]) if normal2 else "–", delta="gleiche Mittel und Streuungen", delta_color="off")
    a3.metric("PGS(δ) (vorgerechnet)", anteil_neben_marke(kz2["pgs"]), delta="weniger als δ hinter der besten", delta_color="off")
    a4.metric("Läufe je Variante", ganz(kz2["laeufe_je_variante"]), delta=f"aus {ganz(kz2['M'])} Wiederholungen", delta_color="off")
with st.spinner("Live-Wiederholungen (etwa 1 bis 2 Sekunden) …"):
    live = _live(zelle2, settings.seed)
st.markdown(f"**Live** mit dem Zufalls-Seed der Seitenleiste, {ganz(live['M'])} frische Wiederholungen: PCS **{quote_se(live['pcs'], live['pcs_se'])}**, "
            f"PGS(δ) {quote_se(live['pgs'], live['pgs_se'])}, {ganz(live['laeufe_je_variante'])} Läufe je Variante. "
            f"Der Standardfehler (±, in Prozentpunkten) ist so groß, dass eine Quote nahe 95 % damit nicht sicher von 95 % zu trennen ist; bei teuren "
            "Einstellungen rechnet die App weniger Wiederholungen, damit sie reagiert.")
kurve = ev.exp2_kurve(settings)
if kurve["R"] or kurve["KN"]:
    st.plotly_chart(build_exp2(kurve, settings.n0, settings.verfahren), width="stretch", key="e2_kurve")
    st.caption("Vorgerechnete Quoten dieser Lage über n0 mit ± 3 Standardfehlern; Rauten: Normaldaten mit n0 = 10; gestrichelt 95 %. Gezeigt sind nur "
               "vorgerechnete n0.")

st.markdown("#### Ungünstigste Lage: sieben Tor-Einstellungen")
sieben = ev.sieben_zeilen()
_tabelle(pd.DataFrame([{
    "Einstellung": _einstellung_kurz(z["einstellung"], z["k"]),
    "Rinott, n0 = 10": _q(z["R", "n0=10"]),
    "KN, n0 = 10": _q(z["KN", "n0=10"]),
    "Normaldaten Rinott / KN": f"{anteil(z['R', 'normal']['pcs'])} / {anteil(z['KN', 'normal']['pcs'])}",
    "Läufe je Variante Rinott / KN": f"{ganz(z['R', 'n0=10']['laeufe_je_variante'])} / {ganz(z['KN', 'n0=10']['laeufe_je_variante'])}",
} for z in sieben]))
anz_r = sum(ev.unter(z["R", "n0=10"]["pcs"], z["R", "n0=10"]["pcs_se"]) for z in sieben)
anz_kn = sum(ev.unter(z["KN", "n0=10"]["pcs"], z["KN", "n0=10"]["pcs_se"]) for z in sieben)
st.markdown(f"Mit n0 = 10 liegt Rinott in **{anz_r} von {len(sieben)}** Einstellungen unter der Zusage, KN in **{anz_kn} von {len(sieben)}**.")

st.markdown("#### Gestreute Lagen: vorab festgelegt")
vorab = ev.vorab_zeilen()
befund = ev.vorab_befund()
_tabelle(pd.DataFrame([{
    "Zelle": _einstellung_kurz(z["einstellung"], z["k"]) + ", " + C.LAGE_NAMEN[z["lage"]].split(" (")[0],
    "Rinott: PCS, wenn gültig (Anzahl)": f"{_q(z['R'], 'pcs_gueltig')} ({ganz(z['R']['n_gueltig'])})",
    "KN: PCS, wenn gültig (Anzahl)": f"{_q(z['KN'], 'pcs_gueltig')} ({ganz(z['KN']['n_gueltig'])})",
    "Rinott: PGS(δ), alle": anteil(z["R"]["pgs"]),
    "Rinott: PCS über alle (Normaldaten)": f"{anteil(z['R']['pcs'])} ({anteil(z['R_normal']['pcs'])})",
} for z in vorab]))
st.markdown("**Vorab-Befund:** " + ev.vorab_satz(befund))

st.markdown("#### Gestreute Lagen: nachträglich ausgewählt")
st.markdown("Nach Sicht eines ersten Messlaufs wurden nur noch Aufgaben gezogen, in denen **alle** Gegner mindestens δ zurückliegen (dort ist die PCS zugesagt "
            "und gleich der PGS(δ)). Die stufenlose Ziehung wurde zusätzlich gerechnet, weil im Achtelraster δ bis 2δ bei k = 10 mit "
            f"{anteil(1 - (8 / 9) ** 9, 0)} Wahrscheinlichkeit mindestens ein Gegner **genau** bei δ liegt.")
nach = ev.nachtrag_zeilen()
_tabelle(pd.DataFrame([{
    "Zelle": _einstellung_kurz(z["einstellung"], z["k"]),
    "Lage": C.LAGE_NAMEN[z["lage"]].replace(" (nachträglich)", ""),
    "Rinott, n0 = 10": _q(z["R"]),
    "zweiter Satz": _q(z["R_zweit"]),
    "KN, n0 = 10": _q(z["KN"]),
    "Rinott, n0 = 20": _q(z["R20"]),
    "Normaldaten Rinott": anteil(z["R_normal"]["pcs"]),
} for z in nach]))
st.markdown("**Nachtrags-Befund:** " + ev.nachtrag_satz(ev.nachtrag_befund(nach)))
basis_raster = nach[0]["R"]
st.caption("„Zweiter Satz“: dieselbe Zelle mit neu gezogenen Aufgaben und Läufen (nur wo gerechnet). In der Rasterzelle der ersten Zeile zählt „weniger als δ“ "
           f"einen Gegner genau bei δ als falsche Wahl (PGS(δ) {anteil(basis_raster['pgs'])}); mit „höchstens δ“ wären es {anteil(basis_raster['pgs_hoechstens'])}. "
           "Die PCS ist davon nicht berührt. In keiner dieser Zellen ist n0 = 20 eine Zusage.")

st.markdown("---")

# --- Experiment 3: die Falle ---------------------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 3: Die Falle: „Dann nimm die erste Stufe nicht zur Wahl.“")
st.markdown("Naheliegender Gedanke: Die schiefe erste Stufe verfälscht das Mittel; dann soll sie nur den Umfang bestimmen und die Wahl mit **neuen** Läufen "
            "treffen (**Stichprobenteilung**). Vorgerechnet an der Beispielzelle, ungünstigste Lage, Rinott mit n0 = 10; andere Einstellungen sind nicht "
            "gemessen.")
f3 = ev.falle_zellen()
_tabelle(pd.DataFrame([
    {"Variante der Wahl": "Rinott (erste Stufe zählt mit)", "PCS": _q(f3["basis"]), "Läufe je Variante": ganz(f3["basis"]["laeufe_je_variante"])},
    {"Variante der Wahl": "Rinott mit Stichprobenteilung", "PCS": _q(f3["teil"]), "Läufe je Variante": ganz(f3["teil"]["laeufe_je_variante"])},
    {"Variante der Wahl": f"fester Umfang {f3['fest_n']} (Rinotts Mittel) – braucht eine Zahl, die man vorher nicht kennt; keine Zusage",
     "PCS": _q(f3["fest"]), "Läufe je Variante": ganz(f3["fest"]["laeufe_je_variante"])},
]))
kind, text = ev.verdict_falle(f3["basis"], f3["teil"])
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 4: Hilfen und Preis ----------------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 4: Hilfen und ihr Preis")
st.markdown("Ungünstigste Lage, k = 10, vorgerechnet. **Hilfe** heißt: mehr Läufe in der ersten Stufe oder Beobachtungen aus Mitteln von b Läufen. "
            "Gezählt werden **rohe** Läufe (bei Mitteln aus b alle b). Keine Hilfe ist eine Zusage.")
h1, h2, h3 = st.columns(3)
e4_zelle = h1.selectbox("Zelle", [f"{e}|{f}" for e, f in C.E4_ZELLEN], format_func=lambda x: C.E4_ZELLE_NAMEN[x], key="e4_zelle")
e4_verfahren = h2.radio("Verfahren", C.VERFAHREN, format_func=lambda x: C.VERFAHREN_NAMEN[x], key="e4_verfahren", horizontal=True)
e4_hilfe = h3.selectbox("Hilfe", [h for h, _, _ in C.HILFEN], format_func=lambda x: C.HILFE_NAMEN[x], key="e4_hilfe")
zeilen4 = ev.e4_zeilen(e4_zelle)
kind, text = ev.verdikt_experiment4(e4_zelle, e4_verfahren, e4_hilfe)
getattr(st, kind)(text)
if e4_zelle.endswith("konstruiert"):
    st.caption("Konstruierte Form: Die beste ist **keine** Warteschlange, sondern normalverteilt mit ihrem wahren Mittel und einem Viertel der Streuung; die neun "
               "anderen sind Tor-Läufe.")
st.plotly_chart(build_hilfen(zeilen4, e4_hilfe), width="stretch", key="e4_chart")
with st.expander("Alle Werte dieser Zelle"):
    _tabelle(pd.DataFrame([{
        "Verfahren": C.VERFAHREN_NAMEN[z["verfahren"]], "Hilfe": C.HILFE_NAMEN[z["hilfe"]], "PCS": _q(z["kz"]),
        "Wiederholungen": ganz(z["kz"]["M"]), "rohe Läufe je Variante": ganz(z["kz"]["laeufe_je_variante"]), "Faktor gegen n0 = 10": faktor(z["faktor"]),
    } for z in zeilen4]))
st.markdown("**Wo die Hilfen reichen und wo nicht** (ungünstigste Lage, n0 = 160 bzw. Mittel aus 10 Läufen): " + ev.hilfen_satz(ev.hilfen_befund(sieben)))
preis = ev.preis_zusammenfassung()
st.markdown(
    "**Der Preis** (nur n0 = 160 und Mittel aus 10 Läufen) in den sieben Tor-Einstellungen der ungünstigsten Lage: "
    + ev.preis_satz(preis) + " " + ev.preis_gestreut_satz(preis)
)

st.markdown("---")

# --- Experiment 5: zwei Werte, exakt ---------------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 5: Zwei Werte, exakt")
st.markdown(f"**Konstruiert, nicht das Tor:** Ein Lauf ist 0 (glatt) oder {C.STAU_WERT} (Stau). A hat seltener Stau als B, A ist die beste, δ ist genau der wahre "
            "Abstand. Hier lässt sich Rinott **ohne Zufall** abzählen. Sieht B in der ersten Stufe keinen Stau, ist S² = 0: B bekommt keinen weiteren Lauf und "
            "behält das Mittel 0.")
z1, z2, z3, z4 = st.columns(4)
e5_pa = z1.slider("Stauanteil von A in %", *bounds("e5_pa"), step=C.E5_SCHRITT, key="e5_pa")
e5_gap = z2.slider("B hat öfter Stau (Prozentpunkte)", *bounds("e5_gap"), step=C.E5_SCHRITT, key="e5_gap")
e5_n0 = z3.select_slider("n0", C.E5_N0_WERTE, key="e5_n0")
e5_h = z4.select_slider("h", C.E5_H_WERTE, key="e5_h", format_func=lambda x: C.E5_H_NAMEN[x])
with st.spinner("Exakte Abzählung (wenige Sekunden) …"):
    d5 = _zweipunkt(int(e5_pa) / 100, int(e5_gap) / 100, int(e5_n0), e5_h)
y1, y2, y3, y4 = st.columns(4)
y1.metric("Rinott: PCS (exakt)", anteil_neben_marke(d5["pcs"], stellen=2), delta=f"{ganz(d5['laeufe'])} Läufe je Variante", delta_color="off")
y2.metric("mit Stichprobenteilung", anteil_neben_marke(d5["pcs_teil"], stellen=2), delta=f"{ganz(d5['laeufe_teil'])} Läufe je Variante", delta_color="off")
y3.metric(f"fest {d5['n_fest']} je Variante", anteil_neben_marke(d5["pcs_fest"], stellen=2), delta="keine Zusage", delta_color="off")
y4.metric("obere Schranke ohne Teilung", anteil_neben_marke(d5["schranke"], stellen=2), delta=f"h = {zahl(d5['h'], 4)}", delta_color="off")
kind, text = ev.verdict_zweipunkt(d5["pcs"], d5["schranke"], d5["n0"], e5_h == "rinott")
getattr(st, kind)(text)
e5a, e5b = st.columns([3, 2])
e5a.plotly_chart(build_zweipunkt(d5), width="stretch", key="e5_chart")
e5b.markdown("**Wie viele Läufe eine Variante bekommt** (aus den Staus ihrer ersten Stufe)")
e5b.dataframe(pd.DataFrame([{"Staus in der ersten Stufe": t["staus"], "Wahrscheinlichkeit A": anteil(t["p_a"]), "Wahrscheinlichkeit B": anteil(t["p_b"]),
                             "Läufe insgesamt": ganz(t["laeufe"])} for t in d5["tabelle"]]), hide_index=True, width="stretch")
st.markdown(f"**Schranke in drei Zeilen:** Mit Wahrscheinlichkeit (1 − {kurz(100 * d5['p_b'])} %)^{d5['n0']} = {anteil((1 - d5['p_b']) ** d5['n0'])} sieht B "
            f"keinen Stau und behält das Mittel 0. Besser als 0 kann A nicht sein; gleichauf ist A nur, wenn es selbst keinen Stau sieht "
            f"({anteil((1 - d5['p_a']) ** d5['n0'])}, dann entscheidet der Münzwurf). Also PCS ≤ {anteil_neben_marke(d5['schranke'], stellen=2)}, für jedes h und jedes δ "
            "(nicht mit Stichprobenteilung, dort wählt eine neue Stichprobe).")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Normale Läufe** | Genau das fehlt hier: Der Satz sagt für schiefe Läufe nichts zu. Gemessen ist nur dieses eine Tor (dazu die konstruierten Formen); Verteilungen mit schweren Tails und andere Verfahren, die die Streuung nachschätzen, sind nicht gemessen. Das Bootstrap-Verfahren von Lee und Nelson, das keine Normalverteilung annimmt, ist nur asymptotisch zugesagt. Zusagen bei endlichem Umfang ohne Normalannahme gibt es mit Zusatzwissen, etwa wenn die Werte in bekannten Grenzen liegen. | - |
| **Unabhängige Läufe** | Hier sind die Läufe unabhängig; die Abhängigkeit **innerhalb** eines Laufs ist kein Problem der Auswahl. Wer aus einem langen Lauf Blöcke schneidet, braucht eine Analyse der Ausgabe. | [output-analysis-demo](https://github.com/sebastian-hanisch/output-analysis-demo) |
| **Das richtige Ziel** | Zugesagt (und hier gemessen) wird etwas über den endlichen Lauf ab leerem Tor, nicht über die Wartezeit im Gleichgewicht. | [mm1-queue-demo](https://github.com/sebastian-hanisch/mm1-queue-demo) |
| **Das richtige Eingabemodell** | Ankünfte und Abfertigungen sind genau wie simuliert. Falsch geschätzte Raten sind nicht gemessen. | [eingabemodell-auswahl-demo](https://github.com/sebastian-hanisch/eingabemodell-auswahl-demo) |
| **Eine Kennzahl, keine Nebenbedingung** | Wer zugleich eine Grenze einhalten muss (etwa wenige lange Wartende), braucht ein anderes Verfahren. | [auswahl-nebenbedingung-demo](https://github.com/sebastian-hanisch/auswahl-nebenbedingung-demo) |
| **Mehrstufige Anlage** | Für eine Anlage mit mehreren Stufen und Kosten je 8-Stunden-Schicht ist die PCS-Zusage hier **nicht gemessen**. | - |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Tor.** M/M/1 mit Ankunftsrate 1 und mittlerer Abfertigungsdauer $\rho$, leerer Start. $W_n$ ist die Wartezeit des $n$-ten Lkw vor seiner Abfertigung; es gilt die Lindley-Rekursion mit Abfertigungsdauer $S_n$ und Zwischenankunftszeit $A_{n+1}$

$$W_{n+1} = \max\left(0,\ W_n + S_n - A_{n+1}\right), \qquad W_1 = 0$$

Ein Lauf ist $Y = \tfrac1N \sum_{n=1}^{N} W_n$.

**Wahrheit.** Findet ein Lkw $L$ Lkw vor, ist seine Wartezeit eine Summe von $L$ unabhängigen Exponentialzahlen mit Mittel $\rho$. Mit $g_n(L) = P(\text{Lkw } n \text{ findet } L \text{ vor})$ ist

$$E[Y] = \frac{\rho}{N} \sum_{n=1}^{N} \sum_{L \ge 0} L\, g_n(L)$$

und $g_{n+1}$ folgt aus $g_n$: Nach der Ankunft sind $m = L+1$ Lkw da; bis zur nächsten Ankunft ist jedes Ereignis mit $p = 1/(1+\rho)$ ein Abgang, also gehen $i < m$ Lkw mit Wahrscheinlichkeit $p^i(1-p)$ ab und alle $m$ mit $p^m$.

**Aufgabe.** $k$ Varianten mit $E[Y_i] = \mu_i$, gesucht das kleinste $\mu_i$ (intern wird der Ertrag $-Y$ maximiert). $\delta$ ist 20 % bzw. 50 % von $\mu$ der besten.

**Rinott** (je Variante unabhängige, normalverteilte Läufe angenommen): erste Stufe $n_0$ Läufe, Stichprobenvarianz $S_i^2$, dann

$$N_i = \max\left(n_0, \left\lceil \left(\frac{h\,S_i}{\delta}\right)^2 \right\rceil\right)$$

und gewählt wird das kleinste Gesamtmittel. $h$ löst mit $\nu = n_0-1$, der $\chi^2_\nu$-Dichte $f_\nu$ und der Standardnormalverteilungsfunktion $\Phi$

$$\int_0^\infty \left[ \int_0^\infty \Phi\!\left(\frac{h}{\sqrt{\nu\,(1/x + 1/y)}}\right) f_\nu(x)\,dx \right]^{k-1} f_\nu(y)\,dy = 0{,}95$$

**KN:** $\eta = \tfrac12\left[(2\alpha/(k-1))^{-2/(n_0-1)} - 1\right]$, $h^2 = 2\eta(n_0-1)$, $S_{il}^2$ die Varianz der Differenzen der ersten Stufe. Bei $r$ Beobachtungen scheidet $i$ aus, wenn für ein verbliebenes $l$ der Vorsprung von $l$ größer ist als

$$W_{il}(r) = \max\left\{0,\ \frac{\delta}{2r}\left(\frac{h^2 S_{il}^2}{\delta^2} - r\right)\right\}$$

KN endet, sobald eine Variante übrig ist. Sind alle Grenzen zwischen den verbliebenen null und trotzdem mehrere übrig, liegen sie exakt gleichauf; dann endet KN ebenfalls, und unter ihnen entscheidet der Zufall (so hier festgelegt).

**Stichprobenteilung:** $N_i$ wie bei Rinott, gewählt wird mit dem Mittel von $N_i$ **neuen** Läufen. **Mittel aus $b$ Läufen:** jede Beobachtung ist das Mittel aus $b$ Läufen; $n_0 = 10$ Beobachtungen in der ersten Stufe.

**Zwei Werte:** Ein Lauf ist $0$ oder $w$, mit Wahrscheinlichkeit $p_A < p_B$ für $w$, $\delta = w(p_B - p_A)$. Sieht die erste Stufe $m$ Staus, ist $S^2 = w^2 m(n_0-m)/(n_0(n_0-1))$. Ohne Stichprobenteilung gilt für jedes $h$ und $\delta$

$$\mathrm{PCS} \le 1 - (1-p_B)^{n_0}\left(1 - \tfrac12 (1-p_A)^{n_0}\right)$$

**Maß.** Unter der Zusage heißt $\hat p < 0{,}95 - 3\sqrt{\hat p(1-\hat p)/M}$ bei $M$ Wiederholungen.

**Literatur.** Rinott (1978): Original nicht eingesehen. Rinott und KN in der Fassung von Kim und Nelson, „Recent Advances in Ranking and Selection“, Winter Simulation Conference 2007; dort (§3.1) auch der Einwand, dass Mittel über viele Rohwerte je Lauf Nichtnormalität meist unproblematisch machen (hier ist jeder Lauf ein Mittel über viele Lkw und trotzdem schief). Zusage der guten Wahl von Rinott: Eckman und Henderson, „Guarantees on the Probability of Good Selection“, Winter Simulation Conference 2018, Abschnitt 3.2; Zusagen bei endlichem Umfang über Konzentrationsungleichungen, wenn die Werte in bekannten Grenzen liegen oder sub-gaußsch mit bekannter Schranke sind: dort Abschnitt 3.1. Ohne einschränkende Annahme über die Verteilungsklasse gibt es keine Zusage der besten Wahl mit endlichem erwarteten Aufwand: Glynn und Juneja, „Selecting the best system and multi-armed bandits“, arXiv 1507.04564, zeigen das, auch mit Indifferenzzone, für Klassen, in denen es zu jeder Verteilung bei beliebig kleinem Kullback-Leibler-Abstand eine mit beliebig höherem Mittel in derselben Klasse gibt („KL right dense“); als Beispiel nennen sie Verteilungen mit nach oben unbeschränktem Träger und endlichem p-ten Moment (p ≥ 1). Der unbeschränkte Träger allein genügt dafür nicht (eingesehen: Zusammenfassung, Teile der Einleitung, Definitionen 1 bis 3, Theorem 1). Verteilungsfreier Weg mit nur asymptotischer Zusage: Lee und Nelson, „Bootstrap Ranking & Selection Revisited“, Winter Simulation Conference 2014 (eingesehen: Abschnitte 1 bis 5 und Teile von 6).
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
