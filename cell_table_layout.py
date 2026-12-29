"""Fixed-width Unicode tables. Column positions are zero-based terminal cells."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from wcwidth import iter_graphemes, wcswidth, wcwidth

__all__ = ["TableLayout", "display_width", "pad_cell", "split_at_starts"]
__version__ = "0.1.0"

_CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]")


def _width(cluster: str) -> int:
    if cluster.isascii():
        return len(cluster)
    if len(cluster) == 1:
        return max(0, wcwidth(cluster))
    return max(0, wcswidth(cluster))


def display_width(text: str) -> int:
    """Return cell count. Legacy controls (including tabs) occupy one cell each."""
    if text.isascii():
        return len(text)
    return sum(map(_width, iter_graphemes(_CONTROLS.sub(" ", text))))


def pad_cell(text: str, width: int) -> str:
    """Left-align to a minimum width. Never truncate or modify existing text."""
    return text + " " * max(0, width - display_width(text))


def _offsets(text: str, positions: Sequence[int], *, strict: bool) -> list[int]:
    """Map ordered cell positions to string indices in one forward scan."""
    if text.isascii():
        if strict and len(text) > positions[-1]:
            raise ValueError("row exceeds table width")
        return [min(p, len(text)) for p in positions]
    offsets = []
    clusters = iter_graphemes(text if strict else _CONTROLS.sub(" ", text))
    index = column = 0
    for target in positions:
        while column < target:
            cluster = next(clusters, None)
            if cluster is None:
                break
            index += len(cluster)
            column += _width(cluster)
        if strict and column > target:
            raise ValueError(f"grapheme spans boundary at cell {target}")
        offsets.append(index)
    if strict and index != len(text):
        raise ValueError("row exceeds table width or has unattached zero-width text")
    return offsets


def split_at_starts(text: str, starts: Sequence[int]) -> list[str]:
    """Slice a legacy line at sorted cell starts. Keep split graphemes on the left.

    Ignore any prefix before the first start. Short lines yield empty trailing
    fields. Whitespace stays intact and the last field extends to end of line.
    """
    if any(type(p) is not int or p < 0 for p in starts) or any(
        a > b for a, b in pairwise(starts)
    ):
        raise ValueError("expected nonnegative, ordered integer cell positions")
    indices = _offsets(text, starts, strict=False)
    return [text[i:j] for i, j in zip(indices, indices[1:] + [len(text)])]


@dataclass(frozen=True, init=False)
class TableLayout:
    """A left-aligned, single-line table with fixed widths and ASCII space gaps."""

    widths: tuple[int, ...]
    gap: int
    _edges: tuple[int, ...]

    def __init__(self, widths: Sequence[int], *, gap: int = 0) -> None:
        widths = tuple(widths)
        if not widths or any(type(w) is not int or w <= 0 for w in widths):
            raise ValueError("widths must be positive integers")
        if type(gap) is not int or gap < 0:
            raise ValueError("gap must be a nonnegative integer")
        edges = []
        start = 0
        for width in widths:
            edges.extend((start, start + width))
            start += width + gap
        object.__setattr__(self, "widths", widths)
        object.__setattr__(self, "gap", gap)
        object.__setattr__(self, "_edges", tuple(edges))

    @property
    def width(self) -> int:
        """Exact number of display cells in a formatted row, including gaps."""
        return self._edges[-1]

    def format_row(self, cells: Sequence[str]) -> str:
        """Format losslessly or raise ValueError with a column or boundary."""
        if isinstance(cells, str) or len(cells) != len(self.widths):
            raise ValueError(f"expected {len(self.widths)} cells")
        fields = []
        for number, (cell, capacity) in enumerate(zip(cells, self.widths), 1):
            if _CONTROLS.search(cell) or cell.endswith(" "):
                raise ValueError(f"column {number}: control or trailing space")
            used = display_width(cell)
            if used > capacity:
                raise ValueError(f"column {number}: needs {used} cells, limit {capacity}")
            fields.append(cell + " " * (capacity - used))
        row = (" " * self.gap).join(fields)
        # Joining adjacent cells may form a new grapheme, e.g. regional indicators.
        if not row.isascii() and self.parse_row(row) != list(cells):
            raise ValueError("text would change at a column boundary")
        return row

    def parse_row(self, line: str, *, allow_short: bool = False) -> list[str]:
        """Validate exact boundaries. Optionally accept missing right padding."""
        if _CONTROLS.search(line):
            raise ValueError("expected a single line without tabs or controls")
        indices = _offsets(line, self._edges, strict=True)
        if not allow_short and display_width(line) != self.width:
            raise ValueError(f"expected a row of {self.width} display cells")
        values = []
        end = 0
        for i in range(0, len(indices), 2):
            start, stop = indices[i:i + 2]
            if line[end:start].strip(" "):
                raise ValueError(f"non-space in gap before column {i // 2 + 1}")
            values.append(line[start:stop].rstrip(" "))
            end = stop
        return values
