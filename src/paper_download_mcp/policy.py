"""Pure policy functions: publisher inference, UT normalization, path planning.

These are side-effect free and fully unit-testable without a database.
"""
from __future__ import annotations

import os
import re

# DOI-prefix -> publisher. Reuses the YRB3 prefix conventions.
_DOI_PREFIX_PUBLISHERS: list[tuple[str, str]] = [
    (r"^10\.1016", "Elsevier"),
    (r"^10\.1007", "Springer"),
    (r"^10\.3390", "MDPI"),
    (r"^10\.1002", "Wiley"),
    (r"^10\.1046", "Wiley"),
    (r"^10\.1111", "Wiley"),
    (r"^10\.1029", "Wiley-AGU"),
    (r"^10\.3389", "Frontiers"),
    (r"^10\.1080", "Taylor-Francis"),
    (r"^10\.4028", "Scientific.net"),
    (r"^10\.1038", "Nature"),
    (r"^10\.5194", "Copernicus"),
    (r"^10\.1109", "IEEE"),
    (r"^10\.1371", "PLOS"),
    (r"^10\.1088", "IOP"),
    (r"^10\.1061", "ASCE"),
    (r"^10\.1186", "BMC"),
    (r"^10\.1021", "ACS"),
    (r"^10\.1093", "Oxford"),
    (r"^10\.1039", "RSC"),
]
_COMPILED = [(re.compile(p), name) for p, name in _DOI_PREFIX_PUBLISHERS]

UNKNOWN_PUBLISHER = "unknown-publisher"
UNKNOWN_YEAR = "unknown-year"


def infer_publisher(doi: str | None, source_title: str | None = None) -> str:
    """Infer a publisher directory name from a DOI prefix.

    Falls back to ``unknown-publisher`` when no prefix matches. The optional
    source_title is reserved for future heuristics but does not override the
    DOI prefix match in this version.
    """
    if not doi:
        return UNKNOWN_PUBLISHER
    for pattern, name in _COMPILED:
        if pattern.match(doi):
            return name
    return UNKNOWN_PUBLISHER


def normalize_ut(ut: str) -> str:
    """Normalize a WoS UT into a filesystem-safe token.

    Convention (YRB3): ``WOS:`` -> ``WOS_`` so the UT becomes a valid filename.
    """
    if not ut:
        return ut
    return ut.replace("WOS:", "WOS_")


def _year_segment(year: int | None) -> str:
    return str(year) if year else UNKNOWN_YEAR


def _publisher_segment(publisher: str | None) -> str:
    return publisher or UNKNOWN_PUBLISHER


def plan_output_path(
    output_dir: str,
    publication_year: int | None,
    publisher: str | None,
    ut: str,
) -> str:
    """Compute the deterministic canonical path for a UT's PDF.

    Layout: ``<output_dir>/<year>/<publisher>/WOS_<ut>.pdf``

    The path is computed only; no directories or files are created.
    """
    year_seg = _year_segment(publication_year)
    pub_seg = _publisher_segment(publisher)
    filename = f"{normalize_ut(ut)}.pdf"
    return os.path.join(output_dir, year_seg, pub_seg, filename)
