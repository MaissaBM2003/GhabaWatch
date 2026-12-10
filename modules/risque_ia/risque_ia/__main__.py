from __future__ import annotations

import argparse
import sys

from .common import load_config


def main():
    parser = argparse.ArgumentParser(description="GhabaWatch IA : simulation historique CPU à J+1")
    parser.add_argument("--config", help="Chemin vers config.json ; chemins relatifs à ce fichier")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ["grid", "worldcover", "weather", "firms", "prepare-firms", "dataset", "train", "test", "status", "preview-cover"]:
        commands.add_parser(name)
    importer = commands.add_parser("import-firms", help="Attester la couverture de son propre export d'archive complet")
    importer.add_argument("--csv", required=True)
    importer.add_argument("--zone", required=True)
    importer.add_argument("--utc-start", required=True, help="Premier jour UTC demandé, inclus")
    importer.add_argument("--utc-end", required=True, help="Dernier jour UTC demandé, inclus")
    importer.add_argument("--source-url", default="https://firms.modaps.eosdis.nasa.gov/download/")
    importer.add_argument("--gaps", help="JSON liste de dates locales manquantes (YYYY-MM-DD)")
    exporter = commands.add_parser("export")
    exporter.add_argument("--date")
    evaluation = commands.add_parser("evaluate-exports", help="Test figé sur exports nationaux SP et NRT, rapports séparés et couverture explicite")
    evaluation.add_argument("--archive", required=True)
    evaluation.add_argument("--nrt", required=True)
    args = parser.parse_args()
    cfg = load_config(args.config)
    from . import dataset, export, grid, model, sources
    if args.command == "grid":
        grid.save_grid(cfg)
    elif args.command == "worldcover":
        sources.fetch_worldcover(cfg)
    elif args.command == "weather":
        sources.fetch_weather(cfg)
    elif args.command == "firms":
        sources.fetch_firms(cfg)
    elif args.command == "import-firms":
        sources.import_firms(cfg, args.csv, args.zone, args.utc_start, args.utc_end, args.source_url, args.gaps)
    elif args.command == "prepare-firms":
        sources.prepare_firms(cfg)
    elif args.command == "dataset":
        dataset.build_dataset(cfg)
    elif args.command == "train":
        model.train(cfg)
    elif args.command == "test":
        model.test_final(cfg)
    elif args.command == "evaluate-exports":
        from .evaluate_exports import run_evaluation
        run_evaluation(cfg, args.archive, args.nrt)
    elif args.command == "export":
        export.export_date(cfg, args.date)
    elif args.command == "preview-cover":
        export.plot_map(grid.load_grid(cfg, forest=True), cfg, cfg["output_dir"] / "GW_IA_CouvertArbore.png", "Couvert arboré ESA WorldCover 2021 — approximation forestière")
    elif args.command == "status":
        for path in ["processed/GW_IA_Grille.geojson", "processed/GW_IA_MaillesBoisees.geojson", "processed/weather.csv",
                     "raw/firms/coverage.json", "processed/dataset.csv.gz", "models/random_forest.joblib"]:
            print(f"{'OK' if (cfg['data_dir'] / path).exists() else 'MANQUANT'} {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError) as exc:
        print(f"ÉTAPE NON EXÉCUTÉE : {exc}", file=sys.stderr)
        sys.exit(2)
