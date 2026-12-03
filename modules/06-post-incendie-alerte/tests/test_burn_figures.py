import errno
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from scripts import burn_figures


def test_atomic_replacement_of_existing_png(tmp_path):
    path = tmp_path / "map.png"
    path.write_bytes(b"original")
    burn_figures.replace_png(path, b"new")
    assert path.read_bytes() == b"new"
    assert list(tmp_path.iterdir()) == [path]


def test_einval_uses_one_complete_alternate_set(tmp_path, monkeypatch, caplog):
    output = tmp_path / "burn"
    output.mkdir()
    blocked = output / "comparison.png"
    blocked.write_bytes(b"original")
    replace = Path.replace

    def fail_on_existing_png(self, target):
        if target == blocked:
            raise OSError(errno.EINVAL, "Invalid argument", str(target))
        return replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_on_existing_png)
    images = {"comparison.png": b"new", "mask.png": b"mask"}
    result = burn_figures.write_figures(output, images)
    assert len({Path(path).parent for path in result.values()}) == 1
    assert all(Path(path).parent != output for path in result.values())
    assert {name: Path(path).read_bytes() for name, path in result.items()} == images
    assert blocked.read_bytes() == b"original"
    assert not list(output.glob("*.tmp"))
    assert "Ensemble des figures enregistré" in caplog.text


def test_report_both_export_errors(tmp_path, monkeypatch):
    def deny(*args):
        raise OSError(errno.EROFS, "volume en lecture seule")

    monkeypatch.setattr(burn_figures, "replace_png", deny)
    with pytest.raises(OSError, match="Export PNG impossible.*GW_OUTPUT_DIR"):
        burn_figures.write_figures(tmp_path / "burn", {"test.png": b"plot"})


def test_figure_closed_after_render_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError(errno.EINVAL, "Erreur de rendu")

    previous = set(plt.get_fignums())
    with pytest.raises(OSError, match="moteur Matplotlib"):
        with burn_figures.figure({}, "test.png", (3, 3)) as (fig, ax):
            ax.plot([0, 1])
            monkeypatch.setattr(fig, "savefig", fail)
    assert set(plt.get_fignums()) == previous
