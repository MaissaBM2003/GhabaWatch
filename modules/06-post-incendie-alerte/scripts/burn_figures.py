"""Render French cartography and publish each figure with a controlled replacement."""

import argparse
from contextlib import contextmanager
import errno
from io import BytesIO
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp
from time import sleep

import geopandas as gpd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap, TwoSlopeNorm
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator
from mpl_toolkits.axes_grid1.anchored_artists import AnchoredSizeBar
import numpy as np
import pandas as pd
from rasterio.plot import plotting_extent

from .config import data_dir, load_settings, output_dir, write_json
from .preprocess import Grid

INK = "#22323c"
MUTED = "#4c5d68"
PAPER = "#fafbfc"
MASK_COLORS = ["#c46f82", "#3b817d"]
SOURCE = "Contient des données Copernicus Sentinel-2 modifiées (2026)."
FILES = (
    "before_after_comparison.png",
    "dnbr_continuous.png",
    "burn_severity.png",
    "severity_area_distribution.png",
    "burn_severity_viirs.png",
    "valid_pixel_mask.png",
)


def replace_png(path: Path, payload: bytes) -> None:
    """Write beside the destination and close the temporary handle before os.replace."""
    stream = NamedTemporaryFile(dir=path.parent, prefix=".gw-", suffix=".png.tmp", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(payload)
        for attempt in range(3):
            try:
                temporary.replace(path)
                return
            except OSError as exc:
                transient = (getattr(exc, "winerror", None) in (5, 32, 33)
                             or exc.errno in (errno.EACCES, errno.EBUSY, errno.EPERM))
                if not transient or attempt == 2:
                    raise
                sleep(0.12 * (attempt + 1))
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            logging.warning("Fichier temporaire à nettoyer : %s", temporary, exc_info=True)


def write_figures(output: Path, images: dict[str, bytes]) -> dict[str, str]:
    """Keep a complete alternate figure set when the target directory cannot be updated."""
    failed_path = output
    try:
        output.mkdir(parents=True, exist_ok=True)
        for name, payload in images.items():
            failed_path = output / name
            replace_png(failed_path, payload)
    except OSError as original:
        alternate = None
        try:
            alternate = Path(mkdtemp(prefix=f"{output.name}-figures-", dir=output.parent))
            for name, payload in images.items():
                replace_png(alternate / name, payload)
        except OSError as fallback:
            raise OSError(
                f"Export PNG impossible vers {failed_path} ({original}) et vers "
                f"{alternate or output.parent} ({fallback}). Fermer les fichiers ouverts "
                "ou définir GW_OUTPUT_DIR vers un dossier local accessible en écriture."
            ) from fallback
        logging.warning("Export PNG vers %s impossible (%s). Ensemble des figures enregistré dans %s.",
                        failed_path, original, alternate)
        output = alternate
    return {name: str((output / name).resolve()) for name in images}


@contextmanager
def figure(images: dict[str, bytes], name: str, figsize: tuple, *, columns: int = 1):
    """Render a figure into memory and release it even if plotting or rendering fails."""
    fig = Figure(figsize=figsize, layout="constrained", facecolor="white")
    FigureCanvasAgg(fig)
    try:
        yield fig, fig.subplots(1, columns)
        with BytesIO() as stream:
            fig.savefig(stream, format="png", dpi=250, facecolor=fig.get_facecolor(),
                        metadata={"Title": Path(name).stem, "Author": "GhabaWatch · SUP’COM"})
            images[name] = stream.getvalue()
    except OSError as exc:
        raise OSError(f"Le moteur Matplotlib ne peut pas générer {name} : {exc}") from exc
    finally:
        fig.clear()


def map_axes(ax, extent: tuple, *, ylabel: bool = True, decorations: bool = True) -> None:
    west, east, south, north = extent
    ax.set(xlim=(west, east), ylim=(south, north), facecolor=PAPER, xlabel="Est UTM (km)")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(MaxNLocator(nbins=4, min_n_ticks=3))
        axis.set_major_formatter(FuncFormatter(lambda x, _: f"{x / 1000:g}".replace(".", ",")))
    ax.tick_params(labelsize=9, colors=MUTED, pad=3)
    if ylabel:
        ax.set_ylabel("Nord UTM (km)")
    else:
        ax.tick_params(axis="y", labelleft=False)
    for spine in ax.spines.values():
        spine.set_color("#cdd6db")
    if decorations:
        width = east - west
        size = max((v for v in (10, 20, 50, 100, 200, 500, 1000, 2000) if v <= width / 4), default=width / 5)
        label = f"{size / 1000:g} km" if size >= 1000 else f"{size:g} m"
        ax.add_artist(AnchoredSizeBar(ax.transData, size, label, "lower right", pad=0.5,
                                      borderpad=0.8, sep=3, frameon=True, size_vertical=width * 0.004,
                                      color=INK, fontproperties={"size": 8}))
        ax.annotate("N", xy=(0.96, 0.96), xytext=(0.96, 0.88), xycoords="axes fraction",
                    textcoords="axes fraction", ha="center", va="top", fontsize=10, weight="bold",
                    color=INK, arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.2},
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})


