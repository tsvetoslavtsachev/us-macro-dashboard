"""ПРОЛЕТР10: серия в група „б.т.“, която не е ставка, се мени с абсолютна делта."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.series import SERIES_CATALOG  # noqa: E402
from core.display import change_kind  # noqa: E402


def test_non_rate_in_bps_group_is_absolute():
    assert change_kind("UEMPMEAN", SERIES_CATALOG["UEMPMEAN"]) == "absolute"


def test_rates_in_bps_groups_stay_bps():
    """Мутация: правилото не бива да мести нито една истинска ставка."""
    moved = [k for k, m in SERIES_CATALOG.items()
             if m.get("is_rate") is not False and change_kind(k, {**m, "is_rate": True}) != change_kind(k, m)]
    assert moved == []
