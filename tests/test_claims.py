"""Jede Zahl der App-Texte ist hier über die fünf festen Sweep-Instanzen (je drei Ketten) belegt. Positive UND
negative Aussagen: WSPT ist beweisbar optimal auf dem neutralen Vehikel - UND hört auf, beweisbar optimal zu
sein, sobald Rüstzeiten (Vehikel Werkstatt/Logistik) dazukommen. Rechenzeiten nur als Größenordnung geprüft."""

from functools import lru_cache

import pytest

import wspt_constants as C
import wspt_evaluation as ev


@lru_cache(maxsize=None)
def _cfg(items):
    return ev.run_config(ev.Settings(), **dict(items))


def cfg(**kw):
    return _cfg(tuple(sorted(kw.items())))


def near(value, expected, tol):
    assert abs(value - expected) <= tol, f"{value:.3f} statt {expected}"


# --- Standardfall -------------------------------------------------------------------------------------------------------------------------------


def test_standard_case_numbers():
    std = cfg()
    near(std["gap_spt"], 18.8, 10.0)
    near(std["gap_random"], 86.2, 20.0)


def test_wspt_is_never_worse_than_spt_or_random_on_any_swept_configuration():
    for n in (2, 5, 10, 20, 40, 60):
        row = cfg(n=n)
        assert row["gap_spt"] >= 0.0 and row["gap_random"] >= 0.0


# --- Optimalität gegen Brute-Force ---------------------------------------------------------------------------------------------------------------


def test_wspt_matches_brute_force_on_every_tested_size():
    rows = ev.optimality_check()
    assert all(r["match_rate"] == 1.0 for r in rows)


# --- Timing: n! gegen n log n -----------------------------------------------------------------------------------------------------------------


def test_brute_force_grows_far_faster_than_wspt():
    rows = ev.timing_sweep()
    small, large = rows[0], rows[-1]
    assert large["brute_force_seconds"] > small["brute_force_seconds"] * 100
    assert large["wspt_seconds"] < 0.01                            # WSPT bleibt praktisch konstant


def test_brute_force_becomes_impractical_around_nine_jobs():
    rows = ev.timing_sweep()
    last = rows[-1]
    assert last["value"] == 9
    assert last["brute_force_seconds"] > 0.2                       # spürbar langsamer als ein Klick


# --- Vehikel B: Rüstzeit-Härtetest ------------------------------------------------------------------------------------------------------------


def test_setup_gap_is_exactly_zero_without_setup_time():
    row = ev.setup_gap(setup_time=0)
    near(row["gap_mean"], 0.0, 1e-6)


@pytest.mark.parametrize("setup_time,gap,tol", [(5, 0.7, 3.0), (15, 4.6, 5.0), (30, 13.9, 8.0), (60, 30.3, 12.0)])
def test_setup_gap_numbers(setup_time, gap, tol):
    row = ev.setup_gap(setup_time=setup_time)
    near(row["gap_mean"], gap, tol)


def test_setup_gap_grows_monotonically_with_the_setup_time():
    values = [ev.setup_gap(setup_time=s)["gap_mean"] for s in (0, 15, 30, 60)]
    assert values == sorted(values)


def test_high_setup_preset_shows_spt_below_wspt_and_no_optimum():
    """Preset „Hohe Rüstlast“ (Seed 40, 20 Aufträge, 60 Minuten): SPT liegt 11,4 % unter WSPT; ein Optimum wird bei 20 Aufträgen nicht berechnet."""
    p = C.PRESETS["Hohe Rüstlast (Werkstatt)"]
    a = ev.analyse(ev.Settings(n=p["n"], seed=p["seed"], chain_seed=p["chain_seed"], vehicle=p["vehicle"], setup_time=p["setup_time"], n_families=p["n_families"]))
    near(a.gap_spt, -11.4, 0.05)
    assert a.optimal is None
    assert "11,4 % unter dem von WSPT" in C.PRESET_HELP["Hohe Rüstlast (Werkstatt)"]


def test_high_setup_spt_stays_above_wspt_on_the_five_sweep_instances():
    """README: 20 Aufträge, 60 Minuten Rüstzeit: SPT liegt auf jeder der 5 festen Instanzen über WSPT, im Mittel um 18,7 %."""
    gaps = [ev.analyse(ev.Settings(seed=seed, vehicle="logistik", setup_time=60)).gap_spt for seed in ev.C.SWEEP_SEEDS]
    assert all(g > 0 for g in gaps)
    near(sum(gaps) / len(gaps), 18.7, 0.05)


def test_wspt_on_the_logistik_vehicle_can_be_strictly_worse_than_the_true_optimum():
    """Die zentrale Vehikel-B-Aussage: WSPT bleibt hier NICHT beweisbar optimal - das ist ein echter Befund,
    kein Dekor."""
    row = ev.setup_gap(setup_time=60)
    assert row["gap_max"] > 1.0
