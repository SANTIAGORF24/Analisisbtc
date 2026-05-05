"""Ruta raíz del proyecto desde cualquier script."""

from pathlib import Path


def project_root(for_path: Path) -> Path:
    p = Path(for_path).resolve()
    if "pages" in p.parts[-2:]:
        return p.parents[1]
    return p.parent
