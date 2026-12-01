"""PDF der Primäransicht (eine Auswahl), mit fpdf2 und den Kernschriften. Zeichen außerhalb von Latin-1 werden ersetzt."""

from fpdf import FPDF

from slf_format import ganz, zahl

ERSATZ = {"δ": "delta", "σ": "sigma", "α": "alpha", "ρ": "rho", "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'",
          "’": "'", "€": "EUR", "≤": "<=", "≥": ">=", "→": "->", "…": "...", "·": "*", "−": "-", "±": "+/-"}


def latin1(text: str) -> str:
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def erstelle_pdf(titel: str, einstellungen: list[tuple[str, str]], lauf, zusatz: list[str]) -> bytes:
    """lauf: slf_evaluation.Lauf; zusatz: weitere Sätze (zum Beispiel das Urteil der vorgerechneten Zelle)."""
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, latin1(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for name, wert in einstellungen:
        pdf.cell(0, 6, latin1(f"{name}: {wert}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, latin1(f"Eine Auswahl: gewählt {lauf.namen[lauf.wahl]}, {ganz(lauf.N.sum())} Läufe, delta = {zahl(lauf.delta, 4)}"),
             new_x="LMARGIN", new_y="NEXT")
    breiten = (24, 28, 32, 28, 20, 34)
    kopf = ("Variante", "Wartezeit wahr", "Mittel Stufe 1", "S Stufe 1", "Läufe", "Mittel aller Läufe")
    pdf.set_font("Helvetica", "B", 9)
    for b, t in zip(breiten, kopf):
        pdf.cell(b, 6, latin1(t), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for i, name in enumerate(lauf.namen):
        marke = " (gew.)" if i == lauf.wahl else ""
        werte = (name + marke, zahl(lauf.wahr[i], 3), zahl(lauf.mittel1[i], 3), zahl(lauf.s1[i], 3), ganz(lauf.N[i]), zahl(lauf.mittel[i], 3))
        for b, t in zip(breiten, werte):
            pdf.cell(b, 5.5, latin1(t), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, latin1("Zugesagt ist nur für normalverteilte Läufe: bei Rinott und KN die PCS, wenn die beste mindestens delta vorn liegt, "
                                  "bei Rinott außerdem die PGS in jeder Lage. Die Läufe am Tor sind rechtsschief. Eine einzelne Auswahl belegt keine "
                                  "Quote."), new_x="LMARGIN", new_y="NEXT")
    for satz in zusatz:
        pdf.ln(1)
        pdf.multi_cell(0, 5.5, latin1(satz.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
