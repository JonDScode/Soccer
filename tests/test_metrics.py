"""Chequeos de src/soccer/metrics.py. Corre con `pytest` o directo: `python tests/test_metrics.py`."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from soccer.metrics import tournament_kpis  # noqa: E402


def _shots(rows):
    return pd.DataFrame(rows, columns=["is_goal", "xg"])


def test_tournament_kpis():
    m = pd.DataFrame({"match_id": [1, 2]})
    s = _shots([(True, 0.40), (False, 0.10), (True, 0.25), (False, 0.05)])

    k = tournament_kpis(m, s)

    assert k["pj"] == 2
    assert k["goles"] == 2
    assert k["xg"] == 0.80
    assert k["goles_pp"] == 1.0
    assert k["xg_pp"] == 0.40
    assert k["conversion"] == 50.0


def test_tournament_kpis_sin_tiros():
    """Un torneo con partidos pero sin tiros no debe reventar por division por cero."""
    k = tournament_kpis(pd.DataFrame({"match_id": [1]}), _shots([]))

    assert k["conversion"] == 0.0
    assert k["goles_pp"] == 0.0


def test_tournament_kpis_sin_partidos():
    k = tournament_kpis(pd.DataFrame({"match_id": []}), _shots([]))

    assert k["goles_pp"] == 0.0
    assert k["xg_pp"] == 0.0


if __name__ == "__main__":
    test_tournament_kpis()
    test_tournament_kpis_sin_tiros()
    test_tournament_kpis_sin_partidos()
    print("ok")
