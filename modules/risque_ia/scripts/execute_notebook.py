"""Exécuter la démonstration réelle sans modifier le notebook source versionné."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient

module = Path(__file__).resolve().parents[1]
source = module / "notebooks" / "01_demonstration.ipynb"
notebook = nbformat.read(source, as_version=4)
nbformat.validate(notebook)
NotebookClient(notebook, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(module)}}).execute()
destination = module / "outputs" / "01_demonstration.execute.ipynb"
nbformat.write(notebook, destination)
print(f"Notebook exécuté : {destination}")
