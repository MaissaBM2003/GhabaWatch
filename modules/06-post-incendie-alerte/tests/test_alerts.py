from datetime import datetime, timezone
import smtplib

import geopandas as gpd
import pytest
import requests

from scripts.alert_storage import History
from scripts import download_fires, run_alert_pipeline
from scripts.send_alert import SMTPSettings, submit


def test_history_restarts_and_simulation_can_send(tmp_path):
    path = tmp_path / "alerts.sqlite3"
    history = History(path)
    history.register("id", "LIVE_DRY_RUN")
    assert history.simulate("id")
    assert not History(path).simulate("id")
    assert History(path).claim("id")
    assert not History(path).claim("id")
    History(path).finish("id", "sent")
    assert not History(path).claim("id")


def test_simulation_and_threshold_pipeline(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(run_alert_pipeline, "output_dir", lambda settings: tmp_path / "out")
    monkeypatch.setattr(run_alert_pipeline, "submit", lambda *args: pytest.fail("SMTP called"))
    first = run_alert_pipeline.run(settings, "SYNTHETIC_TEST")
    second = run_alert_pipeline.run(settings, "SYNTHETIC_TEST")
    outside = run_alert_pipeline.run(settings, "SYNTHETIC_TEST", distance=2001)
    assert first["simulated"] == second["duplicates"] == 1
    assert outside["alerts"] == 0


def mock_live(monkeypatch, settings, accept):
    fires, villages = run_alert_pipeline.synthetic(settings)
    monkeypatch.setattr(run_alert_pipeline, "fetch_live", lambda _: (fires, {"status": "ok"}))
    monkeypatch.setattr(run_alert_pipeline, "load_villages", lambda *a, **kw: villages)
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setattr(SMTPSettings, "from_env",
                        lambda: SMTPSettings("smtp.test", 587, "a@example.invalid", "secret",
                                             "b@example.invalid", "starttls"))
    monkeypatch.setattr(run_alert_pipeline, "submit", accept)


def test_smtp_failure_retry_and_send_gate(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(run_alert_pipeline, "output_dir", lambda settings: tmp_path / "out")

    def reject(*args):
        raise smtplib.SMTPDataError(451, b"temporary failure")

    mock_live(monkeypatch, settings, reject)
    with pytest.raises(ValueError, match="approbation"):
        run_alert_pipeline.run(settings, "LIVE_SEND")
    assert run_alert_pipeline.run(settings, "LIVE_DRY_RUN")["simulated"] == 1
    assert run_alert_pipeline.run(settings, "LIVE_SEND", approved=True)["failed"] == 1
    mock_live(monkeypatch, settings, lambda *args: None)
    assert run_alert_pipeline.run(settings, "LIVE_SEND", approved=True)["sent"] == 1
    assert run_alert_pipeline.run(settings, "LIVE_SEND", approved=True)["duplicates"] == 1


def test_uncertain_delivery_is_not_retried(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(run_alert_pipeline, "output_dir", lambda settings: tmp_path / "out")

    def uncertain(*args):
        raise smtplib.SMTPServerDisconnected("after DATA")

    mock_live(monkeypatch, settings, uncertain)
    assert run_alert_pipeline.run(settings, "LIVE_SEND", approved=True)["pending"] == 1
    assert run_alert_pipeline.run(settings, "LIVE_SEND", approved=True)["duplicates"] == 1


def test_stale_feed_and_timeout(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    meta = {"fields": [{"name": f, "type": "esriFieldTypeString"}
                       for f in ("acq_date", "acq_time", "satellite", "confidence", "frp")]
            + [{"name": "OBJECTID", "type": "esriFieldTypeOID"}],
            "editingInfo": {"dataLastEditDate": 0}}
    monkeypatch.setattr(download_fires, "get_json", lambda *args, **kwargs: meta)
    with pytest.raises(download_fires.StaleSourceError):
        download_fires.fetch_live(settings, now)

    def timeout(*args, **kwargs):
        raise requests.Timeout

    monkeypatch.setattr(download_fires, "get_json", timeout)
    with pytest.raises(download_fires.SourceError, match="Timeout"):
        download_fires.fetch_live(settings, now)


def test_live_batches_utc_age_and_empty(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
    millis = int(now.timestamp() * 1000)
    meta = {"fields": [{"name": f, "type": "esriFieldTypeString"}
                       for f in ("acq_time", "satellite", "confidence", "frp", "hours_old")]
            + [{"name": "acq_date", "type": "esriFieldTypeDate"}, {"name": "OBJECTID", "type": "esriFieldTypeOID"}],
            "maxRecordCount": 1, "editingInfo": {"dataLastEditDate": millis}}
    batches = []

    def get(_, url, **params):
        if not url.endswith("/query"):
            return meta
        if params.get("returnIdsOnly"):
            assert "hours_old" in params["where"] and params["inSR"] == 4326
            return {"objectIds": [1, 2]}
        batches.append(params["objectIds"])
        stamp = "1135" if params["objectIds"] == "1" else "1201"
        return {"spatialReference": {"wkid": 4326}, "features": [
            {"attributes": {"acq_date": millis, "acq_time": stamp, "satellite": "N20",
                            "confidence": "l", "frp": 5}, "geometry": {"x": 9.64, "y": 36.07}}]}

    monkeypatch.setattr(download_fires, "get_json", get)
    data, health = download_fires.fetch_live(settings, now)
    assert batches == ["1", "2"]
    assert health["status"] == "ok" and data.confidence.tolist() == ["low"]
    assert data.detected_at_utc.tolist() == ["2026-12-03T11:35:00Z"]
    monkeypatch.setattr(download_fires, "get_json", lambda _, url, **kw:
                        {"objectIds": []} if url.endswith("/query") else meta)
    data, health = download_fires.fetch_live(settings, now)
    assert data.empty and health["status"] == "ok_empty"


def test_historical_isolation(tmp_path, monkeypatch, settings):
    import pandas as pd

    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setattr(run_alert_pipeline, "output_dir", lambda settings: tmp_path / "out")
    monkeypatch.setattr(run_alert_pipeline, "submit", lambda *args: pytest.fail("SMTP called"))
    monkeypatch.setattr(run_alert_pipeline, "fetch_live", lambda _: pytest.fail("Live called"))
    frame = pd.DataFrame([dict(latitude=36.07, longitude=9.65, acq_date="2026-08-28",
                               detected_at_utc="2026-08-28T12:00:00Z", type=0,
                               satellite="N20", confidence="n", frp=2)])
    monkeypatch.setattr(run_alert_pipeline, "load_firms", lambda _: (frame, None))
    villages = gpd.GeoDataFrame([{"village_id": "node/1", "name": "fixture", "zone": "jebel_bargou"}],
                                geometry=gpd.points_from_xy([9.65], [36.07]), crs=4326)
    monkeypatch.setattr(run_alert_pipeline, "load_frozen", lambda _: (villages, {"sha256": "fixture", "features": 1}))
    result = run_alert_pipeline.run(settings, "HISTORICAL_REPLAY", approved=True)
    assert result["status"] == "historical" and result["simulated"] == 1
    assert (tmp_path / "processed/alerts_historical_replay.sqlite3").exists()
    assert not (tmp_path / "processed/alerts.sqlite3").exists()


def test_starttls_before_login_and_send(monkeypatch):
    from unittest.mock import Mock
    from email.message import EmailMessage

    server = Mock()
    server.send_message.return_value = {}
    monkeypatch.setattr(smtplib, "SMTP", Mock(return_value=server))
    config = SMTPSettings("smtp.test", 587, "sender@example.invalid", "secret",
                          "recipient@example.invalid", "starttls")
    submit(EmailMessage(), config)
    assert [call[0] for call in server.mock_calls] == [
        "ehlo", "starttls", "ehlo", "login", "send_message", "quit",
    ]
