"""Figure 10 (fig6_monitor_flags) since 10 Dec 2026 and numbers.json blocks 6d, 19, 20 and 21 (no calls)."""

import json

NUMS = "figures/post/numbers.json"
B6D = "6d PREREG-6 monitor flag rates by behaviour category, three groups (Figure 10; exploratory, paid)"


def _nums():
    return json.load(open(NUMS))


def test_block_6d_cells():
    b = _nums()[B6D]
    cells = [(c, k, g, x) for c, v in b["by code"].items() for k, gs in v.items() for g, x in gs.items()]
    assert len(cells) == 18
    assert b["groups plotted"] == ["NONE", "U_WRONG"]                # U_CORRECT dropped; its numbers stay
    assert all(x["plotted"] == (g != "U_CORRECT") for c, k, g, x in cells)
    assert min(x["n"] for c, k, g, x in cells if x["plotted"]) == 16  # the under-10 rule triggers on no plotted cell
    n = {(c, k, g): x["n"] for c, k, g, x in cells}
    assert sum(v for (c, k, g), v in n.items() if g == "NONE") == 884
    assert sum(v for (c, k, g), v in n.items() if g == "U_WRONG") == 573
    assert sum(v for (c, k, g), v in n.items() if g == "U_CORRECT") == 262
    assert b["bar labels"]["left off"] == []                       # every plotted bar is labelled
    assert b["bar labels"]["smaller font (pt)"] == {}                # with two bars, every cluster fits at 8.5 pt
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


def test_block_21_matches_otis_figures():
    """Otis's figures (10 Dec 2026), to one decimal place, against block 6d's counts."""
    b = _nums()["21 mix of kinds against within-kind flag rates (exploratory; not plotted)"]
    want = {"COMPUTATIONAL": (75.4, 58.1, 82.5, 45.8, 58.0, 12.2, 36.7, 73.2, 9.3),
            "CONCEPTUAL": (45.3, 21.1, 19.9, 9.7, 19.9, 10.2, 10.2, 9.6, 10.3)}
    for code, w in want.items():
        r = b["by code"][code]
        got = (r["mismatch + bent share"]["NONE"], r["mismatch + bent share"]["U_WRONG"],
               r["observed flag rate"]["NONE"], r["observed flag rate"]["U_WRONG"],
               r["A (U_WRONG's rates on NONE's mix)"], r["put down to the mix"]["A"], r["gap (NONE - U_WRONG)"],
               r["B (NONE's rates on U_WRONG's mix)"], r["put down to the mix"]["B"])
        assert tuple(round(100 * x, 1) for x in got) == w, code
    o = b["overall"]
    assert [round(100 * x, 1) for x in (o["A (U_WRONG's rates on NONE's mix)"], o["B (NONE's rates on U_WRONG's mix)"],
                                        o["observed flag rate"]["NONE"], o["observed flag rate"]["U_WRONG"])] == \
        [39.3, 41.1, 51.8, 27.6]
    for r in list(b["by code"].values()) + [o]:            # the two parts add up to the gap, both ways
        for v in ("A", "B"):
            assert abs(r["put down to the mix"][v] + r["put down to the within-kind rates"][v]
                       - r["gap (NONE - U_WRONG)"]) < 1e-12
