"""Output paths scoped to generated project artifacts."""

from pathlib import Path


def generated_path(path: Path, directory: str, *, file: bool = False) -> Path:
    workspace = Path.cwd().resolve()
    root = (workspace / directory).resolve()
    target = path.resolve()
    if (
        not root.is_relative_to(workspace)
        or not target.is_relative_to(root)
        or (file and target == root)
    ):
        raise ValueError(f"Output must be inside the project's {directory}/ directory")
    return target
