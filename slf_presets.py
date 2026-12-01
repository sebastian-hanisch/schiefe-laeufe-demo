"""Permalink (Begrenzen und Einrasten), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button.

Der Regler für die Zahl der Varianten ist bei Lagen mit festem k ausgeblendet (KEPT): Permalink und Preset legen seinen Wert nur in einem
eigenen Schlüssel ab, und `seed_widget` holt ihn unmittelbar vor dem Zeichnen zurück."""

import random
from dataclasses import dataclass

import streamlit as st

import slf_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple = ()


def _wahl(url, caster, default, options):
    return SettingSpec(url, caster, default, options=tuple(options))


SETTING_SPECS = {
    "lage_wahl": _wahl("lage", str, C.DEFAULT_LAGE, C.LAGEN_SEITE),
    "k_wahl": _wahl("k", int, C.DEFAULT_K, C.K_WERTE),
    "n0_wahl": _wahl("n0", int, C.DEFAULT_N0, C.N0_WERTE),
    "verfahren_wahl": _wahl("v", str, C.DEFAULT_VERFAHREN, C.VERFAHREN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "e1_N": _wahl("a_n", int, C.E1_DEFAULT_N, C.E1_N_WERTE),
    "e1_rho": _wahl("a_rho", float, C.E1_DEFAULT_RHO, C.E1_RHO_WERTE),
    "e4_zelle": _wahl("h_zelle", str, C.E4_DEFAULT_ZELLE, tuple(f"{e}|{f}" for e, f in C.E4_ZELLEN)),
    "e4_verfahren": _wahl("h_v", str, C.E4_DEFAULT_VERFAHREN, C.VERFAHREN),
    "e4_hilfe": _wahl("h_hilfe", str, C.E4_DEFAULT_HILFE, tuple(h[0] for h in C.HILFEN)),
    "e5_pa": SettingSpec("z_pa", int, C.E5_DEFAULT_PA, C.E5_PA_MIN, C.E5_PA_MAX),
    "e5_gap": SettingSpec("z_gap", int, C.E5_DEFAULT_GAP, C.E5_GAP_MIN, C.E5_GAP_MAX),
    "e5_n0": _wahl("z_n0", int, C.E5_DEFAULT_N0, C.E5_N0_WERTE),
    "e5_h": _wahl("z_h", str, C.E5_DEFAULT_H, C.E5_H_WERTE),
}
PRESET_KEYS = {"lage": "lage_wahl", "k": "k_wahl", "n0": "n0_wahl", "verfahren": "verfahren_wahl", "seed": "seed_input",
               "e1_N": "e1_N", "e1_rho": "e1_rho", "e4_zelle": "e4_zelle", "e4_verfahren": "e4_verfahren", "e4_hilfe": "e4_hilfe",
               "e5_pa": "e5_pa", "e5_gap": "e5_gap", "e5_n0": "e5_n0", "e5_h": "e5_h"}
KEPT = {"k_wahl": "_kept_k_wahl"}


def wert(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in KEPT:
        return st.session_state.get(state_key, st.session_state.get(KEPT[state_key], spec.default))
    return st.session_state.get(state_key, spec.default)


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor einem ausblendbaren Regler: fehlt sein Zustand, kommt der gemerkte (oder der Standard-)Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke(state_key, value):
    st.session_state[KEPT[state_key]] = value


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(spec: SettingSpec, roh):
    """Rohwert (aus der Adresszeile) umwandeln und auf Grenzen bzw. die nächste Option bringen; None, wenn unbrauchbar."""
    try:
        value = spec.caster(roh)
    except (ValueError, TypeError, OverflowError):
        return None
    if isinstance(value, float) and value != value:
        return None
    if spec.options:
        if isinstance(spec.options[0], str):
            return value if value in spec.options else None
        return min(spec.options, key=lambda o: abs(float(o) - float(value)))
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf Grenzen und Optionen gebracht."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = einrasten(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[KEPT.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            st.query_params[spec.url_param] = str(wert(state_key))
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        value = C.PRESETS[name][key]
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = value
            st.session_state.pop(state_key, None)          # der Regler nimmt den Wert aus KEPT, sobald er gezeichnet wird
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(wert(state_key) == preset.get(preset_key_of.get(state_key), spec.default) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
