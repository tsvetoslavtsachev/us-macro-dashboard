"""ДАННИ1 (11.12.2026): годишното число се смята по КАЛЕНДАР, не по броя редове.

За октомври 2025 CPI няма отчет (спирането на правителството); FRED дава празна точка.
Старият път (`dropna().pct_change(12)`) прескачаше дупката и всяко „годишно“ от 11.2025
до 10.2026 беше 13-месечна промяна (CPILFESL 10.2026: 339.9/330.418 − 1 = 2,87%).
Правилото: базата е същият месец преди година; липсва ли, числото е празно и в
таблото е белязано (`latest.base_missing`), никога съседният месец.

Тестовете падат, ако някой от петте пътя за промяна се върне към позиционно броене.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))

from core.primitives import yoy_pct, mom_pct, apply_transform, calendar_pct_change  # noqa: E402
from core.display import compute_change  # noqa: E402
from export.briefing_context import _yoy_pct as briefing_yoy, _annualized_change  # noqa: E402
from analysis.macro_vector import _yoy_pct as vector_yoy  # noqa: E402


def _cpi_with_gap() -> pd.Series:
    """Месечна серия 2024-01..2026-10 с ДУПКА на 2025-10 (точно както FRED за CPI)."""
    idx = pd.date_range("2024-01-01", "2026-10-01", freq="MS")
    vals = 300.0 * (1.0025 ** np.arange(len(idx)))  # гладък ръст ~3%/год
    s = pd.Series(vals, index=idx)
    return s.drop(pd.Timestamp("2025-10-01"))


GAP_BASE_USER = pd.Timestamp("2026-10-01")  # единственият месец с база 2025-10


def test_yoy_empty_when_base_month_missing():
    y = yoy_pct(_cpi_with_gap())
    assert pd.isna(y.loc[GAP_BASE_USER]), "годишното за 10.2026 се смята от липсваща база"


def test_yoy_months_after_gap_are_true_12_month():
    s = _cpi_with_gap()
    y = yoy_pct(s)
    # 2026-09 спрямо 2025-09 (база има) → точно 12 месеца, ~3,04%
    exp = (s.loc["2026-09-01"] / s.loc["2025-09-01"] - 1) * 100
    assert y.loc["2026-09-01"] == pytest.approx(exp)
    # Позиционното броене щеше да даде 13-месечна промяна; тя е различна
    positional = s.pct_change(12) * 100
    assert positional.loc["2026-09-01"] != pytest.approx(exp)


def test_no_gap_series_unchanged_vs_positional():
    idx = pd.date_range("2020-01-01", periods=40, freq="MS")
    s = pd.Series(np.linspace(100, 140, 40), index=idx)
    pd.testing.assert_series_equal(
        yoy_pct(s), (s.pct_change(12) * 100), check_names=False)


def test_mom_empty_across_gap():
    m = mom_pct(_cpi_with_gap())
    assert pd.isna(m.loc["2025-11-01"]), "месечното за 11.2025 стъпва на 09.2025 (2 месеца)"


def test_apply_transform_and_compute_change_follow_calendar():
    s = _cpi_with_gap()
    assert pd.isna(apply_transform(s, "yoy_pct").loc[GAP_BASE_USER])
    assert pd.isna(compute_change(s, "percent", 12).loc[GAP_BASE_USER])
    assert pd.isna(compute_change(s, "absolute", 12).loc[GAP_BASE_USER])


def test_briefing_yoy_none_when_base_missing():
    assert briefing_yoy(_cpi_with_gap()) is None
    # 3-месечното анюализирано за 01.2026 стъпва на 10.2025 → None
    s = _cpi_with_gap().loc[:"2026-01-01"]
    assert _annualized_change(s, periods=3) is None


def test_macro_vector_yoy_calendar():
    s = _cpi_with_gap()
    s.index = s.index + pd.offsets.MonthEnd(0)  # macro_vector работи на month-end
    assert pd.isna(vector_yoy(s).loc[pd.Timestamp("2026-10-31")])


def test_weekly_series_still_positional():
    idx = pd.date_range("2024-01-07", periods=120, freq="W")
    s = pd.Series(np.linspace(100, 150, 120), index=idx)
    pd.testing.assert_series_equal(
        calendar_pct_change(s, 52), (s.pct_change(52) * 100), check_names=False)


def test_series_data_marks_missing_base():
    """Таблото: 10.2026 няма годишно число; latest стои на 09.2026 и е белязано."""
    from export_api import build_series_data
    s = _cpi_with_gap()
    out = build_series_data({"CPILFESL": s}, today=date(2026, 12, 11), years=7)
    latest = out["series"]["CPILFESL"]["latest"]
    assert latest["date"] == "2026-09-01"
    assert latest["base_missing"]["date"] == "2026-10-01"
    assert "2026-10-01" not in out["series"]["CPILFESL"]["chart"]["dates"]
