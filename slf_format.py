"""Zahlen für die Anzeige: Dezimalkomma, Anteile in Prozent, Tausender mit Leerzeichen."""


def zahl(x: float, stellen: int = 2) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def kurz(x: float, stellen: int = 2) -> str:
    """Wie `zahl`, aber ohne überflüssige Nullen (0,50 -> 0,5; 5,00 -> 5)."""
    s = f"{x:.{stellen}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def ganz(n: float) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrenner."""
    return f"{int(round(n)):,}".replace(",", " ")


def anteil(p: float, stellen: int = 1) -> str:
    """Anteil in Prozent; nahe an 0 oder 100 % ohne falsche Gewissheit."""
    if p > 1.0 - 0.5 * 10 ** (-stellen - 2) and p < 1.0:
        return "über " + zahl(100.0 - 10 ** (-stellen), stellen) + " %"
    if 0.0 < p < 0.5 * 10 ** (-stellen - 2):
        return "unter " + zahl(10 ** (-stellen), stellen) + " %"
    return zahl(100.0 * p, stellen) + " %"


def quote_se(p: float, se: float, stellen: int = 1) -> str:
    """Quote mit Standardfehler in Prozentpunkten."""
    return f"{anteil(p, stellen)} ± {zahl(100.0 * se, 2)}"


def stellen_neben_marke(p: float, marke: float = 0.95, stellen: int = 1) -> int:
    """Stellen in Prozent, mit denen ein von der Marke verschiedener Anteil nicht wie die Marke selbst aussieht (94,98 % statt 95,0 %)."""
    while p != marke and stellen < 6 and anteil(p, stellen) == anteil(marke, stellen):
        stellen += 1
    return stellen


def anteil_neben_marke(p: float, marke: float = 0.95, stellen: int = 1) -> str:
    return anteil(p, stellen_neben_marke(p, marke, stellen))


def zahl_neben_marke(x: float, marke: float = 0.95, stellen: int = 3) -> str:
    """Wie `zahl`, aber mit so vielen Stellen, dass eine von der Marke verschiedene Zahl nicht wie die Marke aussieht (0,94995 statt 0,950)."""
    while x != marke and stellen < 8 and zahl(x, stellen) == zahl(marke, stellen):
        stellen += 1
    return zahl(x, stellen)


def faktor(x: float) -> str:
    """Faktor mit zwei Stellen unter 2, einer Stelle unter 10, sonst ganzzahlig."""
    if x < 1.995:
        return zahl(x, 2)
    return zahl(x, 1) if x < 9.95 else ganz(x)
