"""Package the validated Severity and Villages layers for a local ArcGIS preview."""

import argparse
import json
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient

from .config import file_sha256, load_settings, output_dir, write_json
from .historical_villages import SNAPSHOT
from .publish_arcgis import popup, prepare


def package(settings: dict, burn: Path, villages: Path, destination: Path) -> dict:
    """Export GeoJSON with deterministic IDs, layer definitions and provenance sidecars."""
    source, target = burn.resolve(), destination.resolve()
    if (target.is_relative_to(source) or source.is_relative_to(target)
            or villages.resolve().is_relative_to(target)):
        raise ValueError("Le paquet de publication doit être séparé des entrées")
    quality = json.loads((burn / "preprocessing_quality.json").read_text(encoding="utf-8"))
    metadata = json.loads((burn / "burn_analysis_metadata.json").read_text(encoding="utf-8"))
    validation = json.loads((burn / "burn_validation.json").read_text(encoding="utf-8"))
    if (not quality.get("accepted") or not metadata.get("aoi")
            or metadata["aoi"] != validation.get("aoi") or any(
        "synthetic" in metadata[phase]["source"].casefold() for phase in ("before", "after")
    )):
        raise ValueError("La préparation exige une paire Sentinel-2 réelle acceptée")

    layers = {}
    for layer, source in (("Severity", burn / "burn_severity.geojson"), ("Villages", villages)):
        title = settings["arcgis"]["layers"][layer]["title"]
        definition, records = prepare(settings, layer, source)
        collection = json.loads(source.read_text(encoding="utf-8"))
        for feature, record in zip(collection["features"], records, strict=True):
            attrs = record["attributes"]
            feature["id"] = attrs["gw_key"]
            feature["properties"] = attrs
            if layer == "Severity":
                geometry = shape(feature["geometry"])
                if geometry.geom_type == "Polygon":
                    feature["geometry"] = mapping(orient(geometry, sign=1))
                else:
                    feature["geometry"] = {"type": "MultiPolygon", "coordinates": [
                        mapping(orient(part, sign=1))["coordinates"] for part in geometry.geoms]}
        target = destination / f"{title}.geojson"
        definition_file = destination / f"{title}.definition.json"
        write_json(target, collection)
        write_json(definition_file, definition)
        preview = destination / f"{title}.preview.json"
        write_json(preview, {"mode": "local_preview", "features": len(records),
                             "definition": definition, "popupInfo": popup(layer)})
        _, packaged = prepare(settings, layer, target)
        if [r["attributes"]["gw_key"] for r in packaged] != [r["attributes"]["gw_key"] for r in records]:
            raise ValueError(f"Identifiants modifiés pendant la préparation : {title}")
        if layer == "Severity" and len(records) != validation["vector_features"]:
            raise ValueError("Nombre de polygones différent du rapport scientifique")
        layers[title] = {"geojson": target.name, "definition": definition_file.name, "preview": preview.name,
                         "sha256": file_sha256(target),
                         "features": len(records), "unique_key": "gw_key", "crs": "EPSG:4326"}

    write_json(destination / "preprocessing_quality.json", quality)
    provenance = {key: metadata[key] for key in ("event_id", "before_utc", "after_utc", "validation", "severity", "aoi")}
    for phase in ("before", "after"):
        provenance[phase] = {key: metadata[phase][key] for key in ("product_id", "source", "acquisition_utc")}
    write_json(destination / "burn_analysis_metadata.json", provenance)
    write_json(destination / "publication_manifest.json", layers)
    return layers


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--burn", type=Path)
    parser.add_argument("--villages", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    settings = load_settings()
    outputs = output_dir(settings)
    print(json.dumps(package(settings, args.burn or outputs / "burn",
                             args.villages or SNAPSHOT,
                             args.output or outputs / "publication"), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
