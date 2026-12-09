"""Regression coverage for the findings from the Module 06 audit."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import matplotlib.pyplot as plt
import pandas as pd
from pyproj import Transformer
import pytest
from shapely import reverse

from scripts import publish_arcgis, run_alert_pipeline, send_alert
from scripts.alert_storage import History
from scripts.aoi import EVENT_METADATA, canonical_aoi, geometry_fingerprint, verify_aoi
from scripts.burn_figures import figure
from scripts.config import MODULE, data_dir, file_sha256
from scripts.explore_firms import explore
from scripts.historical_villages import SNAPSHOT, load_frozen
from scripts.run_burn_pipeline import run
from test_preprocessing import make_scene


def prepare_archives(root, settings):
    # The test rasters are centred on this UTM point in the configured Bargou zone.
    lon, lat = Transformer.from_crs(32632, 4326, always_xy=True).transform(558080, 3992920)
    directory = root / "raw/firms"
    directory.mkdir(parents=True)
    for satellite, name in settings["firms"]["files"].items():
        pd.DataFrame([dict(latitude=lat, longitude=lon, acq_date="2026-08-28",
                           acq_time="1200", satellite=satellite, instrument="VIIRS",
                           confidence="n", frp=10.0, type=0)]).to_csv(directory / name, index=False)


def test_canonical_geometry_order_orientation_and_bounds(settings):
    frame = pd.DataFrame({"longitude": [9.62, 9.65, 9.68], "latitude": [36.07, 36.08, 36.06]})
    first = canonical_aoi(frame, settings)
    second = canonical_aoi(frame.iloc[::-1], settings)
    assert first.equals(second)
    assert geometry_fingerprint(first) == geometry_fingerprint(second) == geometry_fingerprint(reverse(first))
    assert first.is_valid and first.bounds[0] < frame.longitude.min()


def test_provenance_refuses_unexpected_replacement(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    prepare_archives(tmp_path, settings)
    meta = explore(settings)
    path = tmp_path / settings["paths"]["aoi"]
    original = file_sha256(path)
    assert meta["aoi"]["geojson_sha256"] == original
    assert meta["aoi"]["processing_crs"] == "EPSG:32632"
    assert len(meta["aoi"]["input_csv_sha256"]) == 2
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="AOI canonique"):
        run(settings, tmp_path / "before", tmp_path / "after", tmp_path / "out")
    assert not (tmp_path / "out").exists()
    with pytest.raises(ValueError, match="regenerate-aoi"):
        explore(settings)
    assert explore(settings, regenerate_aoi=True)["aoi"] == meta["aoi"]
    record = tmp_path / EVENT_METADATA
    altered = json.loads(record.read_text(encoding="utf-8"))
    altered["event_id"] = "another_event"
    record.write_text(json.dumps(altered), encoding="utf-8")
    with pytest.raises(ValueError, match="AOI canonique"):
        verify_aoi(settings)


def test_provenance_checks_source_bytes(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    prepare_archives(tmp_path, settings)
    explore(settings)
    filename = next(iter(settings["firms"]["files"].values()))
    source = tmp_path / "raw/firms" / filename
    source.write_bytes(source.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="AOI canonique"):
        verify_aoi(settings)


def test_notebook_sequence_matches_cli_and_repeats(tmp_path, monkeypatch, settings):
    from scripts import config
    from scripts.audit_burn import audit
    from IPython import display

    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GW_OUTPUT_DIR", str(tmp_path / "notebook"))
    monkeypatch.setenv("GW_MODULE_DIR", str(MODULE))
    monkeypatch.setattr(config, "load_settings", lambda: settings)
    monkeypatch.setattr(display, "display", lambda *args, **kwargs: None)
    monkeypatch.setattr(plt, "show", lambda *args, **kwargs: plt.close("all"))
    plt.switch_backend("Agg")
    settings["event"]["aoi_buffer_m"] = 50
    source = data_dir(settings)
    prepare_archives(source, settings)
    sentinel = source / settings["paths"]["sentinel2"]
    first, _ = make_scene(sentinel, "before", "2026-08-25T10:00:00Z")
    second, _ = make_scene(sentinel, "after", "2026-09-03T10:00:00Z")
    cli = tmp_path / "cli"
    expected = explore(settings)["aoi"]
    run(settings, first, second, cli)
    expected_stats = audit(settings, cli)
    import nbformat
    try:
        for _ in range(2):
            for name in ("01_exploration_data.ipynb", "02_burn_severity.ipynb"):
                book = nbformat.read(MODULE / "notebooks" / name, as_version=4)
                namespace = {}
                for cell in book.cells:
                    if cell.cell_type == "code":
                        exec(compile(cell.source, name, "exec"), namespace)
            assert verify_aoi(settings)[1] == expected
            out = tmp_path / "notebook/burn"
            actual = json.loads((out / "burn_validation.json").read_text(encoding="utf-8"))
            assert actual == json.loads(json.dumps(expected_stats))
            for name in ("valid_pixel_mask.tif", "nbr_before.tif", "nbr_after.tif", "dnbr.tif",
                         "burn_severity.tif", "burn_severity.geojson", "burn_statistics.csv"):
                assert file_sha256(out / name) == file_sha256(cli / name)
    finally:
        plt.close("all")


def test_batch_export_uses_canvas_without_pyplot(tmp_path, monkeypatch):
    monkeypatch.setattr(plt, "subplots", lambda *a, **kw: pytest.fail("pyplot GUI called"))
    images = {}
    with figure(images, "headless.png", (2, 2)) as (fig, ax):
        assert type(fig.canvas).__name__ == "FigureCanvasAgg"
        ax.plot([0, 1], [1, 0])
    assert images["headless.png"].startswith(b"\x89PNG") and len(fig.axes) == 0


def test_frozen_village_integrity(tmp_path, settings):
    frame, manifest = load_frozen(settings)
    assert manifest["features"] == len(frame) == 60
    assert manifest["zones"] == {"jebel_bargou": 9, "jendouba": 51}
    target = tmp_path / SNAPSHOT.name
    shutil.copy2(SNAPSHOT.with_suffix(".manifest.json"), target.with_suffix(".manifest.json"))
    target.write_bytes(SNAPSHOT.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Empreinte"):
        load_frozen(settings, target)


def test_historical_replay_in_fresh_processes(tmp_path, settings):
    source = data_dir(settings) / "raw/firms"
    files = settings["firms"]["files"].values()
    if not all((source / name).is_file() for name in files):
        pytest.skip("Deux archives FIRMS locales requises")
    raw = tmp_path / "raw/firms"
    raw.mkdir(parents=True)
    for name in files:
        shutil.copy2(source / name, raw / name)
    env = os.environ | {"GW_DATA_DIR": str(tmp_path), "GW_OUTPUT_DIR": str(tmp_path / "out"),
                        "PYTHON_DOTENV_DISABLED": "1", "DRY_RUN": "true"}
    args = [sys.executable, "-m", "scripts.run_alert_pipeline", "--mode", "HISTORICAL_REPLAY"]
    summaries = []
    for _ in range(2):
        subprocess.run(args, cwd=MODULE, env=env, check=True, capture_output=True)
        summaries.append(json.loads((tmp_path / "out/alerts/historical_replay/run_summary.json").read_text()))
    first, second = summaries
    assert first["alerts"] == first["simulated"] == second["duplicates"] == 25
    assert first["alerts_geojson_sha256"] == second["alerts_geojson_sha256"]
    assert first["sent"] == second["sent"] == second["simulated"] == 0
    assert not (tmp_path / settings["paths"]["history"]).exists()


def test_interrupted_smtp_claim_is_not_resent(tmp_path):
    path = tmp_path / "test.sqlite3"
    history = History(path)
    history.register("alert", "LIVE_SEND")
    assert history.claim("alert")
    restarted = History(path)
    assert restarted.state("alert") == "pending"
    assert not restarted.claim("alert")


def test_smtp_configuration_recipient_allowlist(monkeypatch):
    for key, value in {"SMTP_HOST": "smtp.example.invalid", "SMTP_PORT": "587",
                       "SMTP_USER": "sender@example.invalid", "SMTP_PASSWORD": "mock",
                       "ALERT_RECIPIENT": "dest@example.invalid", "SMTP_SECURITY": "starttls",
                       "ALERT_APPROVED_RECIPIENTS": "other@example.invalid"}.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match="ALERT_APPROVED_RECIPIENTS"):
        send_alert.SMTPSettings.from_env()
    monkeypatch.setenv("ALERT_APPROVED_RECIPIENTS", "dest@EXAMPLE.INVALID")
    assert send_alert.SMTPSettings.from_env().recipient == "dest@example.invalid"
    monkeypatch.setenv("SMTP_PORT", "70000")
    with pytest.raises(ValueError, match="SMTP_PORT"):
        send_alert.SMTPSettings.from_env()


def test_smtp_diagnostic_requires_explicit_authorization(monkeypatch):
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.setattr(sys, "argv", ["send_alert", "--send-test", "--approve-email"])
    monkeypatch.setattr(send_alert, "submit", lambda *a: pytest.fail("SMTP was called"))
    with pytest.raises(SystemExit) as error:
        send_alert.main()
    assert error.value.code == 2


def test_publication_never_connects_without_create_or_update(monkeypatch, settings):
    monkeypatch.setattr(publish_arcgis, "connect", lambda _: pytest.fail("ArcGIS was called"))
    with pytest.raises(ValueError, match="Arrêt avant connexion"):
        publish_arcgis.apply(settings, "Severity", {}, [], home=False, update=False)
    settings["arcgis"]["layers"]["Severity"]["item_id"] = "service-placeholder"
    with pytest.raises(ValueError, match="Identifiant ArcGIS invalide"):
        publish_arcgis.apply(settings, "Severity", {}, [], home=False, update=True)


def test_publication_package_cannot_overwrite_scientific_input(tmp_path, settings):
    from scripts.prepare_publication import package

    burn = tmp_path / "burn"
    with pytest.raises(ValueError, match="séparé des entrées"):
        package(settings, burn, SNAPSHOT, burn)
    assert not burn.exists()


def test_historical_alerts_are_preview_only(tmp_path, monkeypatch, settings):
    signals, places = run_alert_pipeline.synthetic(settings)
    from scripts.config import write_geojson
    from scripts.detect_nearby_fires import find_alerts

    path = tmp_path / "historical.geojson"
    write_geojson(path, find_alerts(signals, places, settings, "HISTORICAL_REPLAY"))
    assert len(publish_arcgis.prepare(settings, "Alerts", path, allow_replay=True)[1]) == 1
    with pytest.raises(ValueError, match="exclu"):
        publish_arcgis.prepare(settings, "Alerts", path)
    monkeypatch.setattr(sys, "argv", ["publish_arcgis", "--layer", "Alerts", "--input",
                                     str(path), "--allow-replay", "--apply", "--update"])
    monkeypatch.setattr(publish_arcgis, "apply", lambda *a, **kw: pytest.fail("ArcGIS was called"))
    with pytest.raises(SystemExit) as error:
        publish_arcgis.main()
    assert error.value.code == 2
