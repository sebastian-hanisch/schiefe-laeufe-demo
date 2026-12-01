"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.
Gezeigt werden immer Wartezeiten (kleiner ist besser), nie die intern verwendeten Erträge."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import slf_constants as C
from slf_format import kurz, zahl


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_lauf(lauf):
    """Oben: wahre Wartezeit (Strich) mit δ-Band, erste Stufe (Kreis, Balken: ± eine Streuung S) und Gesamtmittel; unten: Läufe je Variante."""
    namen = lauf.namen
    beste = float(lauf.wahr.min())
    farben = [C.COLOR_CHOSEN if i == lauf.wahl else (C.COLOR_BEST if i == 0 else C.COLOR_OTHER) for i in range(len(namen))]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.68, 0.32], vertical_spacing=0.07)
    fig.add_hrect(y0=beste, y1=beste + lauf.delta, fillcolor=C.COLOR_BAND, line_width=0, layer="below", row=1, col=1)
    fig.add_trace(go.Scatter(x=namen, y=lauf.wahr, mode="markers", name="wahre Wartezeit",
                             marker=dict(symbol="line-ew-open", size=18, line=dict(width=3), color=C.COLOR_BEST),
                             hovertemplate="%{x}: wahr %{y:.3f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=namen, y=lauf.mittel1, mode="markers", name="erste Stufe: Mittel ± S",
                             error_y=dict(type="data", array=lauf.s1, color="rgba(130,130,130,0.55)", thickness=1),
                             marker=dict(symbol="circle-open", size=9, color=C.COLOR_OTHER),
                             hovertemplate="%{x}: erste Stufe %{y:.3f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=namen, y=lauf.mittel, mode="markers", name="Mittel aller Läufe (rot: gewählt)", marker=dict(size=10, color=farben),
                             hovertemplate="%{x}: alle Läufe %{y:.3f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Bar(x=namen, y=lauf.N, marker_color=farben, name="Läufe", showlegend=False, hovertemplate="%{x}: %{y} Läufe<extra></extra>"),
                  row=2, col=1)
    fig.update_yaxes(title_text="Wartezeit", row=1, col=1)
    fig.update_yaxes(title_text="Läufe", row=2, col=1)
    fig.update_xaxes(type="category")
    return _base(fig, 520)


def build_histogramm(daten, bins: int = 60):
    """Verteilung der Läufe (Dichte) mit der Normalkurve gleichen Mittels und gleicher Streuung."""
    x = daten["werte"]
    oben = float(np.quantile(x, 0.995))
    kanten = np.linspace(0.0, oben, bins + 1)
    h, _ = np.histogram(x, kanten)
    dichte = h / (x.size * np.diff(kanten))
    mitte = (kanten[:-1] + kanten[1:]) / 2.0
    gx = np.linspace(daten["mittel"] - 3 * daten["streuung"], oben, 200)
    gy = np.exp(-0.5 * ((gx - daten["mittel"]) / daten["streuung"]) ** 2) / (daten["streuung"] * np.sqrt(2 * np.pi))
    fig = go.Figure()
    fig.add_trace(go.Bar(x=np.round(mitte, 4), y=np.round(dichte, 4), name="simulierte Läufe", marker_color=C.COLOR_RINOTT,
                         width=float(kanten[1] - kanten[0]), hovertemplate="Wartezeit %{x:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=np.round(gx, 4), y=np.round(gy, 4), mode="lines", name="Normalverteilung, gleiches Mittel und gleiche Streuung",
                             line=dict(color=C.COLOR_NORMAL, width=2, dash="dot")))
    fig.add_vline(x=daten["mittel"], line=dict(color=C.COLOR_CHOSEN, width=2))
    fig.add_vline(x=daten["median"], line=dict(color=C.COLOR_BEST, width=2, dash="dash"))
    fig.add_annotation(x=daten["mittel"], y=1.0, yref="paper", text="Mittel", showarrow=False, xanchor="left", font=dict(color=C.COLOR_CHOSEN))
    fig.add_annotation(x=daten["median"], y=0.9, yref="paper", text="Median", showarrow=False, xanchor="right", font=dict(color=C.COLOR_BEST))
    fig.update_xaxes(title_text="mittlere Wartezeit eines Laufs (bis zum 99,5-%-Quantil gezeigt)")
    fig.update_yaxes(title_text="Dichte")
    return _base(fig, 360)


def build_streubild(daten, punkte: int = 2000):
    """Erste Stufen: Mittel gegen Streuung S."""
    m, s = daten["stufen_mittel"][:punkte], daten["stufen_s"][:punkte]
    fig = go.Figure(go.Scattergl(x=np.round(m, 4), y=np.round(s, 4), mode="markers", marker=dict(size=4, color=C.COLOR_RINOTT, opacity=0.5),
                                 hovertemplate="Mittel %{x:.2f}, S %{y:.2f}<extra></extra>", name="erste Stufen", showlegend=False))
    fig.add_vline(x=float(np.median(daten["stufen_mittel"])), line=dict(color="gray", width=1, dash="dash"))
    fig.update_xaxes(title_text=f"Mittel der ersten Stufe ({daten['n0']} Läufe)")
    fig.update_yaxes(title_text="Streuung S der ersten Stufe")
    return _base(fig, 360)


def build_exp2(kurve, n0_aktuell, verfahren):
    """Vorgerechnete PCS über n0 (beide Verfahren) mit ±3 Standardfehlern, Normal-Kontrolle bei n0 = 10."""
    fig = go.Figure()
    farben = {"R": C.COLOR_RINOTT, "KN": C.COLOR_KN}
    for v in C.VERFAHREN:
        if not kurve[v]:
            continue
        xs = [str(n) for n, _ in kurve[v]]
        werte = [100 * kz["pcs"] for _, kz in kurve[v]]
        fig.add_trace(go.Scatter(x=xs, y=werte, mode="lines+markers", name=C.VERFAHREN_NAMEN[v],
                                 line=dict(color=farben[v], width=3 if v == verfahren else 2),
                                 error_y=dict(type="data", array=[300 * kz["pcs_se"] for _, kz in kurve[v]], thickness=1),
                                 hovertemplate=C.VERFAHREN_NAMEN[v] + ", n0 = %{x}: %{y:.1f} %<extra></extra>"))
        if v in kurve["normal"]:
            fig.add_trace(go.Scatter(x=["10"], y=[100 * kurve["normal"][v]["pcs"]], mode="markers",
                                     name=f"Normaldaten, {C.VERFAHREN_NAMEN[v]}", marker=dict(symbol="diamond-open", size=11, color=farben[v]),
                                     hovertemplate="Normaldaten, n0 = 10: %{y:.1f} %<extra></extra>"))
    fig.add_hline(y=95.0, line=dict(color="gray", dash="dash", width=1))
    xs_alle = [str(n) for n in C.N0_WERTE]
    if str(n0_aktuell) in xs_alle:
        fig.add_vline(x=xs_alle.index(str(n0_aktuell)), line=dict(color="rgba(228,87,86,0.45)", width=1))
    fig.update_xaxes(title_text="n0 (Läufe der ersten Stufe)", type="category", categoryorder="array", categoryarray=xs_alle)
    fig.update_yaxes(title_text="PCS in %")
    return _base(fig, 360)


def build_hilfen(zeilen, hilfe_aktuell):
    """Quote (links) und rohe Läufe je Variante (rechts) je Hilfe und Verfahren."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("PCS (± 3 Standardfehler)", "rohe Läufe je Variante"), horizontal_spacing=0.12)
    namen = [h for h, _, _ in C.HILFEN]
    anzeige = [h if h != "keine" else "n0=10" for h in namen]
    farben = {"R": C.COLOR_RINOTT, "KN": C.COLOR_KN}
    for v in C.VERFAHREN:
        zv = [z for z in zeilen if z["verfahren"] == v]
        fig.add_trace(go.Scatter(x=anzeige, y=[100 * z["kz"]["pcs"] for z in zv], mode="markers", name=C.VERFAHREN_NAMEN[v],
                                 marker=dict(size=10, color=farben[v]),
                                 error_y=dict(type="data", array=[300 * z["kz"]["pcs_se"] for z in zv], thickness=1),
                                 hovertemplate=C.VERFAHREN_NAMEN[v] + ", %{x}: %{y:.1f} %<extra></extra>"), row=1, col=1)
        fig.add_trace(go.Bar(x=anzeige, y=[z["kz"]["laeufe_je_variante"] for z in zv], name=C.VERFAHREN_NAMEN[v], marker_color=farben[v],
                             showlegend=False, hovertemplate=C.VERFAHREN_NAMEN[v] + ", %{x}: %{y:.0f} Läufe<extra></extra>"), row=1, col=2)
    fig.add_hline(y=95.0, line=dict(color="gray", dash="dash", width=1), row=1, col=1)
    idx = namen.index(hilfe_aktuell)
    for col in (1, 2):
        fig.add_vline(x=idx, line=dict(color="rgba(228,87,86,0.45)", width=1), row=1, col=col)
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=anzeige)
    fig.update_layout(barmode="group")
    return _base(fig, 380)


def build_zweipunkt(d):
    """PCS exakt: Rinott, mit Stichprobenteilung, fester Umfang, und die obere Schranke."""
    namen = ["Rinott", "mit Stichprobenteilung", f"fest {d['n_fest']} je Variante"]
    werte = [d["pcs"], d["pcs_teil"], d["pcs_fest"]]
    fig = go.Figure(go.Bar(x=namen, y=[100 * w for w in werte], marker_color=[C.COLOR_RINOTT, C.COLOR_KN, C.COLOR_OTHER],
                           text=[zahl(100 * w, 1) + " %" for w in werte], textposition="outside", hovertemplate="%{x}: %{y:.2f} %<extra></extra>",
                           showlegend=False))
    fig.add_hline(y=95.0, line=dict(color="gray", dash="dash", width=1))
    fig.add_hline(y=100 * d["schranke"], line=dict(color=C.COLOR_CHOSEN, width=2, dash="dot"))
    fig.add_annotation(x=0, y=100 * d["schranke"], text=f"Schranke ohne Teilung: {kurz(100 * d['schranke'], 1)} %", showarrow=False,
                       yshift=10, font=dict(color=C.COLOR_CHOSEN), bgcolor="rgba(255,255,255,0.7)")
    unten = max(0.0, min(100 * min(werte + [d["schranke"]]) - 8.0, 80.0))
    fig.update_yaxes(title_text="PCS in %", range=[unten, 104])
    return _base(fig, 340)