def title(fig, heading: str, detail: str) -> None:
    fig.suptitle(f"{heading}\n{detail}", color=INK, fontsize=15, weight="bold", linespacing=1.4)


def map_sources(grid: Grid, extra: str = "") -> str:
    units = int(round(abs(grid.transform.a)))
    return f"{SOURCE} {extra}\nWGS 84 / UTM 32N ({grid.crs}) · Résolution {units} m · GhabaWatch / SUP’COM".strip()


def phase_caption(metadata: dict, phase: str) -> str:
    scene = metadata[phase]
    platform = scene.get("cdse", {}).get("platform")
    if platform in {"S2A", "S2B", "S2C"}:
        platform = "Sentinel-2" + platform[-1]
    elif "synthetic" in scene["source"].casefold():
        platform = "Données synthétiques"
    else:
        platform = "Sentinel-2"
    year, month, day = scene["acquisition_utc"][:10].split("-")
    return f"{platform} · {day}/{month}/{year}"


def class_legend(severity: dict) -> list:
    labels = ("Gain possible", "Faible changement", "Sévérité faible", "Sévérité modérée faible",
              "Sévérité modérée forte", "Sévérité forte")
    return [Patch(facecolor=color, edgecolor="#59666e", linewidth=0.35, label=label)
            for color, label in zip(severity["colors"], labels)]


def overlay_hotspots(ax, path: Path | None, extent: tuple, grid: Grid) -> int:
    if path is None:
        raise ValueError("Fichier FIRMS absent pour la carte VIIRS")
    fires = pd.read_csv(path, usecols=["longitude", "latitude"])
    points = gpd.GeoSeries(gpd.points_from_xy(fires.longitude, fires.latitude), crs=4326).to_crs(grid.crs)
    west, east, south, north = extent
    points = points.cx[west:east, south:north]
    ax.scatter(points.x, points.y, marker="o", s=13, color="#172934", edgecolor="white", linewidth=0.55,
               zorder=5, label=f"Détections VIIRS ({len(points)})")
    return len(points)


