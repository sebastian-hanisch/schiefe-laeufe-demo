"""Konstanten: Reglerwerte, Einstellungen am Tor, Lagen, Hilfen, feste Zufalls-Seeds, Farben und Presets."""

SEED_MAX, DEFAULT_SEED = 999999, 4711
ALPHA = 0.05
ZIEL = 0.95

# Einstellungen am Tor: (N Lkw je Lauf, Auslastung der besten, Abstand delta als Anteil der wahren Wartezeit der besten)
EINSTELLUNGEN = {
    "basis": (100, 0.7, 0.2),
    "n20": (20, 0.7, 0.2),
    "rho09": (100, 0.9, 0.2),
    "gap50": (100, 0.7, 0.5),
    "n20_rho09_gap50": (20, 0.9, 0.5),
}
EINSTELLUNG_NAMEN = {
    "basis": "N = 100, Auslastung 0,7, delta 20 %",
    "n20": "N = 20, Auslastung 0,7, delta 20 %",
    "rho09": "N = 100, Auslastung 0,9, delta 20 %",
    "gap50": "N = 100, Auslastung 0,7, delta 50 %",
    "n20_rho09_gap50": "N = 20, Auslastung 0,9, delta 50 %",
}
BASIS = "basis"

# Die sieben Tor-Einstellungen der ungünstigsten Lage: (Einstellung, k)
SIEBEN = (("basis", 10), ("n20", 10), ("rho09", 10), ("gap50", 10), ("basis", 2), ("basis", 25), ("n20_rho09_gap50", 10))

# Lagen. Abstände ("Überschuss") sind Vielfache von delta hinter der besten.
LAGEN_VORAB = ("treppe", "weit", "eng")
LAGEN_NACHTRAG = ("raster2", "raster5", "stetig")
# Die vorab festgelegten gestreuten Zellen (laut Aufzeichnungen vor dem ersten Messlauf einer früheren Rechnung): (Einstellung, k, Lage)
VORAB_ZELLEN = (("basis", 10, "treppe"), ("basis", 10, "weit"), ("basis", 10, "eng"), ("n20", 10, "treppe"), ("n20", 10, "weit"),
                ("rho09", 10, "treppe"), ("rho09", 10, "weit"), ("basis", 25, "weit"))
# Nachträglich, nach Sicht des ersten Messlaufs ausgewählt (nur Aufgaben mit gültiger Zusage): im Achtelraster und stufenlos
NACHTRAG_RASTER = (("basis", 10, "raster2"), ("n20", 10, "raster2"), ("rho09", 10, "raster2"), ("basis", 25, "raster5"))
NACHTRAG_STETIG = (("basis", 10), ("n20", 10), ("rho09", 10), ("basis", 2), ("basis", 25))
LAGE_NAMEN = {
    "ung": "Ungünstigste Lage (alle genau δ zurück)",
    "stetig": "Gestreut δ bis 2δ, stufenlos (nachträglich)",
    "raster2": "Gestreut δ bis 2δ, Achtelraster (nachträglich)",
    "raster5": "Gestreut δ bis 5δ, Achtelraster (nachträglich)",
    "treppe": "Treppe δ, 2δ, 3δ, … (vorab)",
    "weit": "Zufall weit: bis 5δ (vorab)",
    "eng": "Zufall eng: bis 2δ (vorab)",
}
# Raster in Achteln von delta: (kleinster, größter Zähler)
RASTER = {"eng": (1, 16), "weit": (1, 40), "raster2": (8, 16), "raster5": (8, 40)}
NACHTRAEGLICH = LAGEN_NACHTRAG

# Auswahl in der Seitenleiste
LAGEN_SEITE = ("ung", "stetig", "raster5", "treppe", "weit", "eng")
K_WERTE = (2, 10, 25)
K_FEST = {"raster5": 25, "treppe": 10, "weit": 10, "eng": 10}      # diese Lagen gibt es nur mit einem k
N0_WERTE = (10, 20, 40, 80, 160)
VERFAHREN = ("R", "KN")
VERFAHREN_NAMEN = {"R": "Rinott", "KN": "KN (Kim und Nelson)"}
DEFAULT_LAGE, DEFAULT_K, DEFAULT_N0, DEFAULT_VERFAHREN = "ung", 10, 10, "R"

# Experiment 1
E1_N_WERTE = (20, 50, 100, 200, 500)
E1_RHO_WERTE = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
E1_DEFAULT_N, E1_DEFAULT_RHO = 100, 0.7
E1_LAEUFE = 20_000
E1_N0 = 10                       # Läufe je erster Stufe im Streubild
# Schwelle für die Kopplung von Mittel und Streuung der ersten Stufe (Spearman-Rangkorrelation); eine Setzung.
KOPPLUNG_SCHWELLE = 0.5

# Experiment 4
E4_ZELLEN = (("basis", "tor"), ("n20", "tor"), ("gap50", "tor"), ("basis", "konstruiert"), ("n20", "konstruiert"))
E4_ZELLE_NAMEN = {
    "basis|tor": "Beispielzelle (N = 100, Auslastung 0,7, δ 20 %)",
    "n20|tor": "N = 20 (Auslastung 0,7, δ 20 %)",
    "gap50|tor": "50 % Abstand (N = 100, Auslastung 0,7)",
    "basis|konstruiert": "Beispielzelle, konstruierte Form",
    "n20|konstruiert": "N = 20, konstruierte Form",
}
HILFEN = (("keine", 10, 1), ("n0=20", 20, 1), ("n0=40", 40, 1), ("n0=80", 80, 1), ("n0=160", 160, 1), ("b=5", 10, 5), ("b=10", 10, 10),
          ("b=20", 10, 20))
