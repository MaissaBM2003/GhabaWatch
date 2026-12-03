import pandas as pd
import pytest

from scripts.config import data_dir
from scripts.download_fires import load_firms, read_firms, regional_firms


@pytest.fixture
def source():
    return dict(latitude=36.07, longitude=9.65, acq_date="2026-08-28", acq_time="0056",
                satellite="N20", instrument="VIIRS", confidence="n", frp=4, type=0)


@pytest.mark.parametrize("field,value", [("latitude", -91), ("longitude", 181), ("frp", None),
                                         ("acq_time", "2501"), ("acq_date", "broken")])
def test_invalid_values(tmp_path, source, field, value):
    path = tmp_path / "input.csv"
    pd.DataFrame([source | {field: value}]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="lignes invalides"):
        read_firms(path, "N20")


def test_required_column(tmp_path, source):
    path = tmp_path / "input.csv"
    pd.DataFrame([source]).drop(columns="confidence").to_csv(path, index=False)
    with pytest.raises(ValueError, match="colonnes manquantes"):
        read_firms(path, "N20")


def test_duplicate_geographic_and_utc(tmp_path, monkeypatch, settings, source):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    root = tmp_path / "raw/firms"
    root.mkdir(parents=True)
    for satellite, name in settings["firms"]["files"].items():
        hit = source | {"satellite": satellite}
        pd.DataFrame([hit, hit, hit | {"longitude": 20}]).to_csv(root / name, index=False)
    frame, inventory = load_firms(settings)
    assert len(frame) == 4 and list(inventory.lignes) == [3, 3]
    assert set(frame.detected_at_utc) == {"2026-08-28T00:56:00Z"}
    assert regional_firms(frame, settings).zone.tolist() == ["Jebel Bargou"] * 2


def test_real_reference_counts(settings):
    if any(not (data_dir(settings) / "raw/firms" / name).exists()
           for name in settings["firms"]["files"].values()):
        pytest.skip("Deux archives locales requises")
    frame, inventory = load_firms(settings)
    pilot = regional_firms(frame, settings)
    assert list(inventory.lignes) == [2209, 2153]
    assert len(frame) == 4362
    assert pilot.zone.value_counts().to_dict() == {"Jendouba nord": 143, "Jebel Bargou": 118}
    event = pilot[pilot.zone.eq("Jebel Bargou") & pilot.acq_date.between(*settings["event"]["dates"])
                  & pilot["type"].eq(0)]
    assert len(event) == 107
    assert event.confidence.value_counts().to_dict() == {"n": 86, "h": 10, "l": 11}
