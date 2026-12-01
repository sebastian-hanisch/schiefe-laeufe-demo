"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset hat eine vorgerechnete Zelle."""

import pytest

import slf_constants as C
import slf_evaluation as ev
import slf_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_allowed_options():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.options:
                assert preset[key] in spec.options, (name, key)
            else:
                assert spec.lo <= preset[key] <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())
    assert ev.Settings(erstes["lage"], erstes["k"], erstes["n0"], erstes["verfahren"], erstes["seed"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_paarweise_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_hat_eine_vorgerechnete_zelle(name):
    p = C.PRESETS[name]
    s = ev.Settings(p["lage"], p["k"], p["n0"], p["verfahren"], p["seed"])
    z, normal = ev.mit_normal(ev.zelle_von(s))
    assert z is not None and normal is not None


def test_permalink_einrasten():
    assert P.einrasten(P.SETTING_SPECS["n0_wahl"], "37") == 40
    assert P.einrasten(P.SETTING_SPECS["lage_wahl"], "nix") is None
    assert P.einrasten(P.SETTING_SPECS["seed_input"], "-5") == 0
    assert P.einrasten(P.SETTING_SPECS["seed_input"], "abc") is None
    assert P.einrasten(P.SETTING_SPECS["e5_pa"], "99") == 30


def test_live_wiederholungen_liegen_in_den_grenzen_und_sinken_mit_dem_aufwand():
    klein = ev.live_wiederholungen(ev.zelle_von(ev.Settings(k=2)))
    gross = ev.live_wiederholungen(ev.zelle_von(ev.Settings(k=25)))
    assert C.LIVE_M_MIN <= gross < klein <= C.LIVE_M_MAX