HILFE_NAMEN = {"keine": "keine (n0 = 10, einzelne Läufe)", "n0=20": "n0 = 20", "n0=40": "n0 = 40", "n0=80": "n0 = 80", "n0=160": "n0 = 160",
               "b=5": "Mittel aus 5 Läufen", "b=10": "Mittel aus 10 Läufen", "b=20": "Mittel aus 20 Läufen"}
E4_DEFAULT_ZELLE, E4_DEFAULT_HILFE, E4_DEFAULT_VERFAHREN = "basis|tor", "n0=160", "R"

# Experiment 5 (zwei Werte, exakt): Ein Lauf ist 0 (glatt) oder STAU_WERT (Stau)
STAU_WERT = 10
E5_PA_MIN, E5_PA_MAX = 5, 30          # Stauanteil von A in Prozent, Schritt 5
E5_GAP_MIN, E5_GAP_MAX = 5, 20        # um so viele Prozentpunkte hat B öfter Stau, Schritt 5
E5_SCHRITT = 5
E5_N0_WERTE = (10, 20, 40, 80)
E5_H_WERTE = ("rinott", "3", "4", "6", "8", "12")
E5_H_NAMEN = {"rinott": "Rinotts h", "3": "h = 3", "4": "h = 4", "6": "h = 6", "8": "h = 8", "12": "h = 12"}
E5_DEFAULT_PA, E5_DEFAULT_GAP, E5_DEFAULT_N0, E5_DEFAULT_H = 10, 10, 20, "rinott"

# Zufalls-Seeds der vorgerechneten Messungen (getrennt von den Live-Rechnungen mit dem Seed der Seitenleiste)
MESS_SEED = 2002            # Läufe der Messzellen
LAGEN_SEED = 4004           # gezogene Abstände der gestreuten Lagen
SD_SEED = 5005              # Streuung eines Laufs (Normal-Kontrolle und konstruierte Form)
ZWEITSATZ = 1               # zweiter, unabhängiger Satz Läufe für die Nachprüfung knapper Zellen

# Live-Rechnungen: Zahl der Wiederholungen so, dass die Rechnung unter etwa 2 Sekunden bleibt
LIVE_M_MIN, LIVE_M_MAX, LIVE_LKW_BUDGET = 100, 1000, 110_000_000
LIVE_KN_AUFSCHLAG = 2.5      # KN liest je Variante im Voraus und simuliert deshalb mehr, als es zählt

COLOR_BEST = "#2F6B65"
COLOR_CHOSEN = "#e45756"
COLOR_OTHER = "rgba(130,130,130,0.75)"
COLOR_BAND = "rgba(47,107,101,0.14)"
COLOR_RINOTT = "#4c78a8"
COLOR_KN = "#f58518"
COLOR_NORMAL = "#9d755d"


def _preset(**kw):
    basis = {"lage": DEFAULT_LAGE, "k": DEFAULT_K, "n0": DEFAULT_N0, "verfahren": DEFAULT_VERFAHREN, "seed": DEFAULT_SEED,
             "e1_N": E1_DEFAULT_N, "e1_rho": E1_DEFAULT_RHO, "e4_zelle": E4_DEFAULT_ZELLE, "e4_verfahren": E4_DEFAULT_VERFAHREN,
             "e4_hilfe": E4_DEFAULT_HILFE, "e5_pa": E5_DEFAULT_PA, "e5_gap": E5_DEFAULT_GAP, "e5_n0": E5_DEFAULT_N0, "e5_h": E5_DEFAULT_H}
    basis.update(kw)
    return basis


PRESETS = {
    "Ungünstig, n0 = 10": _preset(),
    "Ein einziger Gegner": _preset(k=2),
    "Gestreut δ bis 2δ": _preset(lage="stetig"),
    "Dieselbe Lage, n0 = 20": _preset(lage="stetig", n0=20),
    "Bis 5δ gestreut: nicht darunter": _preset(lage="raster5"),
    "Zwei Werte, exakt": _preset(e5_n0=10),
}
PRESET_HELP = {
    "Ungünstig, n0 = 10": "10 Varianten, alle neun anderen genau δ hinter der besten, Rinott mit 10 Läufen in der ersten Stufe: der Hauptfall.",
    "Ein einziger Gegner": "Dieselbe Lage mit nur zwei Varianten.",
    "Gestreut δ bis 2δ": "Die Abstände werden stufenlos zwischen δ und 2δ gezogen. Diese Lage wurde nachträglich ausgewählt.",
    "Dieselbe Lage, n0 = 20": "Wie „Gestreut δ bis 2δ“, nur mit 20 Läufen in der ersten Stufe.",
    "Bis 5δ gestreut: nicht darunter": "25 Varianten, Abstände zwischen δ und 5δ im Achtelraster (nachträglich ausgewählt), Rinott mit n0 = 10. Eine "
                                       "gemessene Zelle, keine Zusage.",
    "Zwei Werte, exakt": "Setzt Experiment 5 auf n0 = 10 bei Stauanteilen 10 % und 20 %: eine exakte Rechnung ohne Zufall.",
}
