"""The alvaDesc descriptor spec and export loader."""
from __future__ import annotations

import pandas as pd
import pytest

from nhgpm import alvadesc


def test_desc24_count_and_uniqueness(desc24):
    assert len(desc24) == 24
    assert len(set(desc24)) == 24


def test_blocks_cover_exactly_the_24(desc24):
    covered = [d for names in alvadesc.BLOCKS.values() for d in names]
    assert len(covered) == 24                    # no duplicates across blocks
    assert set(covered) == set(desc24)           # no gaps, no strays


def test_load_export_selects_24_and_uses_name(tmp_path, desc24):
    df = pd.DataFrame({"No.": [1, 2], "NAME": [111, 222]})
    for d in desc24:
        df[d] = [0.1, 0.2]
    df["EXTRA_desc"] = [9, 9]
    p = tmp_path / "export.csv"
    df.to_csv(p, sep=";", index=False)
    X = alvadesc.load_export(p)
    assert list(X.columns) == desc24             # exactly the 24, in order
    assert list(X.index) == [111, 222]           # NAME became the cid index


def test_load_export_raises_on_missing_descriptor(tmp_path, desc24):
    df = pd.DataFrame({"NAME": [1, 2]})
    for d in desc24[:-1]:                         # drop one descriptor
        df[d] = [0.1, 0.2]
    p = tmp_path / "bad.csv"
    df.to_csv(p, sep=";", index=False)
    with pytest.raises(ValueError, match="missing"):
        alvadesc.load_export(p)
