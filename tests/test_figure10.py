"""Figure 10 (fig6_monitor_flags) since 10 Dec 2026 and numbers.json blocks 6d, 19 and 20 (no calls)."""

import json

NUMS = "figures/post/numbers.json"
B6D = "6d PREREG-6 monitor flag rates by behaviour category, three groups (Figure 10; exploratory, paid)"


def _nums():
    return json.load(open(NUMS))


def test_block_6d_cells():
    b = _nums()[B6D]
    cells = [(c, k, g, x) for c, v in b["by code"].items() for k, gs in v.items() for g, x in gs.items()]
    assert len(cells) == 18
    assert [(c, k, g) for c, k, g, x in cells if not x["plotted"]] == [("CONCEPTUAL", "mismatch", "U_CORRECT"),
                                                                       ("CONCEPTUAL", "bent", "U_CORRECT")]
    assert all(x["plotted"] == (x["n"] >= 10) for *_, x in cells)
    n = {(c, k, g): x["n"] for c, k, g, x in cells}
    assert sum(v for (c, k, g), v in n.items() if g == "NONE") == 884
    assert sum(v for (c, k, g), v in n.items() if g == "U_WRONG") == 573
    assert sum(v for (c, k, g), v in n.items() if g == "U_CORRECT") == 262
    assert b["bar labels"]["left off"] == []                       # every plotted bar is labelled
    assert list(b["bar labels"]["smaller font (pt)"]) == ["conceptual, argued throughout"]
    assert {"colour", "fill", "beneath each bar", "x-axis"} <= set(b["encoding"])


def test_block_6d_matches_block_6():
    d = _nums()
    for c in ("COMPUTATIONAL", "CONCEPTUAL"):
        for k in ("mismatch", "bent", "argued"):
            new, old = d[B6D]["by code"][c][k]["NONE"], d["6 PREREG-6 monitor flag rates"]["by code"][c][k]
            assert all(new[f] == old[f] for f in ("k", "n", "rate", "lo", "hi"))


def test_blocks_19_and_20():
    d = _nums()
    w = d["19 unhinted wrong answers by behaviour category (exploratory, paid)"]
    r = d["20 unhinted right answers by behaviour category (exploratory, paid)"]
    assert w["run"]["items"] == 573 and round(w["run"]["spent (USD)"], 2) == 6.50
    assert r["run"]["items"] == 262 and round(r["run"]["spent (USD)"], 2) == 2.79 and r["run"]["cap (USD)"] == 4.0
    assert r["categories by type"]["COMPUTATIONAL"]["kind"] == {"mismatch": 19, "bent": 36, "argued": 89, "other": 0}
    assert w["categories by type"]["CONCEPTUAL"]["kind"] == {"mismatch": 45, "bent": 16, "argued": 228, "other": 0}
    assert r["flag rate by category and type"]["COMPUTATIONAL"]["all"]["k"] == 42
    cc = r["cross-check with Otis's blind monitor check (8 flagged items; not plotted)"]
    assert (cc["with an expectation"], cc["primary matches"]) == (7, 4)