def render(output: Path, grid: Grid, first: np.ndarray, second: np.ndarray, difference: np.ndarray,
           classes: np.ndarray, area: np.ndarray, metadata: dict, hotspots: Path | None) -> dict[str, str]:
    """Render from the actual arrays on their georeferenced grid; no resampling for display."""
    images = {}
    extent = plotting_extent(first, grid.transform)
    severity = metadata["severity"]
    valid = np.isfinite(difference)
    phase_pair = f"{phase_caption(metadata, 'before')} → {phase_caption(metadata, 'after')}"
    synthetic = any("synthetic" in metadata[phase]["source"].casefold() for phase in ("before", "after"))
    region = "Validation synthétique" if synthetic else "Jebel Bargou"
    credit = (f"Rasters de test synthétiques · {grid.crs} · GhabaWatch / SUP’COM" if synthetic else map_sources(grid))
    cmap = ListedColormap(severity["colors"])
    class_norm = BoundaryNorm(np.arange(0.5, 7.5), cmap.N)
    styles = {"extent": extent, "interpolation": "nearest"}

    with figure(images, FILES[0], (10.5, 6.1), columns=2) as (fig, axes):
        for i, (ax, array, phase, label) in enumerate(zip(axes, (first, second), ("before", "after"),
                                                       ("Avant", "Après"))):
            image = ax.imshow(np.where(valid, array, np.nan), cmap="BrBG", vmin=-1, vmax=1, **styles)
            map_axes(ax, extent, ylabel=i == 0, decorations=i == 1)
            ax.set_title(f"{label} · {phase_caption(metadata, phase)}", color=INK, fontsize=10.5)
        fig.colorbar(image, ax=axes, location="bottom", shrink=0.65, aspect=30, label="NBR",
                     extend="both").ax.tick_params(labelsize=9)
        title(fig, "NBR avant et après l’incendie", f"{region} · Domaine valide commun")
        fig.supxlabel(credit, fontsize=8, color=MUTED, ha="center")

    with figure(images, FILES[1], (8.4, 8.1)) as (fig, ax):
        interval = TwoSlopeNorm(vmin=-0.15, vcenter=0, vmax=1.1)
        colors = LinearSegmentedColormap.from_list("burn_change", ["#277773", "#fbf8ee", "#f4aa53", "#842641"])
        image = ax.imshow(difference, cmap=colors, norm=interval, **styles)
        map_axes(ax, extent)
        fig.colorbar(image, ax=ax, location="bottom", shrink=0.8, aspect=32, extend="both",
                     ticks=[-0.15, 0, 0.10, 0.27, 0.44, 0.66, 1.0], label="dNBR (avant − après)",
                     format=FuncFormatter(lambda x, _: f"{x:.2f}".replace(".", ","))).ax.tick_params(labelsize=9)
        title(fig, "Variation continue du NBR", f"{region} · {phase_pair}")
        fig.supxlabel(credit, fontsize=8, color=MUTED, ha="center")

    for with_points, name in ((False, FILES[2]), (True, FILES[4])):
        if with_points and hotspots is None:
            continue
        with figure(images, name, (9.4, 8.4)) as (fig, ax):
            ax.imshow(np.ma.masked_equal(classes, 0), cmap=cmap, norm=class_norm, **styles)
            map_axes(ax, extent)
            figure_credit = credit
            handles = class_legend(severity)
            if with_points:
                overlay_hotspots(ax, hotspots, extent, grid)
                handles += ax.get_legend_handles_labels()[0]
                figure_credit = map_sources(grid, "NASA FIRMS VIIRS NOAA-20 / NOAA-21, 27–31 août 2026.")
            ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0,
                      fontsize=8.5, frameon=False, title="Classes de dNBR")
            title(fig, "Sévérité indicative et points chauds VIIRS" if with_points else "Sévérité indicative",
                  f"{region} · {phase_pair}")
            fig.supxlabel(figure_credit, fontsize=8, color=MUTED, ha="center")

    with figure(images, FILES[3], (8.7, 5.5)) as (fig, ax):
        hectares = [int((classes == code).sum()) * grid.pixel_hectares for code in range(1, 7)]
        bars = ax.barh([handle.get_label() for handle in class_legend(severity)], hectares,
                       color=severity["colors"], edgecolor="#59666e", linewidth=0.45, height=0.63)
        ax.invert_yaxis()
        ax.set_xlim(0, max(hectares) * 1.26)
        ax.set_xlabel("Superficie classée (ha)")
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.grid(axis="x", color="#e2e8eb", linewidth=0.75)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        labels = [f"{value:,.2f}".replace(",", "\u202f").replace(".", ",") for value in hectares]
        ax.bar_label(bars, labels=labels, padding=5, color=INK, fontsize=9)
        title(fig, "Superficies par classe de sévérité", f"{region} · {phase_pair}")
        fig.supxlabel(credit, fontsize=8, color=MUTED, ha="center")

    with figure(images, FILES[5], (8.7, 8.0)) as (fig, ax):
        ax.imshow(np.ma.array(valid.astype("uint8"), mask=~area), cmap=ListedColormap(MASK_COLORS),
                  vmin=0, vmax=1, **styles)
        map_axes(ax, extent)
        ax.legend(handles=[Patch(facecolor=MASK_COLORS[1], label="Valide aux deux dates"),
                           Patch(facecolor=MASK_COLORS[0], label="Invalide dans l’AOI"),
                           Patch(facecolor=PAPER, edgecolor="#cdd6db", label="Hors AOI")],
                  loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0, frameon=False, fontsize=9)
        pct = f"{100 * valid.sum() / area.sum():.3f}".replace(".", ",")
        title(fig, "Masque des pixels valides", f"{region} · {pct} % de couverture commune")
        fig.supxlabel(credit, fontsize=8, color=MUTED, ha="center")

    return write_figures(output, images)


def event_hotspots(settings: dict) -> Path | None:
    path = data_dir(settings) / "processed" / settings["event"]["filename"]
    if path.is_file():
        return path
    logging.warning("Carte VIIRS non produite : créer %s avec scripts.explore_firms.", path)
    return None


def main() -> None:
    """Refresh cartography from existing rasters without deriving new scientific products."""
    from .audit_burn import read_band

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    settings = load_settings()
    source = args.input or output_dir(settings) / "burn"
    destination = args.output or source
    metadata = json.loads((source / "burn_analysis_metadata.json").read_text(encoding="utf-8"))
    first, grid = read_band(source / "nbr_before.tif")
    arrays = [read_band(source / f"{name}.tif", grid)[0]
              for name in ("nbr_after", "dnbr", "burn_severity", "valid_pixel_mask")]
    second, difference, classes, mask = arrays
    paths = render(destination, grid, first, second, difference, classes, mask != 255, metadata,
                   event_hotspots(settings))
    write_json(Path(next(iter(paths.values()))).parent / "burn_figures.json", paths)
    print(json.dumps(paths, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
