"""Preview, publish and upsert Module 06 feature layers by explicit item ID."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re

from shapely import normalize
from shapely.geometry import shape
from shapely.geometry.polygon import orient

from .config import data_dir, file_sha256, load_settings, output_dir, zone_shapes
from .download_fires import stable_id

SCHEMAS = {
    "Severity": {"event_id": "s", "before_utc": "s", "after_utc": "s", "severity_code": "i",
                 "severity_class": "s", "dnbr_min": "d", "dnbr_max": "d", "area_ha": "d", "pixel_count": "i"},
    "Villages": {"village_id": "s", "name": "s", "osm_type": "s", "osm_id": "s",
                 "latitude": "d", "longitude": "d", "zone": "s", "source": "s"},
    "Alerts": {"alert_id": "s", "fire_id": "s", "village_id": "s", "village_name": "s",
               "distance_m": "d", "fire_latitude": "d", "fire_longitude": "d", "detected_at_utc": "s",
               "satellite": "s", "confidence": "s", "frp": "d", "zone": "s", "processing_mode": "s", "source": "s"},
}
ATTRIBUTION = {
    "Severity": "Copernicus Sentinel-2 L2A et NASA FIRMS",
    "Villages": "© OpenStreetMap contributors (ODbL) — https://www.openstreetmap.org/copyright",
    "Alerts": "Esri ArcGIS Living Atlas VIIRS, NASA FIRMS et © OpenStreetMap contributors (ODbL)",
}
DESCRIPTIONS = {
    "Severity": "Classes indicatives de changement spectral dNBR à Jebel Bargou.",
    "Villages": "Points représentatifs des villages et hameaux OSM des zones pilotes.",
    "Alerts": "Couples point chaud VIIRS–localité à moins de 2 km. Prototype académique.",
}
TYPES = {"s": "esriFieldTypeString", "i": "esriFieldTypeInteger", "d": "esriFieldTypeDouble"}


def renderer(layer: str, settings: dict) -> dict:
    if layer == "Severity":
        classes = settings["severity"]
        return {"type": "uniqueValue", "field1": "severity_code", "uniqueValueInfos": [
            {"value": str(code), "label": label, "symbol": {
                "type": "esriSFS", "style": "esriSFSSolid",
                "color": [int(color[i:i + 2], 16) for i in (1, 3, 5)] + [255],
                "outline": {"type": "esriSLS", "style": "esriSLSNull", "color": [0, 0, 0, 0], "width": 0},
            }} for code, (label, color) in enumerate(zip(classes["labels"], classes["colors"]), 1)
        ]}
    return {"type": "simple", "symbol": {
        "type": "esriSMS", "style": "esriSMSCircle", "size": 7,
        "color": [25, 103, 124, 255] if layer == "Villages" else [209, 72, 36, 255],
        "outline": {"type": "esriSLS", "style": "esriSLSSolid", "color": [255, 255, 255, 255], "width": 1},
    }}


def popup(layer: str) -> dict:
    title, fields = {
        "Severity": ("{severity_class}", {"event_id": "Événement", "before_utc": "Acquisition avant (UTC)",
                                          "after_utc": "Acquisition après (UTC)", "area_ha": "Aire (ha)"}),
        "Villages": ("{name}", {"zone": "Zone pilote", "village_id": "Identifiant OSM", "source": "Source"}),
        "Alerts": ("Point chaud près de {village_name}", {"detected_at_utc": "Observation (UTC)",
                    "distance_m": "Distance (m)", "confidence": "Confiance", "processing_mode": "Mode"}),
    }[layer]
    return {"title": title, "fieldInfos": [{"fieldName": field, "label": label, "visible": True}
                                          for field, label in fields.items()]}


def product_path(settings: dict, layer: str) -> Path:
    if layer == "Severity":
        return output_dir(settings) / "burn/burn_severity.geojson"
    if layer == "Villages":
        return data_dir(settings) / settings["paths"]["villages"]
    base = output_dir(settings) / "alerts"
    return next((p for p in (base / "live_send/alerts.geojson", base / "live_dry_run/alerts.geojson")
                 if p.is_file()), base / "live_dry_run/alerts.geojson")


def prepare(settings: dict, layer: str, path: Path, *, allow_replay: bool = False) -> tuple[dict, list]:
    """Prepare a metadata-rich feature-layer definition and validated Esri JSON."""
    schema = SCHEMAS[layer]
    geo = json.loads(path.read_text(encoding="utf-8"))
    if geo.get("type") != "FeatureCollection" or geo.get("crs"):
        raise ValueError(f"GeoJSON RFC 7946 attendu : {path}")
    spatial_ref = {"wkid": 4326}
    definition = {"id": 0, "name": settings["arcgis"]["layers"][layer]["title"],
                  "type": "Feature Layer", "objectIdField": "OBJECTID",
                  "geometryType": "esriGeometryPolygon" if layer == "Severity" else "esriGeometryPoint",
                  "spatialReference": spatial_ref, "description": DESCRIPTIONS[layer],
                  "copyrightText": ATTRIBUTION[layer], "capabilities": "Query,Create,Update,Editing",
                  "drawingInfo": {"renderer": renderer(layer, settings)},
                  "fields": [{"name": "OBJECTID", "alias": "OBJECTID", "type": "esriFieldTypeOID",
                              "nullable": False, "editable": False},
                             {"name": "gw_key", "alias": "Identifiant GhabaWatch", "type": TYPES["s"],
                              "length": 80, "nullable": False, "editable": True}],
                  "indexes": [{"name": "UX_GW_KEY", "fields": "gw_key", "isUnique": True,
                               "isAscending": True}]}
    west, south, east, north = zone_shapes(settings).total_bounds
    definition["extent"] = dict(xmin=west, ymin=south, xmax=east, ymax=north, spatialReference=spatial_ref)
    for name, kind in schema.items():
        field = dict(name=name, alias=name, type=TYPES[kind], nullable=True, editable=True)
        if kind == "s":
            field["length"] = 512
        definition["fields"].append(field)

    records, keys = [], set()
    for feature in geo["features"]:
        geom = shape(feature["geometry"])
        bounds = geom.bounds
        if (geom.is_empty or not geom.is_valid or geom.has_z
                or not (-180 <= bounds[0] <= bounds[2] <= 180 and -90 <= bounds[1] <= bounds[3] <= 90)):
            raise ValueError("Géométrie hors limites ou invalide")
        props = feature["properties"]
        if not schema.keys() <= props.keys():
            raise ValueError(f"Attributs manquants : {sorted(schema.keys() - props.keys())}")
        attrs = {name: str(props[name]) if kind == "s" and props[name] is not None else props[name]
                 for name, kind in schema.items()}
        if layer == "Alerts" and attrs["processing_mode"] not in (
            {"LIVE_SEND", "LIVE_DRY_RUN", "HISTORICAL_REPLAY"} if allow_replay else {"LIVE_SEND", "LIVE_DRY_RUN"}
        ):
            raise ValueError("Mode d’alerte exclu de cette publication")
        if layer == "Severity" and geom.geom_type in {"Polygon", "MultiPolygon"}:
            parts = [geom] if geom.geom_type == "Polygon" else geom.geoms
            rings = [list(ring.coords) for part in parts for poly in [orient(part, sign=-1)]
                     for ring in [poly.exterior, *poly.interiors]]
            geometry = {"rings": rings, "spatialReference": spatial_ref}
            key = stable_id(attrs["event_id"], attrs["severity_code"], normalize(geom).wkb_hex)
        elif layer != "Severity" and geom.geom_type == "Point":
            geometry = {"x": geom.x, "y": geom.y, "spatialReference": spatial_ref}
            key = attrs["village_id" if layer == "Villages" else "alert_id"]
        else:
            raise ValueError("Type de géométrie incompatible avec la couche")
        if not key or key in keys or len(key) > 80:
            raise ValueError(f"Clé de publication manquante, dupliquée ou trop longue : {key}")
        keys.add(key)
        records.append({"attributes": attrs | {"gw_key": key}, "geometry": geometry})
    return definition, records


def connect(home: bool):
    from arcgis.gis import GIS

    if home:
        return GIS("home")
    if profile := os.getenv("ARCGIS_PROFILE"):
        return GIS(profile=profile)
    if client := os.getenv("ARCGIS_CLIENT_ID"):
        return GIS(os.getenv("ARCGIS_URL") or "https://www.arcgis.com", client_id=client)
    raise ValueError("Configurer ARCGIS_PROFILE, ARCGIS_CLIENT_ID ou --home")


def check_group(gis, cfg: dict, *, create: bool):
    me = gis.users.me
    if me is None or not gis.properties.get("id"):
        raise PermissionError("Connexion à l’organisation ArcGIS Online requise")
    required = {"portal:user:shareToGroup"}
    if create:
        required |= {"portal:user:createItem", "portal:publisher:publishFeatures"}
    if me.role != "org_admin" and not required <= set(me.privileges or []):
        raise PermissionError("Privilèges ArcGIS de publication ou partage insuffisants")
    if not cfg.get("group_id"):
        groups = gis.groups.search(query=f'title:"{cfg["group"]}"', max_groups=30)
        matches = [(g.title, g.id) for g in groups if g.title == cfg["group"]]
        raise ValueError(f"Renseigner group_id après vérification des groupes proposés : {matches}")
    group = gis.groups.get(cfg["group_id"])
    if group is None or group.title != cfg["group"]:
        raise ValueError("Identifiant du groupe GhabaWatch invalide")
    members = group.get_members()
    if me.username not in [members["owner"], *members["admins"], *members["users"]]:
        raise PermissionError("Le compte ne fait pas partie du groupe configuré")
    return me, group


def upsert(layer, records: list, *, snapshot: bool) -> None:
    indexed = {}
    for row in layer.query(where="1=1", out_fields="OBJECTID,gw_key", return_geometry=False).features:
        attrs = row.attributes
        key = attrs["gw_key"]
        if not key or key in indexed:
            raise ValueError("La couche cible contient des clés invalides ou dupliquées")
        indexed[key] = attrs["OBJECTID"]
    if snapshot and indexed.keys() - {record["attributes"]["gw_key"] for record in records}:
        raise ValueError("L’instantané laisse des entités obsolètes ; vérifier la couche avant remplacement")
    for start in range(0, len(records), 200):
        adds, updates = [], []
        for row in records[start:start + 200]:
            key = row["attributes"]["gw_key"]
            if key in indexed:
                updates.append(row | {"attributes": row["attributes"] | {"OBJECTID": indexed[key]}})
            else:
                adds.append(row)
        result = layer.edit_features(adds=adds or None, updates=updates or None, rollback_on_failure=True)
        for action, expected in (("addResults", adds), ("updateResults", updates)):
            responses = result.get(action, [])
            if len(responses) != len(expected) or any(not row.get("success") for row in responses):
                raise RuntimeError(f"Échec d’écriture ArcGIS : {result}")


def apply(settings: dict, layer_name: str, definition: dict, records: list, *, home: bool, update: bool,
          allow_shared_update: bool = False, create: bool = False) -> str:
    cfg = settings["arcgis"]
    target = cfg["layers"][layer_name]
    if ((target["item_id"] and (not update or create))
            or (not target["item_id"] and (not create or update))):
        raise ValueError("Arrêt avant connexion : renseigner l’item et --update ou autoriser --create")
    if target["item_id"] and not re.fullmatch(r"[0-9a-fA-F]{32}", target["item_id"]):
        raise ValueError("Identifiant ArcGIS invalide")
    from arcgis.features import FeatureLayerCollection

    gis = connect(home)
    me, group = check_group(gis, cfg, create=not target["item_id"])
    if target["item_id"]:
        item = gis.content.get(target["item_id"])
        if (item is None or item.owner != me.username or item.type != "Feature Service"
                or "Hosted Service" not in (item.typeKeywords or []) or item.access == "public"):
            raise PermissionError("Type, propriétaire ou accès de la couche incompatible")
        if item.access != "private" and not allow_shared_update:
            raise PermissionError("Une couche partagée requiert --allow-shared-update")
        if item.access == "org":
            raise PermissionError("Couche partagée à toute l’organisation ; choisir une cible dédiée")
        if item.access != "private" and {entry.id for entry in item.sharing.groups.list()} != {group.id}:
            raise PermissionError("Partages de la couche non limités au groupe configuré")
        if item.title != target["title"] or len(item.layers) != 1:
            raise ValueError("La structure de la couche cible diffère de la définition attendue")
        layer = item.layers[0]
        fields = {field["name"]: field["type"] for field in layer.properties.fields}
        if (layer.properties.geometryType != definition["geometryType"]
                or layer.properties.extent.spatialReference.wkid != 4326
                or any(fields.get(field["name"]) != field["type"] for field in definition["fields"])):
            raise ValueError("Schéma ArcGIS incompatible avec le module")
    else:
        matches = gis.content.search(query=f'title:"{target["title"]}" AND type:"Feature Service"', max_items=100)
        if any(item.title == target["title"] for item in matches):
            raise ValueError("Une couche de ce titre est visible. Vérifier son ID avant toute création.")
        item = gis.content.create_service(
            name=target["title"], service_type="featureService",
            create_params={"name": target["title"], "capabilities": "Query,Create,Update,Editing",
                           "spatialReference": {"wkid": 4326}},
        )
        print(f"Item créé : {item.id}. Consigner cet ID même si une étape suivante échoue.", flush=True)
        collection = FeatureLayerCollection.fromitem(item)
        result = collection.manager.add_to_definition({"layers": [definition]})
        if not result.get("success"):
            raise RuntimeError(f"Définition refusée pour {item.id} : {result}")
        layer = FeatureLayerCollection.fromitem(gis.content.get(item.id)).layers[0]
        if not item.update(item_properties={
            "description": DESCRIPTIONS[layer_name], "accessInformation": ATTRIBUTION[layer_name],
            "snippet": "GhabaWatch • SUP’COM • Module 06", "tags": "GhabaWatch,SUPCOM,PostFire",
        }):
            raise RuntimeError(f"Métadonnées non mises à jour pour {item.id}")
    upsert(layer, records, snapshot=layer_name != "Alerts")
    if not item.sharing.groups.add(group=group):
        raise RuntimeError(f"Publication effectuée pour {item.id} ; vérifier le partage du groupe")
    return item.id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layer", choices=SCHEMAS, required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--allow-replay", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--create", action="store_true")
    parser.add_argument("--allow-shared-update", action="store_true")
    parser.add_argument("--check-access", action="store_true")
    parser.add_argument("--home", action="store_true")
    args = parser.parse_args()
    settings = load_settings()
    target = settings["arcgis"]["layers"][args.layer]
    if args.check_access:
        me, group = check_group(connect(args.home), settings["arcgis"], create=not target["item_id"])
        print(f"Accès vérifié pour {me.username} et le groupe {group.title} ({group.id})")
        return
    path = args.input or product_path(settings, args.layer)
    if args.apply and args.allow_replay:
        parser.error("La relecture historique est limitée à l’aperçu")
    if args.apply and args.update == args.create:
        parser.error("--apply requiert exactement une opération : --update ou --create")
    if args.apply and args.layer == "Alerts":
        health = json.loads(path.with_name("run_summary.json").read_text(encoding="utf-8"))
        minimum = datetime.now(timezone.utc) - timedelta(hours=settings["alert"]["max_source_age_hours"])
        if (health.get("status") not in {"ok", "ok_empty"}
                or health.get("mode") not in {"LIVE_DRY_RUN", "LIVE_SEND"}
                or health.get("alerts_geojson_sha256") != file_sha256(path)
                or datetime.fromisoformat(health["updated_utc"]) < minimum):
            parser.error("Une exécution VIIRS réussie doit accompagner les alertes à publier")
    if args.apply and args.layer == "Severity":
        quality = json.loads(path.with_name("preprocessing_quality.json").read_text(encoding="utf-8"))
        metadata = json.loads(path.with_name("burn_analysis_metadata.json").read_text(encoding="utf-8"))
        if not quality.get("accepted") or any(
            "synthetic" in metadata[phase]["source"].casefold() for phase in ("before", "after")
        ):
            parser.error("Les données Sentinel-2 doivent passer le contrôle qualité")
    definition, records = prepare(settings, args.layer, path, allow_replay=args.allow_replay)
    if args.apply and args.layer == "Alerts" and (health["alerts"] != len(records)
            or any(row["attributes"]["processing_mode"] != health["mode"] for row in records)):
        parser.error("Le flux d’alertes ne correspond pas au cycle de collecte")
    print(json.dumps({"mode": "apply" if args.apply else "preview", "file": str(path), "features": len(records),
                      "item_id": target["item_id"], "group_id": settings["arcgis"]["group_id"],
                      "definition": definition, "popupInfo": popup(args.layer)}, indent=2, ensure_ascii=False))
    if args.apply:
        print(apply(settings, args.layer, definition, records, home=args.home, update=args.update,
                    allow_shared_update=args.allow_shared_update, create=args.create))


if __name__ == "__main__":
    main()
