"""Executa o configurador a partir da cópia local do guia."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "src/translation_project/configure.py"),
                   run_name="__main__")
