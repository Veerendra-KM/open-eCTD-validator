"""Locate bundled profile manifests in installed and source-checkout layouts."""

from pathlib import Path


def default_profile_directory() -> Path:
    """Return the packaged profiles, falling back to the repository's profiles/."""
    packaged = Path(__file__).resolve().parent / "data" / "profiles"
    if packaged.is_dir():
        return packaged
    return Path(__file__).resolve().parents[2] / "profiles"
