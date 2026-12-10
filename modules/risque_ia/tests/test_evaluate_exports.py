"""Tests synthétiques des frontières locales, lacunes et priorité SP sur NRT."""
import numpy as np
import pandas as pd
import pytest

from risque_ia.common import load_config
from risque_ia.evaluate_exports import attach_targets, local_day_coverage, prefer_standard, timestamped
from risque_ia.sources import normalize_firms


def sample(version="2", confidence="n"):
    return pd.DataFrame([{"longitude": 8.8, "latitude": 36.8, "acq_date": "2026-08-31", "acq_time": "2330",
                          "satellite": "N20", "instrument": "VIIRS", "confidence": confidence, "version": version}])


def test_nrt_requires_explicit_processing_and_correct_version():
    cfg = load_config()
    with pytest.raises(ValueError, match="NRT"):
        normalize_firms(sample("2.0NRT"), cfg)
    accepted = normalize_firms(sample("2.0NRT"), cfg, processing="nrt")
    assert accepted.date_cible.tolist() == ["2026-09-01"]
    with pytest.raises(ValueError, match="suffixe NRT"):
        normalize_firms(sample("2"), cfg, processing="nrt")


def test_tunis_first_day_gap_and_sp_nrt_transition():
    sp = set(pd.date_range("2026-06-01", "2026-08-31").strftime("%Y-%m-%d"))
    nrt = set(pd.date_range("2026-09-01", "2026-10-31").strftime("%Y-%m-%d"))
    coverage = local_day_coverage(pd.date_range("2026-06-01", "2026-10-31"), sp, nrt, "Africa/Tunis").set_index("date_cible")
    assert not coverage.loc["2026-06-01", "provisional_day"]
    assert coverage.loc["2026-08-31", "standard_day"]
    assert not coverage.loc["2026-09-01", "standard_day"]
    assert coverage.loc["2026-09-01", "provisional_day"]
    assert coverage.standard_day.sum() == 91
    assert coverage.provisional_day.sum() == 152
    # Un trou au milieu du calendrier national ne doit pas être comblé depuis les dates extrêmes.
    sp.remove("2026-07-15")
    gaps = local_day_coverage(pd.to_datetime(["2026-07-15", "2026-07-16"]), sp, nrt, "Africa/Tunis")
    assert not gaps.provisional_day.any()


def test_standard_rejection_overrides_matching_nrt_detection():
    cfg = load_config()
    raw_sp, raw_nrt = timestamped(sample("2", "l")), timestamped(sample("2.0NRT", "h"))
    clean_sp = normalize_firms(sample("2", "l"), cfg)
    clean_nrt = normalize_firms(sample("2.0NRT", "h"), cfg, processing="nrt")
    combined, overlaps = prefer_standard(raw_sp, raw_nrt, clean_sp, clean_nrt)
    assert overlaps == 1
    assert combined.empty


def test_missing_day_unknown_zero_local_detections_and_duplicate_cell_days():
    features = pd.DataFrame({"cell_id": ["a", "b", "a", "b"],
                             "date_cible": ["2026-08-31", "2026-08-31", "2026-09-01", "2026-09-01"]})
    detections = pd.DataFrame({"cell_id": ["a", "a"], "date_cible": ["2026-08-31", "2026-08-31"], "processing": ["standard", "nrt"]})
    coverage = local_day_coverage(pd.to_datetime(["2026-08-31", "2026-09-01"]), {"2026-08-30", "2026-08-31"}, {"2026-09-01"}, "Africa/Tunis")
    main = attach_targets(features, detections, coverage)
    assert main.loc[main.date_cible.eq("2026-08-31"), "target"].tolist() == [1, 0]
    assert main.loc[main.date_cible.eq("2026-09-01"), "target"].isna().all()
    assert len(main) == 4
    combined = attach_targets(features, detections, coverage, provisional=True)
    assert combined.target.sum() == 1
    assert combined.target.notna().all()
