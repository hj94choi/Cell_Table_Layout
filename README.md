# Cell Table Layout

Read and write fixed-width Unicode tables in Python. Define column widths in
terminal cells once and use the same boundaries for formatting and parsing.

## Install

Use Python 3.10 or later in a virtual environment. For a version listed on
[PyPI](https://pypi.org/project/cell-table-layout/), run

```sh
pip install cell-table-layout
```

To install directly from GitHub, including before the first PyPI release,
use Git and run

```sh
python -m pip install "git+https://github.com/hj94choi/Cell_Table_Layout.git@main"
```

For reproducible builds pin a published version or replace `main` with a reviewed commit. From a checkout,
`python -m pip install .` works too. Installation pulls [wcwidth](https://wcwidth.readthedocs.io/en/latest/intro.html)
0.9.6 for grapheme segmentation and cell measurement.

## Read and write a table

```python
from cell_table_layout import TableLayout

table = TableLayout(widths=[8, 6], gap=2)
for name, state in [("서울", "OK"), ("東京", "保留"), ("Cafe\u0301", "👩‍💻")]:
    line = table.format_row([name, state])
    assert table.parse_row(line) == [name, state]
    print(line)
```

For a file with a known layout, remove only its newline before parsing.
If a producer omits right padding, call `table.parse_row(line, allow_short=True)`.
This permits a missing suffix, including entire empty columns. The parser
cannot distinguish truncation from omitted padding, so strict length is the default.

### Data contract

- Each positive width counts terminal cells. `gap` is a count of literal ASCII
  spaces between columns. `table.width` includes gaps. Text is left aligned.
- Parsing removes trailing ASCII padding in each cell and preserves leading and
  interior spaces. Formatting rejects significant trailing ASCII spaces, wrong
  field counts, overflow and joins that change the original cells. No clipping
  or Unicode normalization occurs. Catch `ValueError` to reject a malformed row.
- Reject tabs, terminal escapes, line breaks and control codes before parsing.
  A field or separator boundary through a wide grapheme also raises `ValueError`.
- Widths use [Unicode grapheme boundaries](https://www.unicode.org/reports/tr29/)
  with the pinned dependency's tables and narrow ambiguous characters. The
  model assumes logical text order. Font pixels, bidirectional rendering and
  terminal-specific emoji widths can differ. Test your target renderer.

### Legacy lines without a strict schema

```python
from cell_table_layout import display_width, pad_cell, split_at_starts

assert display_width("A가B") == 4
assert pad_cell("東京", 6) == "東京  "
assert split_at_starts("e\u0301OK", [0, 1]) == ["e\u0301", "OK"]
```

These tolerant helpers count a tab or control as one cell. Split tab-delimited
files first. `pad_cell` leaves overflow intact. A start inside a wide character
moves to the next grapheme boundary. Use the strict API for validation.

## Development

Run `python -m unittest discover -s tests -v` after installation. Build a wheel
with `python -m pip wheel --no-deps .`. [MIT license](LICENSE).

## Names

The repository and checkout are `Cell_Table_Layout`. The Python distribution is
`cell-table-layout`, the installed module is `cell_table_layout.py`, and the import is
`cell_table_layout`. Standard builds produce `cell_table_layout-<version>-py3-none-any.whl`
and `cell_table_layout-<version>.tar.gz`. This is a library without a launcher.
