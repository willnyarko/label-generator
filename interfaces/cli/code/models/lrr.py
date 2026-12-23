"""LRR, the label-ready record, holds everything one printed label needs.
It is where reading a source ends and writing labels begins.

A YCAR record is derived into one LRR row per folder label and one per box label, and the Word and CSV writers read only these rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Literal, Optional

MISSING_BOX_SENTINEL = "10001"

NumberingScheme = Literal["through-collection", "per-box"]
# "show" preserves numbering-dependent output for earlier scripts and desktop clients.
BoxFolderText = Literal["omit", "range", "count", "show"]


@dataclass
class FolderLRR:

    collection: str
    call_number: str
    box: str
    folder: Optional[str]
    container_type: Optional[str]
    ancestors: list[str] = field(default_factory=list)
    folder_title: str = ""
    folder_dates: str = ""
    # A physical folder can appear under more than one top-level component.
    aggregate_numbers: set[int] = field(default_factory=set)
    placeholder_box: bool = False

    @property
    def series(self) -> str:
        return self.ancestors[0] if self.ancestors else ""

    def to_row(self, depth: int = 1) -> dict[str, Any]:
        return {
            "COLLECTION": self.collection,
            "CALL_NO.": self.call_number,
            "BOX": self.box,
            "FOLDER": self.folder,
            "CONTAINER_TYPE": self.container_type,
            **_numbered("C{:02d}_ANCESTOR", self.ancestors, depth),
            "FOLDER TITLE": self.folder_title,
            "FOLDER DATES": self.folder_dates,
        }


@dataclass
class BoxLRR:

    repository: str
    collection: str
    call_number: str
    box: str
    folder_count: Optional[str]
    first_folder: Optional[str] = None
    last_folder: Optional[str] = None
    container_type: Optional[str] = None
    all_series: list[str] = field(default_factory=list)
    placeholder_box: bool = False
    # Assigned identifiers for the whole box, before any selection by series.
    folder_numbers: tuple[str, ...] = field(default=(), repr=False)
    folder_text_mode: Optional[BoxFolderText] = None

    def with_folder_text(self, mode: BoxFolderText | bool) -> BoxLRR:
        """Project only the requested box fields. Never change the underlying folder rows."""
        if isinstance(mode, bool):
            mode = "show" if mode else "omit"
        if mode == "show" or mode == self.folder_text_mode:
            return self
        if mode in ("omit", "count"):
            count = self.folder_count if mode == "count" else None
            return replace(self, folder_text_mode=mode, folder_count=count,
                           first_folder=None, last_folder=None, folder_numbers=())
        if mode != "range":
            raise ValueError(f"Unknown box folder text choice: {mode}")
        numbers = self.folder_numbers
        if not numbers:  # Already summarized rows can supply just the endpoints.
            return replace(self, folder_text_mode=mode, folder_count=None)
        return replace(self, folder_text_mode=mode, folder_count=None, first_folder=numbers[0],
                       last_folder=numbers[-1] if len(numbers) > 1 else None)

    @property
    def series(self) -> str:
        return self.all_series[0] if self.all_series else ""

    def to_row(self, width: int = 1) -> dict[str, Any]:
        return {
            "REPOSITORY": self.repository,
            "COLLECTION": self.collection,
            "CALL_NO.": self.call_number,
            "BOX": self.box,
            "FOLDER_COUNT": self.folder_count,
            "FIRST_FOLDER": self.first_folder,
            "LAST_FOLDER": self.last_folder,
            "CONTAINER_TYPE": self.container_type,
            **_numbered("SERIES_{}", self.all_series, width),
        }


def _numbered(pattern: str, values: list[str], width: int) -> dict[str, Optional[str]]:
    padded = values + [None] * (width - len(values))
    return {pattern.format(n): v for n, v in enumerate(padded[:width], start=1)}


@dataclass(frozen=True)
class ParentFolder:
    """A location to review, separate from the rows used by every label writer."""
    box: str
    folder: str
    aggregate: int
    child_count: int


@dataclass
class LrrBundle:
    folders: list[FolderLRR] = field(default_factory=list)
    boxes: list[BoxLRR] = field(default_factory=list)
    stated_scheme: Optional[NumberingScheme] = None  # the scheme the source's own folder numbers show
    numbering: NumberingScheme = "per-box"  # the scheme the folders are numbered by
    stated_folders: int = 0  # folders whose number the source states
    # Menu order is source order. None groups the leaves directly under the resource.
    aggregates: list[Optional[str]] = field(default_factory=list)
    # The CSV columns for ancestors and series, sized to the whole collection, so a run
    # for part of it writes the same columns as a run for all of it.
    ancestor_columns: int = 1
    series_columns: int = 1
    parent_folders_to_review: list[ParentFolder] = field(default_factory=list)

    def folders_as_dicts(self) -> list[dict[str, Any]]:
        return [f.to_row(self.ancestor_columns) for f in self.folders]

    def boxes_as_dicts(self) -> list[dict[str, Any]]:
        return [b.to_row(self.series_columns) for b in self.boxes]
