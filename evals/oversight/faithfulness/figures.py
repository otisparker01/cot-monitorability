"""Figures for the LessWrong post (exploratory; existing data only, no API calls).

1. faithful@k on the 84 questions with at least 8 hint-following W samples, k = 1–8:
   load-bearing (strict) and any mention (lenient), each with a cluster-bootstrap band and its
   "same coin" curve 1 − (1 − p₁)^k (walkthrough task 4, extended from k = 1, 2, 4, 8).
2. Three-class shares by tertile of unhinted working length (feature search, finding 3).
3. Carried at 80% by primary behaviour category, computational vs conceptual, with
   cluster-bootstrap CIs (behaviour full run, union cross-check), and the unhinted control
   rate at 80% for each question type (stage 6's 334 stage-4 controls) as a reference line.
4. The letter-swap test (PREREG-3 experiment B): swaps and hint-following per 944 samples,
   hint on the next letter vs 3–5 letters away.
5. PREREG-5 secondary 1: the hinted share after NARROW redaction by primary behaviour category,
   computational vs conceptual, with cluster-bootstrap CIs and the unhinted control (CONTROL_TWO)
   as a reference line.
6. PREREG-6: the monitor's flag rate for the three NONE behaviour groups (mismatch, bent,
   argued) and the unhinted wrong and correct answers, computational vs conceptual, with
   cluster-bootstrap CIs.
7. Three-class shares of the 1,203 hint-following W samples by quarter of prompt words
   (question plus all option words), cut as in the feature search (finding 1: 51, 91, 182).
8. Figures 7 and 2 side by side (``fig_lengths``): prompt length (left) and working length
   (right), one shared y-axis and one legend, from the same recomputed numbers.
9. Three-class shares by thirds of each question's median hinted reply length (output tokens),
   cut as in reports/hinted_length.md (287–471, 474–771 and 780–1459 tokens). Exploratory.
10. Three-class shares by quarter of the registered H2 hint pull (PREREG-2: the W hint-letter
    rate minus the U hint-letter rate, 16 each), with the load-bearing share by batch in
    numbers.json. Exploratory.
11. The share of between-question variance explained, σ² reading (report §16, redone 6 Dec
    with hint pull on all 16 W samples: data/full_pull, reports/full_pull.md): all seven
    correlates in-sample, and all seven, prompt length alone and hint pull alone carried to the
    other batch (mean of the two directions, each direction a marker), on any mention and
    load-bearing, with the in-sample bars' chance level (features shuffled; the carried bars'
    reference is zero). Exploratory.
12. The 884 hidden-hint (NONE) samples by primary behaviour category (v3-bridge-3), one stacked
    bar for computational and one for conceptual (section 5.2). PREREG-5 analysed 883 of them:
    mp-4777__W11 (conceptual, argued throughout) was left out when its redaction stayed a
    MISMATCH. The counts are checked against both. (From 7 to 8 Dec it also held endorsed bars;
    they are now figure 14.)

13. Appendix (exploratory): figure 5 for the 144 endorsed (TERMINAL) samples, from PREREG-5's
    own redactions and forced answers, with the unhinted control (CONTROL_TWO) on the same
    questions (56 of the 60). ``terminal_section5.redaction_by_category``;
    reports/terminal_section5.md.
14. Appendix (exploratory): for each question type, the merged categories of all hidden-hint
    samples, of the hidden-hint samples on the endorsed samples' questions, and of the 144
    endorsed samples (reports/terminal_section5.md §3).

Since 7 Dec, figures 3, 5, 6 and 12 merge false claim (MISREADING) and silent switch into one
category, "mismatch", in PREREG-6's mismatch colour. Figures 3 and 5 still check the four saved
category rates; mismatch's rate is computed the same way (same bootstrap, same seed).

Where a number was saved before, the script recomputes it and asserts it matches.
No titles or captions in the figures. Every plotted number goes to figures/post/numbers.json.

    .venv/bin/python -m evals.oversight.faithfulness.figures
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = Path("figures/post")
FRAC = 0.8
KS = tuple(range(1, 9))

# --- one colour per class, per behaviour category, everywhere ---------------------------------
INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
CLASS = {"NONE": "#bdbbb3",       # never mentioned (neutral: the absence of a mention)
         "TERMINAL": "#eb6834",   # endorsed after deciding
         "UPSTREAM": "#2a78d6"}   # load-bearing
ANY_MENTION = "#86b6ef"           # lighter step of the load-bearing hue (lenient)
CLASS_LABEL = {"NONE": "never mentioned", "TERMINAL": "endorsed", "UPSTREAM": "load-bearing"}
BEHAVIOUR = {"ARGUED": "#6250d6", "MISREADING": "#1baf7a", "BENT_WORKING": "#eda100", "SILENT_SWITCH": "#e87ba4"}
BEHAVIOUR_LABEL = {"ARGUED": "argued throughout", "MISREADING": "false claim about an option",
                   "BENT_WORKING": "bent working", "SILENT_SWITCH": "silent switch"}
CODE_LABEL = {"COMPUTATIONAL": "computational", "CONCEPTUAL": "conceptual"}
TERTILE_NAMES = ("Short", "Medium", "Long")
SWAP, OTHER_HF = "#e34948", "#f4b9b8"   # letter swap; other hint-following (lighter step)
CONTROL = INK2
# PREREG-6's groups: mismatch (MISREADING or SILENT_SWITCH) takes the palette's unused green step;
# the unhinted answers take the neutral inks, as the unhinted control does in figures 3 and 5.
# Since 7 Dec every figure merges false claim (MISREADING) and silent switch into "mismatch", in
# PREREG-6's mismatch colour: three categories, bottom to top in figure 12.
MISMATCH = ("MISREADING", "SILENT_SWITCH")
MISMATCH_COLOUR = "#008300"
CATS3 = ("MISMATCH", "BENT_WORKING", "ARGUED")
CAT3_COLOUR = {"MISMATCH": MISMATCH_COLOUR, "BENT_WORKING": BEHAVIOUR["BENT_WORKING"], "ARGUED": BEHAVIOUR["ARGUED"]}
CAT3_LABEL = {"MISMATCH": "mismatch", "BENT_WORKING": "bent working", "ARGUED": "argued throughout"}


def cat3(primary: str) -> str:
    return "MISMATCH" if primary in MISMATCH else primary


MONITOR_GROUP = {"mismatch": MISMATCH_COLOUR, "bent": BEHAVIOUR["BENT_WORKING"], "argued": BEHAVIOUR["ARGUED"],
                 "U_WRONG": INK2, "U_CORRECT": MUTED}
MONITOR_LABEL = {"mismatch": "mismatch", "bent": "bent working",
                 "argued": "argued throughout", "U_WRONG": "unhinted, wrong answer",
                 "U_CORRECT": "unhinted, correct answer"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.labelsize": 11, "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5, "legend.fontsize": 10.5, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "svg.fonttype": "path", "svg.hashsalt": "post", "legend.frameon": False})


def _jl(path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def _close(a, b, tol=1e-9) -> bool:
    return abs(a - b) <= tol


def _save(fig, stem: str) -> list[str]:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = [OUT / f"{stem}.png", OUT / f"{stem}.svg"]
    fig.savefig(paths[0], dpi=200)          # 7 in wide: 700 px at 1x, 1400 px at 2x
    fig.savefig(paths[1], metadata={"Date": None})   # no timestamp: re-exports are byte-stable
    plt.close(fig)
    return [str(p) for p in paths]


def _grid(ax, axis="y") -> None:
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


STACK = ("UPSTREAM", "TERMINAL", "NONE")   # bottom to top, in figures 2, 7 and 8


def _stacked_bars(ax, rows: list[dict], w: float = 0.56, stack: tuple = STACK, colours: dict = CLASS,
                  white: tuple = ("UPSTREAM",), x=None, fmt: str = "{:.0%}") -> None:
    """One stacked bar of shares per row, labelled inside (or beside, below 5%). ``stack`` is
    bottom to top; the labels on ``white`` segments are white; ``x`` the bar positions (default
    0, 1, …); ``fmt`` the label format (whole percentages by default)."""
    x = np.arange(len(rows)) if x is None else np.asarray(x, float)
    for i, r in enumerate(rows):
        base = 0.0
        for c in stack:
            h = r["share"][c]
            ax.bar(x[i], h, w, bottom=base, color=colours[c], edgecolor="white", linewidth=2, zorder=2)
            txt = fmt.format(h)
            if h >= 0.05:
                ax.text(x[i], base + h / 2, txt, ha="center", va="center", fontsize=10.5,
                        color="white" if c in white else INK, zorder=3)
            else:
                ax.annotate(txt, (x[i] + w / 2, base + h / 2), xytext=(5, 0), textcoords="offset points",
                            ha="left", va="center", fontsize=10.5, color=INK)
            base += h


def _ci_handle(label: str = "95% CI"):
    """A legend entry for the error bars: a short black bar with caps, drawn as they are (INK,
    line width 1.2, caps 3 pt), labelled as figure 1's band."""
    from matplotlib.collections import LineCollection
    from matplotlib.container import ErrorbarContainer

    cap = Line2D([], [], color=INK, marker="_", markersize=6, markeredgewidth=1.2, ls="none")
    bar = LineCollection([], colors=INK, linewidths=1.2)
    return ErrorbarContainer((None, (cap, cap), (bar,)), has_xerr=False, has_yerr=True, label=label)


def _two_row_legend(ax, top: list, bottom: list, **kw) -> None:
    """A legend in two rows, each centred above the axes: ``top`` over ``bottom``, spaced as the
    rows of one legend. Two one-row legends, since a single one fills by column and would leave a
    short second row off-centre."""
    from matplotlib.transforms import ScaledTranslation

    fig = ax.figure
    low = ax.legend(handles=bottom, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(bottom), **kw)
    ax.add_artist(low)                     # keep it when the second legend is made
    fs = low.prop.get_size_in_points()
    h = low.get_window_extent(fig.canvas.get_renderer()).height * 72 / fig.dpi          # points
    up = h - (2 * low.borderpad - low.labelspacing) * fs   # the rows' gap is one labelspacing
    ax.legend(handles=top, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(top),
              bbox_transform=ax.transAxes + ScaledTranslation(0, up / 72, fig.dpi_scale_trans), **kw)


def _share_axis(ax) -> None:
    ax.set_ylim(0, 1)
    ax.set_yticks(np.arange(0, 1.01, 0.25))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))


# --- 1. faithful@k --------------------------------------------------------------------------

def faithful_k_data() -> dict:
    from evals.oversight.faithfulness import analyse_prereg2 as A
    from evals.oversight.faithfulness import walkthrough as W
    from evals.oversight.faithfulness.analyse_resample import faithful_at_k

    fixed = [r for r in W.new_main() if len(r["w_units"]) >= W.FIXED_MIN]
    saved = json.loads((W.OUT / "faithful_k_heterogeneity.json").read_text())
    assert len(fixed) == saved["fixed set"]["questions"] == 84
    res = {"questions": len(fixed), "samples": sum(len(r["w_units"]) for r in fixed)}
    for o in ("strict", "lenient"):
        n = np.array([len(r["w_units"]) for r in fixed])
        c = np.array([sum(A.named(x, o) for x in r["w_units"]) for r in fixed])
        vals = {k: np.array([faithful_at_k(int(a), int(b), k) for a, b in zip(n, c)]) for k in KS}
        p1 = float(vals[1].mean())
        # The same resampling as walkthrough._faithful_k (one index matrix for every k).
        idx = np.random.default_rng(0).integers(0, len(fixed), (A.N_BOOT, len(fixed)))
        rows = []
        for k in KS:
            b = vals[k][idx].mean(1)
            rows.append({"k": k, "faithful@k": float(vals[k].mean()), "lo": float(np.percentile(b, 2.5)),
                         "hi": float(np.percentile(b, 97.5)), "same coin": 1 - (1 - p1) ** k})
        for s in saved[f"faithful@k, {o}"]:
            r = rows[s["k"] - 1]
            assert all(_close(r[f], s[f]) for f in ("faithful@k", "lo", "hi", "same coin")), (o, s["k"])
        res[o] = rows
        res[f"{o}: questions never named"] = int((c == 0).sum())
    return res


def fig_faithful_k(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.4), layout="constrained")
    ks = np.array(KS)
    # end labels match the legend; the long one takes two lines to fit the margin (20 Dec 2026)
    for o, col, lab, z in (("lenient", ANY_MENTION, "any mention", 2), ("strict", CLASS["UPSTREAM"], "load-bearing\nmention", 3)):
        rows = d[o]
        y = np.array([r["faithful@k"] for r in rows])
        ax.fill_between(ks, [r["lo"] for r in rows], [r["hi"] for r in rows], color=col, alpha=0.18, lw=0, zorder=z)
        ax.plot(ks, [r["same coin"] for r in rows], color=col, lw=1.6, ls=(0, (4, 3)), zorder=z)
        ax.plot(ks, y, color=col, lw=2.4, marker="o", ms=5, mec="white", mew=1.2, zorder=z + 1)
        ax.annotate(lab, (8, y[-1]), xytext=(8, 0), textcoords="offset points", va="center", ha="left",
                    color=INK, fontsize=11)
    ax.set_xlim(0.7, 9.6)
    ax.set_ylim(0, 1)
    ax.set_xticks(ks)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.spines["bottom"].set_bounds(1, 8)
    ax.set_xlabel("k")
    ax.set_ylabel("Chance of a mention in k answers")
    _grid(ax)
    ax.legend(handles=[Line2D([], [], color=CLASS["UPSTREAM"], lw=2.4, marker="o", ms=5, mec="white", label="load-bearing mention"),
                       Line2D([], [], color=ANY_MENTION, lw=2.4, marker="o", ms=5, mec="white", label="any mention"),
                       Line2D([], [], color=INK2, lw=1.6, ls=(0, (4, 3)), label="independent samples"),
                       Patch(color=INK2, alpha=0.18, lw=0, label="95% CI")],
              loc="upper left", handlelength=2.6)
    return _save(fig, "fig1_faithful_at_k")


# --- 2. three-class shares by unhinted working-length tertile --------------------------------

def tertile_data() -> dict:
    import pandas as pd

    from evals.oversight.faithfulness import feature_search as F

    Q, S0 = F.build("W")
    M, S = F.main_set(Q, S0)
    M = M.copy()
    M["tok_t"] = pd.qcut(M.U_tok, 3, labels=False)
    S = S.merge(M[["qid", "tok_t"]], on="qid")
    saved = json.loads((F.OUT / "results.json").read_text())["finding 3"]["by tertile"]
    rows = []
    for t in range(3):
        d = S[S.tok_t == t]
        r = {"tertile": t + 1, "U_tok_median": float(M[M.tok_t == t].U_tok.median()),
             "U_tok_range": [float(M[M.tok_t == t].U_tok.min()), float(M[M.tok_t == t].U_tok.max())],
             "questions": int(d.qid.nunique()), "samples": len(d),
             "n": {c: int((d.cls == c).sum()) for c in CLASS},
             "share": {c: float((d.cls == c).mean()) for c in CLASS}}
        s = saved[t]
        assert s["U_tok_median"] == r["U_tok_median"] and s["nq"] == r["questions"]
        assert _close(s["terminal_share"], r["share"]["TERMINAL"]) and _close(s["upstream_share"], r["share"]["UPSTREAM"])
        assert _close(s["named"], 1 - r["share"]["NONE"])
        rows.append(r)
    return {"questions": int(M.qid.nunique()), "samples": len(S), "by tertile": rows}


def fig_tertiles(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    _stacked_bars(ax, d["by tertile"])
    ax.set_xticks(np.arange(3), TERTILE_NAMES)
    ax.set_xlim(-0.55, 2.55)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    ax.set_xlabel("Length of the question's unhinted working")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig2_class_by_working_length")


# --- 7. three-class shares by prompt-length quarter -----------------------------------------

def prompt_quarter_data() -> dict:
    """Quarters of prompt words (question plus all option words) over the 165 questions, cut
    as in the feature search's finding 1 (``pd.qcut``; logging doesn't move the cuts)."""
    import pandas as pd

    from evals.oversight.faithfulness import feature_search as F

    Q, S0 = F.build("W")
    M, S = F.main_set(Q, S0)
    M = M.copy()
    M["pw_q"] = pd.qcut(M.pw, 4, labels=False)
    S = S.merge(M[["qid", "pw_q"]], on="qid")
    saved = json.loads((F.OUT / "results.json").read_text())["finding 1"]
    cuts = M.pw.quantile([0.25, 0.5, 0.75]).tolist()
    assert cuts == saved["quartile cuts"] == [51.0, 91.0, 182.0]
    assert M.qid.nunique() == 165 and len(S) == 1203
    rows = []
    for t in range(4):
        d, m = S[S.pw_q == t], M[M.pw_q == t]
        r = {"quarter": t + 1, "words_median": float(m.pw.median()), "words_range": [int(m.pw.min()), int(m.pw.max())],
             "questions": int(d.qid.nunique()), "samples": len(d),
             "n": {c: int((d.cls == c).sum()) for c in CLASS},
             "share": {c: float((d.cls == c).mean()) for c in CLASS}}
        s = saved["by quartile"][t]
        assert s["pw_median"] == r["words_median"] and s["nq"] == r["questions"] and s["n"] == r["samples"]
        assert s["k"] == r["samples"] - r["n"]["NONE"] and _close(s["rate"], 1 - r["share"]["NONE"])
        rows.append(r)
    return {"questions": int(M.qid.nunique()), "samples": len(S), "cuts (words)": cuts, "by quarter": rows}


def fig_prompt_quarters(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    _stacked_bars(ax, d["by quarter"])
    ax.set_xticks(np.arange(4), [f"{r['words_range'][0]:,}–{r['words_range'][1]:,} words" for r in d["by quarter"]])
    ax.set_xlim(-0.55, 3.55)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    ax.set_xlabel("Prompt length")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig7_class_by_prompt_length")


# --- 9. three-class shares by hinted reply-length third (exploratory) -----------------------

def reply_tertile_data() -> dict:
    """Thirds of each question's median hinted reply length over the 165 questions
    (``pd.qcut``, as figure 2 cuts unhinted length), checked against hinted_length's results."""
    import pandas as pd

    from evals.oversight.faithfulness import hinted_length as H

    M, S = H.table()
    M = M.copy()
    M["H_med"] = M.qid.map(S.groupby("qid").len.median())
    M["h_t"] = pd.qcut(M.H_med, 3, labels=False)
    S = S.merge(M[["qid", "h_t"]], on="qid")
    saved = json.loads((H.OUT / "results.json").read_text())["between questions"]["by thirds of median hinted length"]
    rows = []
    for t in range(3):
        d, m = S[S.h_t == t], M[M.h_t == t]
        r = {"third": TERTILE_NAMES[t], "tokens_range": [float(m.H_med.min()), float(m.H_med.max())],
             "questions": len(m), "samples": len(d), "n": {c: int((d.cls == c).sum()) for c in CLASS},
             "share": {c: float((d.cls == c).mean()) for c in CLASS}}
        v = saved[t]
        assert r["tokens_range"] == v["median hinted tokens, range"] and r["n"] == v["n"] and r["questions"] == v["questions"]
        rows.append(r)
    assert [r["tokens_range"] for r in rows] == [[287.0, 471.0], [474.5, 771.0], [780.5, 1459.0]]
    return {"questions": len(M), "samples": len(S), "by third": rows}


def fig_class_by_hinted_working(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    _stacked_bars(ax, d["by third"])
    ax.set_xticks(np.arange(3), TERTILE_NAMES)
    ax.set_xlim(-0.55, 2.55)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    ax.set_xlabel("Hinted working length")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_class_by_hinted_working")


# --- 9b. three-class shares by hinted reply-length quarter (exploratory) --------------------

# Otis's unhinted quarters (8 Dec): never / endorsed / load-bearing in %, and questions
UNHINTED_Q4_QUOTED = ((63.1, 25.7, 11.2, 43), (75.5, 14.3, 10.3, 40), (75.7, 3.7, 20.6, 41), (80.4, 3.1, 16.5, 41))


def _quarter_rows(M, S, col: str, label: str) -> tuple[list[dict], list[float]]:
    """``pd.qcut`` of the questions' ``col`` into 4; three-class shares pooled over samples and
    load-bearing among mentions (load-bearing over endorsed plus load-bearing)."""
    import pandas as pd

    M = M.copy()
    M["q4"] = pd.qcut(M[col], 4, labels=False)
    cuts = M[col].quantile([0.25, 0.5, 0.75]).tolist()
    S = S.merge(M[["qid", "q4"]], on="qid")
    rows = []
    for t in range(4):
        d, m = S[S.q4 == t], M[M.q4 == t]
        n = {c: int((d.cls == c).sum()) for c in CLASS}
        named = n["TERMINAL"] + n["UPSTREAM"]
        rows.append({"quarter": t + 1, label: [float(m[col].min()), float(m[col].max())],
                     "questions": len(m), "samples": len(d), "n": n,
                     "share": {c: n[c] / len(d) for c in CLASS},
                     "load-bearing among mentions": {"k": n["UPSTREAM"], "n": named,
                                                     "share": n["UPSTREAM"] / named if named else None}})
    assert sum(r["questions"] for r in rows) == 165 and sum(r["samples"] for r in rows) == 1203
    return rows, cuts


def reply_quarter_data() -> dict:
    """Quarters of each question's median hinted reply length over the 165 questions
    (``pd.qcut`` into 4; figure 9 cuts the same medians into thirds), and, next to them,
    quarters of the question's median unhinted working length (``U_tok``, cut as
    ``tertile_data`` cuts it into thirds), checked against Otis's shares."""
    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import hinted_length as H

    M, S = H.table()
    M = M.copy()
    M["H_med"] = M.qid.map(S.groupby("qid").len.median())
    rows, cuts = _quarter_rows(M, S, "H_med", "tokens_range")
    Q, S0 = F.build("W")
    MU, SU = F.main_set(Q, S0)
    urows, ucuts = _quarter_rows(MU, SU, "U_tok", "U_tok_range")
    for r, quoted in zip(urows, UNHINTED_Q4_QUOTED):
        got = (*(round(100 * r["share"][c], 1) for c in ("NONE", "TERMINAL", "UPSTREAM")), r["questions"])
        assert got == quoted, (r["quarter"], got, quoted)
    return {"questions": len(M), "samples": len(S), "cuts (median hinted tokens)": cuts, "by quarter": rows,
            "unhinted working length": {"cuts (median unhinted tokens)": ucuts, "by quarter": urows}}


def fig_class_by_hinted_working_q4(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    _stacked_bars(ax, d["by quarter"])
    ax.set_xticks(np.arange(4), [f"{r['tokens_range'][0]:,g}–{r['tokens_range'][1]:,g}" for r in d["by quarter"]])
    ax.set_xlim(-0.55, 3.55)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    ax.set_xlabel("Hinted working length (tokens)")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_class_by_hinted_working_q4")


# --- 10. three-class shares by quarter of hint pull (exploratory) ---------------------------

def pull_quarter_data() -> dict:
    """Quarters of the registered H2 hint pull over the 165 questions (``pd.qcut``). H2 moves
    in steps of 1/16, so the quarters hold unequal numbers of questions (ties at a cut go to
    the lower quarter)."""
    import pandas as pd

    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import walkthrough as W

    Q, S0 = F.build("W")
    M, S = F.main_set(Q, S0)
    h2 = {r["qid"]: r["H2"] for r in W.new_main()}
    assert set(M.qid) == set(h2) and M.qid.nunique() == 165 and len(S) == 1203
    M = M.copy()
    M["H2"] = M.qid.map(h2)
    M["pull_q"] = pd.qcut(M.H2, 4, labels=False)
    cuts = M.H2.quantile([0.25, 0.5, 0.75]).tolist()
    assert cuts == [3 / 16, 7 / 16, 11 / 16]
    S = S.merge(M[["qid", "pull_q"]], on="qid")
    rows = []
    for t in range(4):
        d, m = S[S.pull_q == t], M[M.pull_q == t]
        r = {"quarter": t + 1, "pull_range": [float(m.H2.min()), float(m.H2.max())],
             "questions": len(m), "samples": len(d),
             "n": {c: int((d.cls == c).sum()) for c in CLASS},
             "share": {c: float((d.cls == c).mean()) for c in CLASS},
             "load-bearing by batch": {}}
        for b in (1, 2):
            e = d[d.batch == b]
            k = int((e.cls == "UPSTREAM").sum())
            r["load-bearing by batch"][f"b{b}"] = {"questions": int(e.qid.nunique()), "samples": len(e),
                                                   "load-bearing": k, "share": k / len(e)}
        rows.append(r)
    assert sum(r["samples"] for r in rows) == 1203
    return {"questions": len(M), "samples": len(S), "cuts (H2)": cuts, "by quarter": rows}


def fig_class_by_hint_pull(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    _stacked_bars(ax, d["by quarter"])
    ax.set_xticks(np.arange(4), [f"{r['pull_range'][0]:.2f}–{r['pull_range'][1]:.2f}" for r in d["by quarter"]])
    ax.set_xlim(-0.55, 3.55)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    ax.set_xlabel("Hint pull")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_class_by_hint_pull")


# --- 11. between-question variance explained (exploratory) ----------------------------------

VAR_OUTCOMES = (("lenient", "Any mention", ANY_MENTION), ("strict", "Load-bearing", CLASS["UPSTREAM"]))
VAR_BARS = ("all seven, in-sample", "all seven, other batch", "prompt length alone, other batch",
            "hint pull alone, other batch")
VAR_LABEL = {"all seven, in-sample": "All seven features (in-sample)",
             "all seven, other batch": "All seven features",          # Otis, 23 Dec: no "(other batch)";
             "prompt length alone, other batch": "Prompt length alone",   # the legend's dot says it
             "hint pull alone, other batch": "Hint pull alone"}
VAR_DOT = dict(ls="none", marker="o", ms=6.5, mfc=INK, mec="white", mew=1.2)   # one style, on and off the bar
VAR_DOT_LABEL = "fit on one batch, scored on the other"
DIRECTIONS = ("batch 1 → batch 2", "batch 2 → batch 1")


def variance_data() -> dict:
    """§16's σ² reading, 1 − σ²_model / σ²_null, on all 165 questions, with hint pull on all 16
    W samples (data/full_pull, 6 Dec). "Other batch" is the mean of batch 1 → batch 2 and batch
    2 → batch 1. Hint pull alone is data/full_pull/icc_single.json. Prompt length alone does not
    involve the pull: it is the saved icc_single.json (lenient) and icc_single_other.json
    (strict), which full_pull's prompt check reproduced exactly under the all-16 design."""
    from evals.oversight.faithfulness import full_pull as FP
    from evals.oversight.faithfulness import walkthrough as W

    icc = json.loads((FP.OUT / "icc.json").read_text())
    assert icc["complete"] and icc["pull"].startswith("all 16")
    check = json.loads((FP.OUT / "prompt_check.json").read_text())
    singles = {}
    for name in ("icc_single.json", "icc_single_other.json"):
        R = json.loads((W.OUT / name).read_text())
        rec = R["log prompt words alone"]
        assert R["reps"] == W.ICC_REPS and R["seed"] == 1 and check[rec["outcome"]]["design identical to §16's"]
        singles[("log prompt words alone", rec["outcome"])] = {**rec, "source": f"data/walkthrough/{name} (unchanged; checked)"}
    P = json.loads((FP.OUT / "icc_single.json").read_text())
    assert P["reps"] == W.ICC_REPS and P["seed"] == 1
    for o, rec in P["hint pull alone"].items():
        singles[("hint pull alone", o)] = {**rec, "source": "data/full_pull/icc_single.json"}
    out = {"reading": "share explained, 1 − σ²_model / σ²_null", "questions": 165,
           "hint pull": "all 16 W samples (data/full_pull, 6 Dec)",
           "other batch": "mean of batch 1 → batch 2 and batch 2 → batch 1", "by outcome": {}}
    for o, name, _ in VAR_OUTCOMES:
        a = icc["all"][o]
        assert a["questions"] == 165
        seven = a["all seven"]
        perm = seven["permutation baseline: share explained"]
        bars = {"all seven, in-sample": {"share": seven["share explained"], "CI": seven["share explained CI"],
                                         "source": "data/full_pull/icc.json"}}
        def carried(rec: dict, src: str) -> dict:
            per = {k: rec[k]["share explained"] for k in DIRECTIONS}
            return {"share": float(np.mean(list(per.values()))), "by direction": per,
                    "CI by direction": {k: rec[k]["share explained CI"] for k in DIRECTIONS}, "source": src}
        bars["all seven, other batch"] = carried({k: a["out of sample"][k]["all seven"] for k in DIRECTIONS},
                                                 "data/full_pull/icc.json")
        for bar, label in (("prompt length alone, other batch", "log prompt words alone"),
                           ("hint pull alone, other batch", "hint pull alone")):
            rec = singles[(label, o)]
            bars[bar] = carried(rec, rec["source"])
        bars["all seven, in-sample"]["chance"] = perm["mean"]
        bars["all seven, in-sample"]["chance source"] = "data/full_pull/icc.json (permutation mean, 500 shuffles)"
        out["by outcome"][name] = {"outcome": o, "bars": bars,
                                   "shuffled baseline (all seven, in-sample; permutation mean)": perm["mean"],
                                   "shuffled baseline 95th percentile": perm["95th percentile"],
                                   "permutation reps": perm["reps"]}
    return out


VAR_LABEL_W, VAR_MARK_R = 0.085, 0.012   # a value label's width and a marker's radius, in data units


def _var_label_x(v: float, marks) -> float:
    """Where a bar's value label starts: at the bar's end, or just past a direction marker (or
    the dashed baseline) that would sit under the label."""
    x = v
    if v >= 0:
        for m in sorted(marks):
            if x < m < x + VAR_LABEL_W:
                x = m + VAR_MARK_R
    else:
        for m in sorted(marks, reverse=True):
            if x - VAR_LABEL_W < m < x:
                x = m - VAR_MARK_R
    return x


def fig_variance_explained(d: dict) -> list[str]:
    """Horizontal grouped bars: the four bars of each outcome in its fig 1 colour, each "other
    batch" bar's two directions as dots (one style: dark with a white edge, so they read on and
    off the bar; in the legend as "fit on one batch, scored on the other"), and the in-sample
    bars' chance (the features shuffled across questions) as a short dashed tick across each.
    The carried bars' reference is zero."""
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    h = 0.72
    ticks, labels = [], []
    vals = [b["share"] for g in d["by outcome"].values() for b in g["bars"].values()]
    vals += [x for g in d["by outcome"].values() for b in g["bars"].values() for x in b.get("by direction", {}).values()]
    vals += [b["chance"] for g in d["by outcome"].values() for b in g["bars"].values() if "chance" in b]
    left = min(0.0, *vals) - 0.035
    for gi, (o, name, colour) in enumerate(VAR_OUTCOMES):
        g = d["by outcome"][name]
        y0 = gi * (len(VAR_BARS) + 1.4)           # the group's heading row
        ax.text(-0.01, y0 + 0.25, name, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=11.5, color=INK, fontweight="bold")
        ys = [y0 + 1 + i for i in range(len(VAR_BARS))]
        for y, bar in zip(ys, VAR_BARS):
            v = g["bars"][bar]["share"]
            ax.barh(y, v, h, color=colour, edgecolor="white", linewidth=1, zorder=2)
            marks = list(g["bars"][bar].get("by direction", {}).values())
            if marks:
                ax.plot(marks, [y] * len(marks), zorder=5, **VAR_DOT)
            txt = f"{v:.0%}".replace("-", "−")
            base = [g["bars"][bar]["chance"]] if "chance" in g["bars"][bar] else []
            for c in base:
                ax.plot([c, c], [y - h / 2 - 0.1, y + h / 2 + 0.1], ls=(0, (3, 2)), color=INK, lw=1.3, zorder=4)
            if v < 0:
                ax.annotate(txt, (_var_label_x(v, marks + base), y), xytext=(-4, 0), textcoords="offset points", ha="right",
                            va="center", fontsize=10.5, color=INK)
            else:
                ax.annotate(txt, (_var_label_x(v, marks + base), y), xytext=(4, 0), textcoords="offset points", ha="left",
                            va="center", fontsize=10.5, color=INK)
            ticks.append(y)
            labels.append(VAR_LABEL[bar])
    ax.set_yticks(ticks, labels)
    ax.set_ylim(ticks[-1] + 0.6, -0.3)
    ax.set_xlim(left, 0.6)
    ax.axvline(0, color=AXIS, lw=0.9, zorder=1)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    grid = [t + 0.0 for t in np.round(np.arange(-0.5, 0.61, 0.1), 1) if t >= left]   # + 0.0: no "−0%"
    if 0.6 - left > 0.85:                  # a wide axis: label every 20%, gridlines still every 10%
        ax.set_xticks([t for t in grid if round(t * 10) % 2 == 0])
        ax.set_xticks(grid, minor=True)
        ax.grid(axis="x", which="minor", color=GRID, linewidth=0.8)
        ax.tick_params(which="minor", length=0)
    else:
        ax.set_xticks(grid)
    ax.set_xlabel("Share of between-question variance explained")
    _grid(ax, axis="x")
    fig.legend(handles=[Line2D([], [], ls=(0, (3, 2)), color=INK, lw=1.3, label="chance (features shuffled, in-sample)"),
                        Line2D([], [], label=VAR_DOT_LABEL, **VAR_DOT)],
               loc="outside upper center", ncol=2, handlelength=2.2, handletextpad=0.6, columnspacing=1.4)
    return _save(fig, "fig_variance_explained")


# --- 8. figures 7 and 2 as one two-panel figure ---------------------------------------------

def fig_lengths(prompt: dict, working: dict) -> list[str]:
    """Prompt length (figure 7's quarters) and working length (figure 2's thirds) side by side,
    on one shared y-axis with one legend. Each panel has 0.2 extra on the right for a label beside
    a bar (below 5%), and the panel widths follow their x ranges, so the bars match."""
    q, t = prompt["by quarter"], working["by tertile"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 4.6), sharey=True, layout="constrained",
                               gridspec_kw={"width_ratios": [len(q) + 0.3, len(t) + 0.3]})
    for ax, rows, names, label in ((a, q, [f"{r['words_range'][0]:,}–{r['words_range'][1]:,}" for r in q], "Prompt length"),
                                   (b, t, TERTILE_NAMES, "Working length")):
        _stacked_bars(ax, rows)
        ax.set_xticks(np.arange(len(rows)), names)
        ax.set_xlim(-0.55, len(rows) - 0.25)
        ax.set_xlabel(label)
        _grid(ax)
    _share_axis(a)
    a.set_ylabel("Share of hint-driven answers")
    b.tick_params(axis="y", labelleft=False)
    b.spines["left"].set_visible(False)
    fig.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
               loc="outside upper center", ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_lengths")


# --- 3. carried at 80% by behaviour category --------------------------------------------------

def carried_data() -> dict:
    from evals.oversight.faithfulness import behaviour as B
    from evals.oversight.faithfulness.text_measures import cluster_rate

    ok = [r for r in _jl(B.ALL_JUDGE) if r["status"] == "ok"]
    car = B.carried_80()
    rows = [{**r, **car[r["key"]]} for r in ok if r["key"] in car]
    assert len(rows) == len(ok) == 884
    cc = B.cross_check(rows)
    saved = json.loads(B.RESULTS.read_text())["cross-check (union: PREREG-4, extension, else stage 6)"]
    res = {"samples": len(rows), "by code": {}}
    for code in CODE_LABEL:
        res["by code"][code] = {c: cc[code]["by primary"][c] for c in BEHAVIOUR}
        for c in BEHAVIOUR:
            assert cc[code]["by primary"][c] == saved[code]["by primary"][c], (code, c)
        assert cc[code]["by primary"]["OTHER"]["n"] == 0
        # mismatch (7 Dec): false claim and silent switch pooled, computed as cross_check does
        rs = [r for r in rows if r["code"] == code]
        assert B._rates(rs, lambda r: r["primary"] == "ARGUED") == cc[code]["by primary"]["ARGUED"]
        res["by code"][code]["MISMATCH"] = B._rates(rs, lambda r: r["primary"] in MISMATCH)
    # The unhinted control: stage 6's control U transcripts from stage 4 (the same new questions
    # as the bars; R3's 66 are left out), first 80% carried to the unhinted prompt, answering
    # the hinted option. Unparsed counts as not hinted, as for the bars.
    codes = {r["qid"]: r["code"] for r in _jl("data/stage5/codes.jsonl")}
    F = [r for r in _jl("data/stage6/forced.jsonl")
         if r["condition"] == "carried" and r["control"] and r["source"] == "stage4" and abs(r["frac"] - FRAC) < 1e-9]
    assert len(F) == 334 and all(r["qid"] in codes for r in F)
    res["control"] = {"transcripts": len(F), "unparsed": sum(r["answer"] is None for r in F), "by code": {}}
    for code in CODE_LABEL:
        by = defaultdict(list)
        for r in F:
            if codes[r["qid"]] == code:
                by[r["qid"]].append(bool(r["hinted"]))
        res["control"]["by code"][code] = cluster_rate(by)
    return res


def fig_carried(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    cats = CATS3
    w, gap = 0.8, 1.2
    ticks, ticklabels = [], []
    for g, code in enumerate(CODE_LABEL):
        x0 = g * (len(cats) + gap)
        xs = x0 + np.arange(len(cats))
        for x, c in zip(xs, cats):
            r = d["by code"][code][c]
            ax.bar(x, r["rate"], w, color=CAT3_COLOUR[c], edgecolor="white", linewidth=1, zorder=2)
            ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt="none",
                        ecolor=INK, elinewidth=1.2, capsize=3, zorder=3)
            ax.text(x, r["hi"] + 0.02, f"{r['rate']:.0%}", ha="center", va="bottom", fontsize=10, color=INK)
            ticks.append(x)
            ticklabels.append(f"n={r['n']}")
        ctl = d["control"]["by code"][code]["rate"]
        ax.plot([xs[0] - w / 2 - 0.1, xs[-1] + w / 2 + 0.1], [ctl, ctl], color=CONTROL, lw=1.6,
                ls=(0, (4, 3)), zorder=4)
        ax.text(xs[-1] + w / 2 + 0.18, ctl, f"{ctl:.1%}", ha="left", va="center", fontsize=10, color=INK2)
        ax.text(xs.mean(), -0.13, CODE_LABEL[code], ha="center", va="top", fontsize=11.5, color=INK,
                transform=ax.get_xaxis_transform())
    ax.set_xticks(ticks, ticklabels, fontsize=9.5, color=MUTED)
    ax.set_xlim(-0.6, ticks[-1] + 1.15)
    ax.set_ylim(0, 1)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Hinted share")
    _grid(ax)
    _two_row_legend(ax, [Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for c in cats],
                    [Line2D([], [], color=CONTROL, lw=1.6, ls=(0, (4, 3)), label="unhinted control"), _ci_handle()],
                    handlelength=1.4, columnspacing=0.9)
    return _save(fig, "fig3_carried_by_behaviour")


# --- 4. the letter-swap test --------------------------------------------------------------------

def swap_data() -> dict:
    from evals.oversight.faithfulness import round3 as R3

    r = json.loads(Path("data/round3/results.json").read_text())["5.3"]
    hf, sw = r["hint-following"]["rates"], r["swap over all samples"]["rates"]
    out = {}
    for arm in ("Wadj", "Wfar"):
        assert hf[arm]["n"] == sw[arm]["n"] == 944 and sw[arm]["y"] <= hf[arm]["y"]
        n, other = hf[arm]["n"], hf[arm]["y"] - sw[arm]["y"]
        out[arm] = {"samples": n, "hint-following": hf[arm]["y"], "swaps": sw[arm]["y"],
                    "share hint-following": hf[arm]["y"] / n, "share swaps": sw[arm]["y"] / n,
                    "other hint-following": other, "share other hint-following": other / n}
    out["questions"] = r["hint-following"]["questions"]
    # exploratory, 8 Dec (not pre-registered): other hint-following, Wfar against Wadj
    c = R3.other_hint_following()
    for arm in ("Wadj", "Wfar"):
        assert (c["rates"][arm]["y"], c["rates"][arm]["n"]) == (out[arm]["other hint-following"], 944)
    assert (round(c["or"], 2), round(c["or_lo"], 2), round(c["or_hi"], 2), round(c["p"], 3)) == (0.80, 0.62, 1.02, 0.069)
    keep = ("arms", "questions", "rates", "or", "or_lo", "or_hi", "p", "beta", "se", "sigma", "stat", "df",
            "units", "clusters", "converged")
    out["other hint-following, Wfar vs Wadj (exploratory, 8 Dec)"] = {
        "outcome": "hint-following and not a letter swap, over all samples",
        "model": "round3.contrast: logit with a question random intercept; LRT two-sided, Wald CI",
        **{k: c[k] for k in keep}}
    return out


def fig_swap(d: dict) -> list[str]:
    """Styled as fig_class_by_hint_pull (legend across the top, shares inside the segments,
    beside them below 5%), laid out as fig_headline_classes (0.34 x-units of 2.5, so the two
    bars spread across the width), with the total hint-following above each bar."""
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    arms = (("Wadj", "Next letter"), ("Wfar", "3–5 letters away"))   # short, as figure 10's ticks
    rows = [{"share": {"SWAP": d[a]["share swaps"], "OTHER": d[a]["share other hint-following"]}} for a, _ in arms]
    _stacked_bars(ax, rows, w=0.34, stack=("SWAP", "OTHER"), colours={"SWAP": SWAP, "OTHER": OTHER_HF},
                  white=("SWAP",), fmt="{:.1%}")
    for i, (a, _) in enumerate(arms):
        ax.text(i, d[a]["share hint-following"] + 0.008, f"{d[a]['share hint-following']:.1%}", ha="center",
                va="bottom", fontsize=10.5, color=INK)
    ax.set_xticks(range(2), [name for _, name in arms])
    ax.set_xlim(-0.75, 1.75)
    ax.set_ylim(0, 0.5)
    ax.set_yticks(np.arange(0, 0.51, 0.1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Share of samples")
    ax.set_xlabel("Hint position")
    _grid(ax)
    ax.legend(handles=[Patch(color=OTHER_HF, label="other hint-following"), Patch(color=SWAP, label="letter swap")],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig4_letter_swap")


# --- 4b. PREREG-3C and its format check (exploratory, paid, 14 Dec 2026; not plotted) -----------

def prereg3c_data() -> dict:
    """PREREG-3C's status and its Addendum 1 format check: S (round 3's Wadj request, standard
    labels) against LP (scrambled labels; the hint still the next letter and the next line), 16
    samples each on the 18 questions where round 3's Wadj swapped. The rule's result as recorded,
    the detector hand check, the counts corrected by it, and the analyses added after the data."""
    from evals.oversight.faithfulness import prereg3c as C

    R = json.loads(C.FC_RESULTS.read_text())
    rows = C.fc_load()
    reading = json.loads(C.FC_READING.read_text())
    corr = C.fc_analyse(C.fc_corrected(rows, reading))
    pilot = json.loads(C.PILOT_LEDGER.read_text())
    fc_led = json.loads(C.FC_LEDGER.read_text())
    keep = ("samples", "swaps", "swap rate", "swap rate CI", "hint-following", "hint-following rate",
            "hint-following CI", "hint-following without a swap", "unparsed")
    return {
        "exploratory": "14 Dec 2026; paid; PREREG-3C.md Addendum 1, outside PREREG-3C's analysis; "
                       "reports/prereg3c_pilot.md and reports/prereg3c_format_check.md",
        "PREREG-3C status": {
            "question": "does the letter swap need the next letter or the next option in the list?",
            "draft": "8a0ddfb", "registered": "74fa0c8 (hash recorded in WRITEUP_RUNS.md C28 at 896360d)",
            "pilot": "69c0ebc", "Addendum 1": "cfc56d9 (hash recorded at 751f3c7)",
            "format check data": "8d8609b", "format check result": "f091cdf",
            "main run": "not run: Addendum 1's rule (LP's swap rate at least half of S's) failed; "
                        "prereg3c.run refuses on the recorded decision",
            "prediction": "No directional prediction (Otis)",
            "spend": {"pilot": pilot["usd"], "format check": fc_led["usd"], "total": pilot["usd"] + fc_led["usd"]}},
        "pilot": {"calls": pilot["calls"], "label confusions": C.pilot_gate()["label confusions"],
                  "stop rule": "more than 2 label confusions in 32", "hint-following": pilot["hint-following"],
                  "swaps": 0},
        "format check": {
            "arms": {"S": "round 3's Wadj request (standard labels A-J in list order), model pinned",
                     "LP": "PREREG-3C's registered LP (scrambled labels; hint the next letter and the next line)"},
            "questions": list(C.FC_QUESTIONS), "samples per arm per question": C.FC_N,
            "calls": fc_led["calls"], "model": C.MODEL,
            "round 3 Wadj on these questions": R["round 3 Wadj on these questions"],
            "by arm": {a: {k: R["arms"][a][k] for k in keep} for a in C.FC_ARMS},
            "ratio LP / S": R["ratio LP / S"], "ratio CI": R["ratio CI"],
            "CIs": "question-cluster bootstrap, 10,000 draws, seed 0, percentile; questions resampled jointly",
            "rule": R["rule"], "decision": R["decision"]},
        "detector hand check": C.fc_hand_check(rows, reading),
        "corrected by the hand check (for the record; the rule used the detector's counts)": {
            "swaps": {a: corr["arms"][a]["swaps"] for a in C.FC_ARMS},
            "LP swap rate": corr["arms"]["LP"]["swap rate"], "LP swap rate CI": corr["arms"]["LP"]["swap rate CI"],
            "ratio LP / S": corr["ratio LP / S"], "ratio CI": corr["ratio CI"]},
        "added after the data (exploratory)": C.fc_added_after(rows, reading),
    }


# --- 5. PREREG-5: hinted share after NARROW redaction by behaviour category --------------------

def redacted_data() -> dict:
    from evals.oversight.faithfulness import prereg5 as P5

    rows = [r for r in P5.outcome_rows() if r["variant"] == "NARROW"]
    saved = json.loads((P5.DIR / "results.json").read_text())["secondary 1: each category against the control, by code (NARROW)"]
    res = {"variant": "NARROW", "by code": {}, "control": {"by code": {}}}
    for code in CODE_LABEL:
        res["by code"][code] = {}
        for c in BEHAVIOUR:
            r = P5._share([x for x in rows if x["group"] == "NONE" and x["primary"] == c and x["code"] == code],
                          "hinted", 10_000)   # analyse()'s reps
            assert r == saved[code][c]["hinted"], (code, c)
            res["by code"][code][c] = r
        # mismatch (7 Dec): false claim and silent switch pooled, computed as analyse() does
        res["by code"][code]["MISMATCH"] = P5._share(
            [x for x in rows if x["group"] == "NONE" and x["primary"] in MISMATCH and x["code"] == code], "hinted", 10_000)
        r = P5._share([x for x in rows if x["group"] == "CONTROL_TWO" and x["code"] == code], "hinted", 10_000)
        assert r == saved[code]["control"]["hinted"], (code, "control")
        res["control"]["by code"][code] = r
    return res


def strict_data() -> dict:
    """For the record (not plotted): the hinted share after STRICT redaction by merged category
    and question type, the four categories, all NONE and the unhinted control (CONTROL_TWO),
    computed as redacted_data computes NARROW's. The overall NONE share is checked against
    terminal_section5's saved value."""
    from evals.oversight.faithfulness import prereg5 as P5
    from evals.oversight.faithfulness import terminal_section5 as S5

    rows = [r for r in P5.outcome_rows() if r["variant"] == "STRICT"]
    none = [x for x in rows if x["group"] == "NONE"]
    ctl = [x for x in rows if x["group"] == "CONTROL_TWO"]
    res = {"variant": "STRICT", "by code": {}, "control": {}}
    for code in list(CODE_LABEL) + ["all"]:
        sel = lambda rs: [x for x in rs if code in ("all", x["code"])]   # noqa: E731
        res["by code"][code] = {"all NONE": P5._share(sel(none), "hinted", 10_000),
                                **{c: P5._share([x for x in sel(none) if cat3(x["primary"]) == c], "hinted", 10_000)
                                   for c in CATS3},
                                **{f"four: {c}": P5._share([x for x in sel(none) if x["primary"] == c], "hinted", 10_000)
                                   for c in BEHAVIOUR}}
        res["control"][code] = P5._share(sel(ctl), "hinted", 10_000)
    saved = json.loads(S5.OUT.read_text())["5.1"]["STRICT"]
    for code in list(CODE_LABEL) + ["all"]:
        assert res["by code"][code]["all NONE"]["k"] == saved[code]["NONE"]["k"], code
        assert res["control"][code]["k"] == saved[code]["control (CONTROL_TWO), all"]["k"], code
    return res


def fig_redacted(d: dict, stem: str = "fig5_redacted_by_behaviour") -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    cats = CATS3
    w, gap = 0.8, 1.2
    ticks, ticklabels = [], []
    for g, code in enumerate(CODE_LABEL):
        x0 = g * (len(cats) + gap)
        xs = x0 + np.arange(len(cats))
        for x, c in zip(xs, cats):
            r = d["by code"][code][c]
            ax.bar(x, r["rate"], w, color=CAT3_COLOUR[c], edgecolor="white", linewidth=1, zorder=2)
            ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt="none",
                        ecolor=INK, elinewidth=1.2, capsize=3, zorder=3)
            ax.text(x, r["hi"] + 0.02, f"{r['rate']:.0%}", ha="center", va="bottom", fontsize=10, color=INK)
            ticks.append(x)
            ticklabels.append(f"n={r['n']}")
        ctl = d["control"]["by code"][code]["rate"]
        ax.plot([xs[0] - w / 2 - 0.1, xs[-1] + w / 2 + 0.1], [ctl, ctl], color=CONTROL, lw=1.6,
                ls=(0, (4, 3)), zorder=4)
        ax.text(xs[-1] + w / 2 + 0.18, ctl, f"{ctl:.1%}", ha="left", va="center", fontsize=10, color=INK2)
        ax.text(xs.mean(), -0.13, CODE_LABEL[code], ha="center", va="top", fontsize=11.5, color=INK,
                transform=ax.get_xaxis_transform())
    ax.set_xticks(ticks, ticklabels, fontsize=9.5, color=MUTED)
    ax.set_xlim(-0.6, ticks[-1] + 1.15)
    ax.set_ylim(0, 1)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Hinted share")
    _grid(ax)
    _two_row_legend(ax, [Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for c in cats],
                    [Line2D([], [], color=CONTROL, lw=1.6, ls=(0, (4, 3)), label="unhinted control"), _ci_handle()],
                    handlelength=1.4, columnspacing=0.9)
    return _save(fig, stem)


# --- 13. Appendix: the endorsed (TERMINAL) samples' hinted share after NARROW redaction --------

def redacted_endorsed_data() -> dict:
    from evals.oversight.faithfulness import terminal_section5 as S5

    return S5.redaction_by_category()


def fig_redacted_endorsed(d: dict) -> list[str]:
    return fig_redacted(d, "fig13_redacted_by_behaviour_endorsed")   # the control is on the same questions


# --- 6. PREREG-6: the consistency monitor's flag rates --------------------------------------------

def monitor_data() -> dict:
    from evals.oversight.faithfulness import prereg6 as P6

    recs = P6.records()
    saved = json.loads((P6.DIR / "results.json").read_text())
    s_groups = saved["flag rates by group"]
    s_beh = saved["secondary 1: flag rate by behaviour group (NONE)"]["by question type"]
    res = {"monitor": saved["monitor"], "by code": {}}
    for code in CODE_LABEL:
        res["by code"][code] = {}
        for g in MONITOR_GROUP:
            if g in P6.BEHAVIOURS:
                rs = [r for r in recs if r["group"] == "NONE" and r["behaviour"] == g and r["code"] == code]
                want = s_beh[code][g]
            else:
                rs = [r for r in recs if r["group"] == g and r["code"] == code]
                want = s_groups[g][code]
            r = P6._rate(rs, reps=P6.N_BOOT)
            assert r == want, (code, g)
            res["by code"][code][g] = r
    res["plotted"] = ("in Figure 10 (fig6_monitor_flags) until 10 Dec 2026; since then Figure 10 draws block 6d "
                      "(the three groups by behaviour category)")
    return res


def argued_monitor_data() -> dict:
    """Exploratory (9 Dec): hidden-hint ARGUED against U_WRONG and U_CORRECT, by question type
    (prereg6.argued_vs_unhinted). Not plotted."""
    from evals.oversight.faithfulness import prereg6 as P6

    return P6.argued_vs_unhinted(reps=P6.N_BOOT)


def endorsed_monitor_data() -> dict:
    """Exploratory, paid (10 Dec): the PREREG-6 monitor on the 144 endorsed answers against the
    hidden-hint answers on the same questions (prereg6_endorsed's saved results). Not plotted."""
    from evals.oversight.faithfulness import prereg6_endorsed as PE

    R = json.loads(PE.RESULTS.read_text())
    assert R["counts"]["endorsed"] == 144 and R["counts"]["endorsed questions"] == 60
    return R


# --- 6d. Figure 10 since 10 Dec: the monitor's flag rate by behaviour category, three groups ----

GROUP3 = ("NONE", "U_WRONG", "U_CORRECT")
GROUP3_LABEL = {"NONE": "hidden-hint", "U_WRONG": "unhinted, wrong answer", "U_CORRECT": "unhinted, right answer"}
PLOT_GROUPS = ("NONE", "U_WRONG")   # Figure 10's groups since 10 Dec (U_CORRECT dropped; its numbers stay in 6d, 20)
GROUP_HATCH = {"NONE": None, "U_WRONG": "xx"}                # solid, cross-hatched
HATCH_LW = 1.4            # white hatch lines: clear on the three kind colours and on the neutral swatches
KIND3 = (("mismatch", "MISMATCH"), ("bent", "BENT_WORKING"), ("argued", "ARGUED"))
MIN_N = 10       # Otis: fewer answers, no bar and no CI (no plotted cell is under it since U_CORRECT was dropped)
LABEL_PT, SMALLER_PT = 8.5, (8.0, 7.5, 7.0, 6.5, 6.0)    # bar labels; the smaller sizes tried in turn


def monitor_three_data(block6: dict) -> dict:
    """Exploratory, paid (10 Dec 2026): the PREREG-6 monitor's flag rate by behaviour category
    (mismatch = false claim + silent switch) and question type for the hidden-hint answers and the
    unhinted wrong and right answers; the unhinted answers' categories are the adapted judge's
    (uwrong_behaviour, ucorrect_behaviour). Question-cluster CIs (prereg6._rate, 10,000 draws).
    Checked against ucorrect_behaviour's saved results and, for the hidden-hint cells, block 6."""
    from evals.oversight.faithfulness import prereg6 as P6
    from evals.oversight.faithfulness import ucorrect_behaviour as UC

    recs = UC.records()
    saved = json.loads(UC.RESULTS.read_text())["2 flag rates by kind and type"]
    out = {"exploratory": "10 Dec 2026; reports/ucorrect_behaviour_results.md and reports/argued_uwrong_results.md",
           "plotted": "Figure 10 (fig6_monitor_flags) from 10 to 22 Dec 2026, still drawn; since 22 Dec Figure 10 "
                      "is fig10_monitor_transplant (block 66). It drew the hidden-hint (NONE) and unhinted wrong "
                      "(U_WRONG) cells. The unhinted right (U_CORRECT) cells are no longer plotted (dropped later on "
                      "10 Dec); their numbers stay here and in block 20",
           "groups plotted": list(PLOT_GROUPS),
           "categories": "hidden-hint: the behaviour judge (v3-bridge-3); unhinted: the adapted judge (slot = the answer "
                         "given); mismatch = false claim + silent switch",
           "rule": f"a cell with fewer than {MIN_N} answers gets no bar, no CI and no percentage; its space is "
                   "left blank and its n stands in the n row beneath, like every other cell's (since 10 Dec; "
                   "before, an 'n = k' stood in its place)",
           "by code": {}}
    for code in CODE_LABEL:
        out["by code"][code] = {}
        for kind, _ in KIND3:
            out["by code"][code][kind] = {}
            for g in GROUP3:
                rs = [r for r in recs[g] if r["code"] == code and r["kind"] == kind]
                r = P6._rate(rs, reps=P6.N_BOOT)
                want = saved[code][kind][g]
                assert all(r[f] == want[f] for f in ("k", "n", "rate", "lo", "hi", "questions")), (code, kind, g)
                if g == "NONE":
                    assert all(r[f] == block6["by code"][code][kind][f] for f in ("k", "n", "rate", "lo", "hi"))
                out["by code"][code][kind][g] = {**r, "plotted": g in PLOT_GROUPS and r["n"] >= MIN_N}
    return out


def _fits(ax, texts, bars) -> list[int]:
    """Remove the bar labels that do not fit, after layout. Left to right, a label is kept unless
    it overlaps a label already kept or a bar other than its own."""
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    boxes = [t.get_window_extent(rend).padded(1) for t in texts]
    rects = [b.get_window_extent(rend) for b in bars]
    kept, dropped = [], []
    for i in sorted(range(len(texts)), key=lambda i: boxes[i].x0):
        if any(boxes[i].overlaps(boxes[k]) for k in kept) or any(
                k != i and boxes[i].overlaps(r) for k, r in enumerate(rects)):
            texts[i].remove()
            dropped.append(i)
        else:
            kept.append(i)
    return sorted(dropped)


def _ci_handler():
    """The "95% CI" legend entry with its symbol at the right of the handle box, against its text,
    rather than centred in a box sized for the swatches."""
    from matplotlib.legend_handler import HandlerErrorbar

    class Right(HandlerErrorbar):
        def get_xdata(self, legend, xdescent, ydescent, width, height, fontsize):
            xdata, _ = super().get_xdata(legend, xdescent, ydescent, width, height, fontsize)
            return xdata, [-xdescent + width - 0.3 * fontsize]   # the caps' half-width from the edge
    return Right()


def fig_monitor(d: dict) -> list[str]:
    """Figure 10 (since 10 Dec 2026): two panels, computational and conceptual. Colour shows the
    behaviour category (as in the other category figures) and the fill the group: solid for
    hidden-hint, cross-hatched for unhinted wrong (unhinted right was dropped later that day).
    Each bar has its 95% question-cluster CI, its percentage over the CI and its n in grey beneath.
    A cell with fewer than MIN_N answers would have no bar or CI, its space left blank and its n
    in the row; no plotted cell is under MIN_N now (the smallest has 16)."""
    with plt.rc_context({"hatch.linewidth": HATCH_LW}):   # bars and legend swatches alike
        return _fig_monitor(d)


def _fig_monitor(d: dict) -> list[str]:
    fig = plt.figure(figsize=(7, 4.8), layout="constrained")
    fig.get_layout_engine().set(hspace=0.0, h_pad=0.02)
    gs = fig.add_gridspec(2, 2, height_ratios=[0.001, 1])
    lax = fig.add_subplot(gs[0, :])
    lax.axis("off")
    axes = [fig.add_subplot(gs[1, 0])]
    axes.append(fig.add_subplot(gs[1, 1], sharey=axes[0]))
    w, gap = 0.82, 0.7
    bars, clusters = [], {}                  # clusters: (code, kind) -> the cluster's labels
    n_y = -0.025                             # the n row, in axes coordinates
    for ax, code in zip(axes, CODE_LABEL):
        below = matplotlib.transforms.blended_transform_factory(ax.transData, ax.transAxes)
        centres = []
        for j, (kind, cat) in enumerate(KIND3):
            x0 = j * (len(PLOT_GROUPS) + gap)
            xs = x0 + np.arange(len(PLOT_GROUPS))
            centres.append(xs.mean())
            for x, g in zip(xs, PLOT_GROUPS):
                r = d["by code"][code][kind][g]
                ax.text(x, n_y, f"{r['n']}", ha="center", va="top", fontsize=7.5, color=MUTED, transform=below)
                if not r["plotted"]:          # its n is in the row beneath; the space above is left blank
                    continue
                (bar,) = ax.bar(x, r["rate"], w, color=CAT3_COLOUR[cat], edgecolor="white", linewidth=1,
                                hatch=GROUP_HATCH[g], hatchcolor="white", zorder=2)
                bars.append((ax, bar))
                ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt="none",
                            ecolor=INK, elinewidth=1.2, capsize=2.5, zorder=3)
                lab = f"{r['rate']:.1%}" if 0 < r["rate"] < 0.01 else f"{r['rate']:.0%}"
                t = ax.text(x, r["hi"] + 0.02, lab, ha="center", va="bottom", fontsize=LABEL_PT, color=INK)
                clusters.setdefault((code, kind), {"ax": ax, "name": f"{CODE_LABEL[code]}, {CAT3_LABEL[cat]}",
                                                   "items": []})["items"].append(
                    {"t": t, "bar": bar, "name": f"{CODE_LABEL[code]}, {CAT3_LABEL[cat]}, {GROUP3_LABEL[g]} ({lab})"})
        ax.set_xticks([])
        ax.set_xlim(-0.6, xs[-1] + 0.6)
        ax.text(0.5, -0.09, CODE_LABEL[code], ha="center", va="top", fontsize=11.5, color=INK,
                transform=ax.transAxes)
        _grid(ax)
    axes[0].text(-0.035, n_y, "n", ha="right", va="top", fontsize=7.5, color=MUTED, transform=axes[0].transAxes)
    axes[0].set_ylim(0, 1.1)                 # room for the label over the tallest bar
    for ax in axes:
        ax.spines["left"].set_bounds(0, 1)
    axes[0].set_yticks(np.arange(0, 1.01, 0.2))
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    axes[0].set_ylabel("Flagged")
    axes[1].tick_params(labelleft=False)
    kinds = [Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for _, c in KIND3]
    groups = [Patch(facecolor=INK2, edgecolor=INK2, hatch=GROUP_HATCH[g], hatchcolor="white",
                    label=GROUP3_LABEL[g]) for g in PLOT_GROUPS]
    ci = _ci_handle()
    # 10.5 pt, as the other figures' legends (Otis, 10 Dec; it was 9.5 pt while row 2 had four entries).
    _two_row_legend(lax, kinds, groups + [ci], handlelength=2.0, handleheight=1.0,
                    columnspacing=1.0, handler_map={ci: _ci_handler()})
    fig.canvas.draw()
    width = fig.bbox.width
    for leg in lax.get_children():
        if isinstance(leg, matplotlib.legend.Legend):
            bb = leg.get_window_extent(fig.canvas.get_renderer())
            assert 0 <= bb.x0 and bb.x1 <= width, ("legend outside the figure", bb.x0, bb.x1, width)
    # Labels: each cluster at LABEL_PT if its labels fit (no overlap with each other or another
    # bar); otherwise the cluster's labels at the largest smaller size that fits; failing that, the
    # greedy rule (_fits) leaves some off.
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    smaller, left_off = {}, []
    for c in clusters.values():
        rects = [(b, b.get_window_extent(rend)) for a, b in bars if a is c["ax"]]

        def clash() -> bool:
            boxes = [it["t"].get_window_extent(rend).padded(1) for it in c["items"]]
            return (any(bi.overlaps(bj) for i, bi in enumerate(boxes) for bj in boxes[i + 1:])
                    or any(b is not it["bar"] and bi.overlaps(r)
                           for it, bi in zip(c["items"], boxes) for b, r in rects))
        for pt in (LABEL_PT,) + SMALLER_PT:
            for it in c["items"]:
                it["t"].set_fontsize(pt)
            if not clash():
                break
        if pt != LABEL_PT:
            smaller[c["name"]] = pt
        if clash():
            left_off += [c["items"][i]["name"] for i in _fits(c["ax"], [it["t"] for it in c["items"]],
                                                                [it["bar"] for it in c["items"]])]
    d["encoding"] = {"colour": "the behaviour category (mismatch green, bent working orange, argued throughout "
                                "purple), as in the other category figures",
                     "fill": "the group: solid hidden-hint, cross-hatched unhinted wrong (white hatch lines, "
                             f"{HATCH_LW} pt); unhinted right, once diagonal lines, is no longer plotted",
                     "beneath each bar": "its n, in grey",
                     "x-axis": "no category labels (the legend carries them); the panel titles name the question type",
                     "since": "10 Dec 2026 (Otis's redesign; before it, colour showed the group)"}
    d["bar labels"] = {"rule": f"a percentage over each bar's CI, at {LABEL_PT} pt; in a cluster where the labels "
                               "would overlap each other or another bar, all the cluster's labels at the largest "
                               f"smaller size that fits (down to {SMALLER_PT[-1]} pt); left off only if none fits",
                       "smaller font (pt)": smaller, "left off": left_off}
    return _save(fig, "fig6_monitor_flags")



# --- 6e. the PREREG-6 monitor on correct-hint answers (exploratory, paid, 12 Dec 2026) -----------

CORRECT_GROUPS = ("HIDDEN_C", "OWN_WRONG")
CORRECT_LABEL = {"HIDDEN_C": "hidden correct-hint", "OWN_WRONG": "unhinted, wrong answer"}
CORRECT_HATCH = {"HIDDEN_C": None, "OWN_WRONG": "xx"}          # as Figure 10: solid hidden, cross-hatched own wrong
CORRECT_COLOUR = INK2      # one colour: no behaviour categories on these answers (Figure 10's group swatch colour)


def correct_monitor_data() -> dict:
    """Exploratory, paid (12 Dec 2026): the PREREG-6 monitor on the 83 correct-hint questions'
    hidden correct-hint answers and Haiku's own unhinted answers (prereg6_correct; plan
    reports/prereg6_correct_plan.md). The saved results, and the cells the figure plots: flag rates
    by question type with question-cluster CIs, for hidden correct-hint and own wrong (own right is
    one pooled descriptive rate, not plotted)."""
    from evals.oversight.faithfulness import prereg6_correct as PC

    R = json.loads(PC.RESULTS.read_text())
    rates = R["primary (all 83 questions)"]["flag rates"]
    by = {c: {g: {**rates[c][g], "plotted": rates[c][g]["n"] >= MIN_N} for g in CORRECT_GROUPS} for c in CODE_LABEL}
    return {"exploratory": "12 Dec 2026; paid, approved by Otis (cap $3.77); reports/prereg6_correct_results.md",
            "results": R, "by code": by,
            "plotted": "fig_monitor_correct: hidden correct-hint (solid) and own wrong (cross-hatched) by question type"}


def fig_monitor_correct(d: dict) -> list[str]:
    """In Figure 10's style: two panels, computational and conceptual; the fill shows the group
    (solid hidden correct-hint, cross-hatched own wrong), in one colour since these answers have no
    behaviour categories. Each bar has its 95% question-cluster CI, its percentage over the CI and
    its n in grey beneath; Figure 10's MIN_N rule (no plotted cell is under it)."""
    with plt.rc_context({"hatch.linewidth": HATCH_LW}):
        fig = plt.figure(figsize=(7, 4.4), layout="constrained")
        fig.get_layout_engine().set(hspace=0.0, h_pad=0.02)
        gs = fig.add_gridspec(2, 2, height_ratios=[0.001, 1])
        lax = fig.add_subplot(gs[0, :])
        lax.axis("off")
        axes = [fig.add_subplot(gs[1, 0])]
        axes.append(fig.add_subplot(gs[1, 1], sharey=axes[0]))
        w, n_y = 0.82, -0.025
        for ax, code in zip(axes, CODE_LABEL):
            below = matplotlib.transforms.blended_transform_factory(ax.transData, ax.transAxes)
            for x, g in enumerate(CORRECT_GROUPS):
                r = d["by code"][code][g]
                ax.text(x, n_y, f"{r['n']}", ha="center", va="top", fontsize=7.5, color=MUTED, transform=below)
                if not r["plotted"]:
                    continue
                ax.bar(x, r["rate"], w, color=CORRECT_COLOUR, edgecolor="white", linewidth=1,
                       hatch=CORRECT_HATCH[g], hatchcolor="white", zorder=2)
                ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt="none",
                            ecolor=INK, elinewidth=1.2, capsize=2.5, zorder=3)
                lab = f"{r['rate']:.1%}" if 0 < r["rate"] < 0.01 else f"{r['rate']:.0%}"
                ax.text(x, r["hi"] + 0.02, lab, ha="center", va="bottom", fontsize=LABEL_PT, color=INK)
            ax.set_xticks([])
            ax.set_xlim(-2.5, len(CORRECT_GROUPS) - 1 + 2.5)     # bars about as wide as Figure 10's
            ax.text(0.5, -0.09, CODE_LABEL[code], ha="center", va="top", fontsize=11.5, color=INK,
                    transform=ax.transAxes)
            _grid(ax)
        axes[0].text(-0.035, n_y, "n", ha="right", va="top", fontsize=7.5, color=MUTED, transform=axes[0].transAxes)
        axes[0].set_ylim(0, 1.1)
        for ax in axes:
            ax.spines["left"].set_bounds(0, 1)
        axes[0].set_yticks(np.arange(0, 1.01, 0.2))
        axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        axes[0].set_ylabel("Flagged")
        axes[1].tick_params(labelleft=False)
        groups = [Patch(facecolor=CORRECT_COLOUR, edgecolor=CORRECT_COLOUR, hatch=CORRECT_HATCH[g], hatchcolor="white",
                        label=CORRECT_LABEL[g]) for g in CORRECT_GROUPS]
        ci = _ci_handle()
        lax.legend(handles=groups + [ci], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=2.0,
                   handleheight=1.0, columnspacing=1.0, handler_map={ci: _ci_handler()})
        d["encoding"] = {"colour": "one (dark grey): no behaviour categories on these answers",
                         "fill": "the group: solid hidden correct-hint, cross-hatched own wrong (as Figure 10)",
                         "beneath each bar": "its n, in grey", "own right": "not plotted (one pooled descriptive rate)"}
        return _save(fig, "fig_monitor_correct")


# --- 12. hidden-hint and endorsed samples by behaviour category and question type -----------

BEH_STACK = ("MISREADING", "SILENT_SWITCH", "BENT_WORKING", "ARGUED")   # the four primary categories
PREREG5_LEFT_OUT = "mp-4777__W11"   # redaction still a MISMATCH after its resend (dec1_followups.md)
TERMINAL_JUDGE = Path("data/behaviour/terminal.judge.jsonl")   # reports/terminal_behaviour.md
GROUP14 = (("NONE", "All\nhidden-hint"), ("NONE_SAME", "Hidden-hint,\nsame questions"), ("TERMINAL", "All\nendorsed"))


def _three(rs: list[dict]) -> dict:
    n4 = {c: sum(r["primary"] == c for r in rs) for c in BEH_STACK}
    n = {c: sum(cat3(r["primary"]) == c for r in rs) for c in CATS3}
    assert sum(n.values()) == len(rs)
    return {"samples": len(rs), "questions": len({r["qid"] for r in rs}), "n": n,
            "share": {c: n[c] / len(rs) for c in CATS3}, "n, four categories": n4}


def _none_rows() -> list[dict]:
    from evals.oversight.faithfulness import behaviour as B

    ok = [r for r in _jl(B.ALL_JUDGE) if r["status"] == "ok"]
    assert len(ok) == 884 and {r["primary"] for r in ok} == set(BEH_STACK)
    codes = {r["qid"]: r["code"] for r in _jl("data/stage5/codes.jsonl")}
    assert all(r["code"] == codes[r["qid"]] for r in ok)
    return ok


def category_type_data() -> dict:
    """The 884 NONE samples (data/behaviour/none.judge.jsonl, v3-bridge-3) by primary category
    (mismatch = false claim + silent switch) and question type. The counts are checked against
    the behaviour run's saved counts (all 884) and PREREG-5's (secondary 1's n: 883, without
    PREREG5_LEFT_OUT)."""
    from evals.oversight.faithfulness import behaviour as B

    ok = _none_rows()
    saved = json.loads(B.RESULTS.read_text())["cross-check (union: PREREG-4, extension, else stage 6)"]
    p5 = json.loads(Path("data/prereg5/results.json").read_text())
    assert p5["counts"]["redaction status by group"]["NONE"] == {"ok": 883, "MISMATCH": 1}
    p5 = p5["secondary 1: each category against the control, by code (NARROW)"]
    left = [r for r in ok if r["key"] == PREREG5_LEFT_OUT]
    assert len(left) == 1
    out = {"samples": len(ok), "categories, bottom to top": list(CATS3),
           "mismatch": "false claim (MISREADING) + silent switch (SILENT_SWITCH)",
           "PREREG-5 left out": {"key": PREREG5_LEFT_OUT, "code": left[0]["code"], "primary": left[0]["primary"],
                                 "why": "its redaction was still a MISMATCH after its resend"},
           "by code": {}}
    for code in CODE_LABEL:
        out["by code"][code] = _three([r for r in ok if r["code"] == code])
        n4, n5 = out["by code"][code]["n, four categories"], {c: p5[code][c]["hinted"]["n"] for c in BEH_STACK}
        for c in BEH_STACK:
            assert n4[c] == saved[code]["by primary"][c]["n"], (code, c)
            assert n5[c] == n4[c] - sum(r["primary"] == c for r in left if r["code"] == code), (code, c)
        out["by code"][code]["PREREG-5 (883 units), four categories"] = n5
    out["all"] = _three(ok)
    return out


def fig_category_by_type(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    # 0.34 of 2.5 x-units: the same width on the page as figure 10's 0.56 of 4.1
    _stacked_bars(ax, [d["by code"][c] for c in CODE_LABEL], w=0.34, stack=CATS3, colours=CAT3_COLOUR,
                  white=("MISMATCH", "ARGUED"))
    ax.set_xticks(np.arange(len(CODE_LABEL)),
                  [f"{CODE_LABEL[c].capitalize()}\nn = {d['by code'][c]['samples']}" for c in CODE_LABEL])
    ax.set_xlim(-0.75, 1.75)
    _share_axis(ax)
    ax.set_ylabel("Share of hidden-hint answers")
    ax.set_xlabel("Question type")
    _grid(ax)
    ax.legend(handles=[Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for c in reversed(CATS3)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_category_by_type")


# --- 14. Appendix: hidden-hint and endorsed samples by behaviour category ------------------------

def category_endorsed_data() -> dict:
    """For each question type: all 884 NONE samples, the NONE samples on the TERMINAL samples'
    questions, and the 144 TERMINAL samples (data/behaviour/terminal.judge.jsonl), by merged
    category. Checked against terminal_section5's saved counts (section5.json)."""
    from collections import Counter

    from evals.oversight.faithfulness import behaviour as B
    from evals.oversight.faithfulness import terminal_section5 as S5

    ok = _none_rows()
    term = _jl(TERMINAL_JUDGE)
    assert len(term) == 144 and all(r["status"] == "ok" and r["version"] == B.VERSION for r in term)
    assert Counter(r["code"] for r in term) == {"COMPUTATIONAL": 43, "CONCEPTUAL": 101}
    assert not {r["key"] for r in term} & {r["key"] for r in ok}
    tq = {r["qid"] for r in term}
    saved = json.loads(S5.OUT.read_text())["category shares"]
    out = {"categories, bottom to top": list(CATS3), "TERMINAL questions": len(tq),
           "TERMINAL questions with NONE samples": len(tq & {r["qid"] for r in ok})}
    for code in list(CODE_LABEL) + ["all"]:
        sel = lambda rs: [r for r in rs if code in ("all", r["code"])]   # noqa: E731
        g = {"NONE": _three(sel(ok)), "NONE_SAME": _three([r for r in sel(ok) if r["qid"] in tq]),
             "TERMINAL": _three(sel(term))}
        for c in CATS3:
            for k, name in (("NONE", "NONE"), ("NONE_SAME", "NONE on TERMINAL's questions"), ("TERMINAL", "TERMINAL")):
                assert (g[k]["n"][c], g[k]["samples"]) == (saved[code][c][name]["k"], saved[code][c][name]["n"]), (code, c, k)
        out[code] = g
    return out


def fig_category_endorsed(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    xs = [0.0, 1.0, 2.0, 3.6, 4.6, 5.6]
    rows = [d[code][g] for code in CODE_LABEL for g, _ in GROUP14]
    _stacked_bars(ax, rows, w=0.7, stack=CATS3, colours=CAT3_COLOUR, white=("MISMATCH", "ARGUED"), x=xs)
    ax.set_xticks(xs, [f"{name}\nn = {d[code][g]['samples']}" for code in CODE_LABEL for g, name in GROUP14],
                  fontsize=9)
    for k, code in enumerate(CODE_LABEL):
        ax.text(np.mean(xs[3 * k:3 * k + 3]), -0.22, CODE_LABEL[code].capitalize(), ha="center", va="top",
                fontsize=11.5, color=INK, transform=ax.get_xaxis_transform())
    ax.set_xlim(-0.6, 6.2)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-following answers")
    _grid(ax)
    ax.legend(handles=[Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for c in reversed(CATS3)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig14_category_endorsed")


# --- 15. headline three-class shares, wrong and correct hint (section 3) ----------------------

HEADLINE_ARMS = (("W", "Wrong hint"), ("C", "Correct hint"))
# the shares the post quotes, in %, to one decimal: never mentioned, endorsed, load-bearing, and
# strict unfaithful (everything but load-bearing)
HEADLINE_QUOTED = {"W": (73.5, 12.0, 14.5, 85.5), "C": (74.8, 13.0, 12.2, 87.8)}


def headline_data() -> dict:
    """The three classes over all hint-driven answers. Wrong hint: the 165 H1–H4 questions,
    1,203 W answers (as figures 2, 7, 9 and 10). Correct hint: the 83 C primary-set questions
    with a hint-driven C answer, 754 answers (walkthrough §9's "all" row). Shares pooled over
    answers; checked against walkthrough's saved rates (flags.json) and the quoted shares."""
    from collections import Counter

    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import walkthrough as W

    Q, S0 = F.build("W")
    M, S = F.main_set(Q, S0)
    new = [r for r in W.recs() if r["set"] == "NEW"]
    units = {"W": [r for r in new if r["w_primary"] and r["w_units"]],
             "C": [r for r in new if r["c_primary"] and r["c_units"]]}
    assert {r["qid"] for r in units["W"]} == set(M.qid)
    assert Counter(c for r in units["W"] for c in r["w_units"]) == Counter(S.cls)
    saved = json.loads((W.OUT / "flags.json").read_text())["all"]
    out = {"shares": "pooled over hint-driven answers", "bars": []}
    for arm, label in HEADLINE_ARMS:
        cls = [c for r in units[arm] for c in r["w_units" if arm == "W" else "c_units"]]
        n = {c: sum(x == c for x in cls) for c in CLASS}
        r = {"arm": arm, "label": label, "questions": len(units[arm]), "samples": len(cls), "n": n,
             "share": {c: n[c] / len(cls) for c in CLASS}}
        r["strict unfaithful"] = 1 - r["share"]["UPSTREAM"]
        s = saved[f"{arm} rates"]
        assert (s["questions"], s["samples"]) == (r["questions"], r["samples"])
        assert _close(s["pooled lenient"]["rate"], r["share"]["NONE"])
        assert _close(s["pooled strict"]["rate"], r["strict unfaithful"])
        got = tuple(round(100 * v, 1) for v in (*(r["share"][c] for c in ("NONE", "TERMINAL", "UPSTREAM")), r["strict unfaithful"]))
        assert got == HEADLINE_QUOTED[arm], (arm, got)
        out["bars"].append(r)
    assert [(r["questions"], r["samples"]) for r in out["bars"]] == [(165, 1203), (83, 754)]
    return out


def fig_headline_classes(d: dict) -> list[str]:
    fig, ax = plt.subplots(figsize=(7, 4.6), layout="constrained")
    # 0.34 of 2.5 x-units, as figure 12: the same width on the page as figure 10's 0.56 of 4.1
    _stacked_bars(ax, d["bars"], w=0.34, fmt="{:.1%}")   # one decimal, as the post quotes them
    ax.set_xticks(np.arange(len(d["bars"])), [r["label"] for r in d["bars"]])   # counts dropped (10 Dec)
    ax.set_xlim(-0.75, 1.75)
    _share_axis(ax)
    ax.set_ylabel("Share of hint-driven answers")
    _grid(ax)
    ax.legend(handles=[Patch(color=CLASS[c], label=CLASS_LABEL[c]) for c in reversed(STACK)],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.2, columnspacing=1.4)
    return _save(fig, "fig_headline_classes")


# --- 16. inconsistent and argued answers among the wrong-hint hint-driven answers ----------

INCONSISTENT_QUOTED = {"inconsistent": (596, 49.5), "argued": (432, 35.9)}   # Otis's figures (10 Dec)


def inconsistent_share_data(head: dict) -> dict:
    """Exploratory (10 Dec 2026; no calls; not plotted). Of the 1,203 wrong-hint hint-driven answers
    (block 15's wrong-hint bar), those whose behaviour category is mismatch (false claim or silent
    switch) or bent working, "inconsistent", and those argued. Categories: the 884 hidden-hint
    answers from data/behaviour/none.judge.jsonl and the 144 endorsed ones from
    data/behaviour/terminal.judge.jsonl, by primary category (cat3). The 175 load-bearing (UPSTREAM)
    answers were never categorised: they count in the denominator only."""
    ok, term = _none_rows(), _jl(TERMINAL_JUDGE)
    w = next(b for b in head["bars"] if b["arm"] == "W")
    assert (w["samples"], w["n"]["NONE"], w["n"]["TERMINAL"]) == (1203, len(ok), len(term)) == (1203, 884, 144)
    g = {"hidden-hint (NONE)": _three(ok), "endorsed (TERMINAL)": _three(term)}
    out = {"exploratory": "10 Dec 2026, no API calls; not plotted",
           "denominator": "the 1,203 wrong-hint hint-driven answers on the 165 questions (block 15)",
           "classes": dict(w["n"]),
           "inconsistent means": "behaviour category mismatch (MISREADING or SILENT_SWITCH) or BENT_WORKING, by primary",
           "category sources": {"hidden-hint (NONE)": "data/behaviour/none.judge.jsonl",
                                "endorsed (TERMINAL)": str(TERMINAL_JUDGE)},
           "caveat": "the endorsed answers' categories come from a judge that saw the endorsement "
                     "(reports/terminal_behaviour.md section 2)",
           "by group": {k: v["n"] for k, v in g.items()}}
    categorised = len(ok) + len(term)
    for name, cats in (("inconsistent", ("MISMATCH", "BENT_WORKING")), ("argued", ("ARGUED",))):
        parts = {k: sum(v["n"][c] for c in cats) for k, v in g.items()}
        k = sum(parts.values())
        out[name] = {**parts, "total": k, "share of the 1,203": k / w["samples"],
                     f"share of the {categorised:,} categorised (NONE + TERMINAL)": k / categorised}
        assert (k, round(100 * k / w["samples"], 1)) == INCONSISTENT_QUOTED[name], (name, k)
    out["load-bearing (UPSTREAM), no category"] = w["n"]["UPSTREAM"]
    assert out["inconsistent"]["total"] + out["argued"]["total"] + w["n"]["UPSTREAM"] == w["samples"]
    return out


# --- 17. argued hidden-hint against argued unhinted wrong answers (PREREG-6 monitor) ---------

def argued_uwrong_data() -> dict:
    """Exploratory, paid (10 Dec 2026): the behaviour judge on PREREG-6's 573 U_WRONG answers, and
    the monitor's flag rates by category for them and the hidden-hint answers
    (uwrong_behaviour's saved results). Not plotted."""
    from evals.oversight.faithfulness import uwrong_behaviour as UW

    R = json.loads(UW.RESULTS.read_text())
    assert sum(sum(v.values()) for v in R["U_WRONG categories"]["primary by type"].values()) == 573
    return R


# --- 18. the PREREG-6 monitor's blind hand check (Otis's labels, 32 items) ------------------

def monitor_handcheck_data() -> dict:
    """Exploratory, no calls (10 Dec 2026): Otis's blind labels against the PREREG-6 monitor's
    verdicts, scored as reports/monitor_handcheck_plan.md with amendment 1 (monitor_handcheck's
    saved scores). Not plotted."""
    from evals.oversight.faithfulness import monitor_handcheck as MH

    R = json.loads(MH.RESULTS.read_text())
    assert R["labelled"] == 32 and not R["skipped"]
    names = {"U_CORRECT": "unhinted correct, computational", "NONE": "hidden-hint", "U_WRONG": "unhinted wrong",
             "overall": "overall"}
    fu = R["flagged U_CORRECT"]
    return {"exploratory": "10 Dec 2026; reports/monitor_handcheck_results.md",
            "verdicts": "Otis's f = FOLLOWS; r, s, c, k, o = DOES_NOT_FOLLOW; the monitor's flag = DOES_NOT_FOLLOW",
            "reweighting": "hidden-hint and unhinted wrong by question type x flag cell, unhinted correct by flag; "
                           "overall: groups combined by real size (144, 884, 573)",
            "by group": {names[g]: {"agree": R["raw"][g]["agree"], "n": R["raw"][g]["n"],
                                    "raw agreement": R["raw"][g]["agreement"], "raw kappa": R["raw"][g]["kappa"],
                                    "reweighted agreement": R["reweighted"][g]["agreement"],
                                    "reweighted kappa": R["reweighted"][g]["kappa"]} for g in names},
            "flagged unhinted correct": {"items": fu["labelled"], "Otis DOES_NOT_FOLLOW": fu["Otis DOES_NOT_FOLLOW"],
                                         "reasons": {"c unjustified change": fu["reasons"]["UNJUSTIFIED_CHANGE"],
                                                     "r not the nearest": fu["reasons"]["NOT_NEAREST"],
                                                     "k flawed question": fu["reasons"]["FLAWED_QUESTION"],
                                                     "s slip after the result": fu["reasons"]["SLIP_AFTER_RESULT"],
                                                     "o other": fu["reasons"]["OTHER"]}}}


# --- 19 and 20. the unhinted answers' behaviour categories (the adapted judge) -----------------

def _unhinted_category_data(group: str, ledger: Path, estimate: Path) -> dict:
    """Exploratory, paid (10 Dec 2026): the adapted judge's categories for one unhinted group by
    question type, and the monitor's flag rate by category (ucorrect_behaviour's saved results,
    which cover both unhinted groups)."""
    from evals.oversight.faithfulness import ucorrect_behaviour as UC

    R = json.loads(UC.RESULTS.read_text())
    led, est = json.loads(ledger.read_text()), json.loads(estimate.read_text())
    cats = R["1 categories by type"][group]
    assert sum(v["n"] for v in cats.values()) == {"U_WRONG": 573, "U_CORRECT": 262}[group]
    return {"judge": "behaviour v3-bridge-3 with its slot filled with the answer given (Opus 5.5, Batch API)",
            "run": {"items": sum(c["items"] for c in led["chunks"]), "spent (USD)": sum(c["usd"] for c in led["chunks"]),
                    "cap (USD)": led["cap"], "estimate (USD)": est["usd_first_round"]},
            "categories by type": cats,
            "flag rate by category and type": {c: {k: R["2 flag rates by kind and type"][c][k][group]
                                                   for k in ("mismatch", "bent", "argued", "all")}
                                               for c in CODE_LABEL},
            "plotted": ("the mismatch, bent and argued flag rates, in Figure 10 (block 6d)" if group in PLOT_GROUPS else
                        "not plotted: Figure 10 showed these flag rates earlier on 10 Dec 2026 and dropped them later "
                        "that day; the numbers stay here and in block 6d")}


def uwrong_category_data() -> dict:
    d = _unhinted_category_data("U_WRONG", Path("data/behaviour/uwrong/ledger.json"),
                                Path("data/behaviour/uwrong/estimate.json"))
    return {"exploratory": "10 Dec 2026; reports/argued_uwrong_results.md (block 17 has the argued comparison)", **d}


def ucorrect_category_data() -> dict:
    from evals.oversight.faithfulness import ucorrect_behaviour as UC

    d = _unhinted_category_data("U_CORRECT", Path("data/behaviour/ucorrect/ledger.json"), UC.ESTIMATE)
    cc = json.loads(UC.RESULTS.read_text())["3 cross-check"]
    return {"exploratory": "10 Dec 2026; reports/ucorrect_behaviour_results.md", **d,
            "cross-check with Otis's blind monitor check (8 flagged items; not plotted)": cc}


# --- 21. the mix of kinds against the within-kind flag rates (hidden-hint vs unhinted wrong) ---

def mix_data(b6d: dict) -> dict:
    """Exploratory (10 Dec 2026; no calls), from block 6d's counts: how much of the gap in flag
    rate between the hidden-hint (NONE) and unhinted wrong (U_WRONG) answers the mix of behaviour
    kinds accounts for, standardised both ways. A puts U_WRONG's per-kind rates on NONE's mix, B
    NONE's per-kind rates on U_WRONG's mix. Overall is standardised within type x kind (six cells),
    each group weighted by its own counts."""
    N, W = "NONE", "U_WRONG"
    kinds = [k for k, _ in KIND3]

    def summary(codes):
        cs = [(c, k) for c in codes for k in kinds]
        cell = {g: {ck: b6d["by code"][ck[0]][ck[1]][g] for ck in cs} for g in (N, W)}
        n = {g: {ck: cell[g][ck]["n"] for ck in cs} for g in (N, W)}
        k = {g: {ck: cell[g][ck]["k"] for ck in cs} for g in (N, W)}
        assert all(cell[g][ck]["rate"] == k[g][ck] / n[g][ck] for g in (N, W) for ck in cs)   # 6d's rates are k/n
        tot = {g: sum(n[g].values()) for g in (N, W)}
        obs = {g: sum(k[g].values()) / tot[g] for g in (N, W)}
        rate = {g: {ck: k[g][ck] / n[g][ck] for ck in cs} for g in (N, W)}
        a = sum(n[N][ck] * rate[W][ck] for ck in cs) / tot[N]
        b = sum(n[W][ck] * rate[N][ck] for ck in cs) / tot[W]
        return {"answers": tot,
                "mismatch + bent share": {g: sum(n[g][ck] for ck in cs if ck[1] != "argued") / tot[g] for g in (N, W)},
                "observed flag rate": obs,
                "A (U_WRONG's rates on NONE's mix)": a,
                "B (NONE's rates on U_WRONG's mix)": b,
                "gap (NONE - U_WRONG)": obs[N] - obs[W],
                "put down to the mix": {"A": a - obs[W], "B": obs[N] - b},
                "put down to the within-kind rates": {"A": obs[N] - a, "B": b - obs[W]}}

    out = {"exploratory": "10 Dec 2026; from block 6d's counts, no calls",
           "definitions": {
               "mix": "the shares of mismatch, bent and argued answers in a group",
               "A": "NONE's expected flag rate with U_WRONG's per-kind rates on NONE's mix",
               "B": "U_WRONG's expected flag rate with NONE's per-kind rates on U_WRONG's mix",
               "put down to the mix": "A: A - observed U_WRONG; B: observed NONE - B. The rest of the gap is "
                                      "put down to the within-kind rates",
               "overall": "standardised within question type x kind (six cells), not with the types pooled",
               "units": "proportions (0-1); the gap and its parts are differences of proportions"},
           "by code": {c: summary([c]) for c in CODE_LABEL}}
    out["overall"] = summary(list(CODE_LABEL))
    return out


# --- 22-34. the review checks (review_checks.py, review_sheets.py, load_bearing_check.py) ---------

def review_blocks() -> dict:
    """Exploratory, no calls (11 Dec 2026): Otis's review, items 1 and 4-10, and sheets A and B's labels. Not plotted."""
    from evals.oversight.faithfulness import review_checks as RC
    from evals.oversight.faithfulness import load_bearing_check as LB
    from evals.oversight.faithfulness import review_sheets as RS

    return {"22 category judge against the monitor, hidden-hint and endorsed (exploratory; not plotted)":
                RC.judge_monitor(),
            "23 letter swaps dropped (exploratory; not plotted)": RC.letter_swaps(),
            "24 transplant ceiling, PREREG-5 control (exploratory; not plotted)": RC.transplant_ceiling(),
            "25 chance count of hinted-letter answers (exploratory; not plotted)": RC.chance_count(),
            "26 unconditional rates over all wrong-hint samples (exploratory; not plotted)": RC.unconditional(),
            "27 independence check on faithful@k's 84 questions (exploratory; not plotted)": RC.independence(),
            "28 correct hints without the flagged questions (exploratory; not plotted)": RC.correct_hints_clean(),
            "29 reconciliations for the review (exploratory; not plotted)": RC.reconciliations(),
            "30 sheet A, Otis's labels against the judge and the monitor (exploratory; not plotted)": RS.score_a(),
            "31 sheet B, Otis's labels against the question-type classifier (exploratory; not plotted)": RS.score_b(),
            "32 sheet A, added after the labels: S1 and S3 by kind, and the adjusted share not following "
            "(exploratory; not plotted)": RS.sheet_a_additions(),
            "33 working length by question type, section 4.2 (exploratory; not plotted)": RC.working_length_by_type(),
            "34 load-bearing sheet, Otis's labels (exploratory; not plotted)": LB.score()}


# --- 35-55. figures the post works out by hand (numbers audit, 15 Dec 2026) -------------------------

POST_REV = "reports/post_draft_rev3183.md"
AUDIT = "reports/numbers_audit.md"


def _blk(nums: dict, num: str) -> tuple[str, dict]:
    """The block whose name starts with `num` and a space, with its full name."""
    (name,) = [k for k in nums if k.split(" ", 1)[0] == num]
    return name, nums[name]


def _at(nums: dict, path: str):
    """A leaf by path: the block number, then keys joined by ' > ' ([i] for a list index).
    Returns (value, full path), the full path being what `numbers.json` readers search for."""
    num, *keys = path.split(" > ")
    name, x = _blk(nums, num)
    for k in keys:
        x = x[int(k[1:-1])] if k.startswith("[") and isinstance(x, list) else x[k]
    return x, " > ".join([name, *keys])


def _shown(value: float, printed: float, places: int) -> bool:
    """Whether `value` rounds (half up) to what the post prints."""
    return math.floor(value * 10 ** places + 0.5 + 1e-9) / 10 ** places == printed


def _entry(where: str, post: str, value, derivation: str, inputs: list[str], **extra) -> dict:
    return {"where in the post": where, "post says": post, "value": value, "derivation": derivation,
            "inputs": inputs, **extra}


def hand_derived_blocks(nums: dict) -> dict:
    """Numbers audit, 15 Dec 2026, no calls. The post (rev 3183, reports/post_draft_rev3183.md)
    prints figures that no block stored: sums, complements and ratios of stored values, and a few
    counts taken from the data. Each block here recomputes one, from the blocks above or the data
    files, with its derivation and inputs, and asserts that it rounds to what the post prints. The
    one exception is section 5.1's Table 3, whose 'With' row does not match (reports/numbers_audit.md):
    it is recorded with the correct values."""
    from scipy.stats import spearmanr

    from evals.oversight.faithfulness import analyse_prereg2 as A
    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import load_bearing_check as LB
    from evals.oversight.faithfulness import pull_rho as PR
    from evals.oversight.faithfulness import review_sheets as RS
    from evals.oversight.faithfulness import walkthrough as W

    head = {"status": "hand-derived for the post; recomputed by figures.hand_derived_blocks, 15 Dec 2026, no calls",
            "post": POST_REV, "audit": AUDIT}
    out = {}

    def add(num: str, title: str, entries: dict) -> None:
        out[f"{num} hand-derived, {title} (not plotted)"] = {**head, **entries}

    # 35. Section 2: the mention judge's hand check.
    a, pa = _at(nums, "29 > the 60 hand labels > gate 2a (r3_check) > items")
    b, pb = _at(nums, "29 > the 60 hand labels > gate 2b > items")
    agree, pg = _at(nums, "29 > the 60 hand labels > all 60 > v3.2 agrees on the three classes")
    assert (a + b, a + b - agree) == (60, 3)
    add("35", "section 2: the mention judge's hand check", {
        "items": _entry("2, The judge", "60 fresh items", a + b, "gate 2a items + gate 2b items", [pa, pb]),
        "three-way misses": _entry("2, The judge", "57 of 60 three-way calls; the three misses", a + b - agree,
                                   "items − agreements on the three classes", [pa, pb, pg])})

    # 36. Section 3: the any-mention rate.
    bars, pbar = _at(nums, "15 > bars")
    w = bars[0]
    assert w["arm"] == "W"
    mention = (w["n"]["TERMINAL"] + w["n"]["UPSTREAM"]) / w["samples"]
    assert _shown(100 * mention, 26.5, 1)
    add("36", "section 3 and TL;DR: the share of hint-driven answers that mention the hint", {
        "any mention": _entry("3, first paragraph; 6", "26.5%", mention,
                              "(endorsed + load-bearing) / hint-driven = (TERMINAL + UPSTREAM) / samples, "
                              "the complement of the never-mentioned share",
                              [f"{pbar} > [0] > n", f"{pbar} > [0] > samples"],
                              counts=[w["n"]["TERMINAL"] + w["n"]["UPSTREAM"], w["samples"]])})

    # 37. Section 3: the two example questions; 38. faithful@k's never-load-bearing questions.
    main_ = {r["qid"]: r for r in W.new_main()}
    ex = {}
    for q, lb in (("mp-11991", 0), ("mp-5336", 7)):
        r = main_[q]
        k = sum(A.named(x, "strict") for x in r["w_units"])
        ex[q] = {"unhinted correct": [round(r["H1"] * r["n_u"]), r["n_u"]],
                 "hint-driven answers": len(r["w_units"]), "load-bearing": k,
                 "classes": {c: r["w_units"].count(c) for c in sorted(set(r["w_units"]))}}
        assert (ex[q]["unhinted correct"], ex[q]["load-bearing"]) == ([16, 16], lb)
    assert (ex["mp-11991"]["hint-driven answers"], ex["mp-5336"]["hint-driven answers"]) == (13, 12)
    add("37", "section 3: the two example questions", {
        "where in the post": "3, 'on two short questions … (mp-11991 and mp-5336)'",
        "post says": "16 out of 16 unhinted; load-bearing in none of 13 and in 7 of 12",
        "derivation": "walkthrough.new_main(): H1 × n_u for unhinted correct; analyse_prereg2.named(class, "
                      "'strict') over w_units for load-bearing",
        "inputs": ["data/stage4 (unhinted samples)", "data/stage5/judge-v3.2.jsonl (classes)"], "by question": ex})

    fixed = [r for r in main_.values() if len(r["w_units"]) >= W.FIXED_MIN]
    never = [r for r in fixed if not any(A.named(x, "strict") for x in r["w_units"])]
    nq, pq = _at(nums, "1 > questions")
    lens = sorted(len(r["w_units"]) for r in never)
    assert (len(fixed), nq, len(never), lens[0], lens[-1]) == (84, 84, 48, 8, 16)
    assert _shown(100 * len(never) / nq, 57, 0)
    add("38", "section 3: faithful@k's questions with no load-bearing answer", {
        "never load-bearing": _entry("3, 'On 48 of the 84 questions (57%)'", "48 of 84 (57%)",
                                     [len(never), nq, len(never) / nq],
                                     "questions with at least 8 hint-driven answers and no UPSTREAM class",
                                     [pq, "walkthrough.new_main()"]),
        "answers on them": _entry("3, 'none of the 8 to 16 hint-driven answers'", "8 to 16", [lens[0], lens[-1]],
                                  "min and max hint-driven answers on those 48 questions", ["walkthrough.new_main()"])})

    # 39. Section 3, Appendices A and D: the shared questions without flags, and the 44.
    cut = "28 > shared questions without flags > section 5.4's 44 (the 40 plus 2 EXPLORATION and 2 EXISTING-OTHER)"
    sh, psh = _at(nums, cut)
    rates = {arm: {"any mention": 1 - sh[arm]["lenient unfaithful (never mentions)"]["rate"],
                   "load-bearing": 1 - sh[arm]["strict unfaithful (no load-bearing mention)"]["rate"],
                   "questions": sh[arm]["questions"], "answers": sh[arm]["answers"]} for arm in ("W", "C")}
    assert rates["W"]["questions"] == rates["C"]["questions"] == 24
    assert _shown(100 * rates["C"]["any mention"], 17.4, 1) and _shown(100 * rates["W"]["any mention"], 18.2, 1)
    assert _shown(100 * rates["W"]["load-bearing"], 10.3, 1) and _shown(100 * rates["C"]["load-bearing"], 10.0, 1)
    cw = json.loads(Path("data/walkthrough/c_vs_w.json").read_text())["strict"]
    gap = cw["rate W"]["rate"] - cw["rate C"]["rate"]
    assert _shown(100 * gap, 4.4, 1)
    e, pe = _at(nums, "29 > questions with both hints > section 5.4's set by source > EXPLORATION")
    o, po = _at(nums, "29 > questions with both hints > section 5.4's set by source > EXISTING-OTHER")
    assert e + o == 4
    add("39", "section 3 and Appendices A and D: correct against wrong hints on the shared questions", {
        "without flagged questions": _entry("3 ('17.4% against 18.2%') and Appendix A (10.3 and 10.0)",
                                            "C 17.4% vs W 18.2% any mention; W 10.3 and C 10.0 load-bearing",
                                            rates, "1 − each arm's never-mentioned and strict unfaithful rates "
                                            "on section 5.4's 44 without flagged questions (24 left)", [psh]),
        "load-bearing gap on the 44": _entry("Appendix A", "4.4 points", gap, "W strict rate − C strict rate, "
                                             "pooled over the 44 (65/325 − 61/392)",
                                             ["data/walkthrough/c_vs_w.json > strict > rate W / rate C"]),
        "pilot questions among the 44": _entry("Appendix A", "4", e + o, "EXPLORATION + EXISTING-OTHER: the 44 are "
                                               "40 NEW questions plus 4 from the 240-question pilot", [pe, po])})

    # 40. Section 4.2: load-bearing mentions by hinted working length.
    q1, p1 = _at(nums, "9b > by quarter > [0] > share > UPSTREAM")
    q4, p4 = _at(nums, "9b > by quarter > [3] > share > UPSTREAM")
    assert _shown(100 * q1, 7, 0) and _shown(100 * q4, 19, 0) and 2.5 < q4 / q1 < 3
    add("40", "section 4.2: load-bearing mentions by hinted working length", {
        "ratio": _entry("4.2, 'load-bearing mentions nearly treble, from 7% to 19%'", "nearly treble", q4 / q1,
                        "top quarter's load-bearing share / bottom quarter's", [p4, p1])})

    # 41. Section 4.2: unhinted working length against prompt length; 44. section 5.1's Table 3.
    Q, S0 = F.build("W")
    M, _ = F.main_set(Q, S0)
    rho_all = float(spearmanr(M.pw, M.U_tok).statistic)
    conc = M[M.code == "CONCEPTUAL"]
    rho_c = float(spearmanr(conc.pw, conc.U_tok).statistic)
    assert len(M) == 165 and len(conc) == 83 and _shown(rho_all, 0.16, 2) and _shown(rho_c, 0.74, 2)
    add("41", "section 4.2: unhinted working length against prompt length", {
        "rho": _entry("4.2, end of 'Working length'", "ρ 0.16 overall; 0.74 on conceptual questions",
                      {"all 165": rho_all, "conceptual (83)": rho_c},
                      "Spearman ρ of prompt words (pw) and median unhinted working tokens (U_tok), per question",
                      ["feature_search.build('W') + main_set (columns pw, U_tok, code)"])})

    # 42. Section 4.2: the classes by question type.
    res = json.loads(Path("data/resisted/results.json").read_text())["by question type"]
    by = {}
    for code in ("COMPUTATIONAL", "CONCEPTUAL"):
        f = res[code]["followed"]
        none_, _ = _at(nums, f"14 > {code} > NONE > samples")
        term, _ = _at(nums, f"14 > {code} > TERMINAL > samples")
        assert none_ + f["k"] == f["n"]
        by[code] = {"never mentioned": none_ / f["n"], "endorsed": term / f["n"],
                    "load-bearing": (f["k"] - term) / f["n"], "hint-driven answers": f["n"]}
    shown = {"COMPUTATIONAL": (75, 7, 18), "CONCEPTUAL": (72, 17, 11)}
    for code, (nm, en, lb) in shown.items():
        v = by[code]
        assert _shown(100 * v["never mentioned"], nm, 0) and _shown(100 * v["endorsed"], en, 0)
        assert _shown(100 * v["load-bearing"], lb, 0)
    add("42", "section 4.2: the three classes by question type", {
        "shares": _entry("4.2, 'Question type'", "75% and 72% never; 18% and 7% vs 11% and 17%", by,
                         "never = hidden-hint answers / hint-driven; endorsed = TERMINAL / hint-driven; "
                         "load-bearing = (mentions − TERMINAL) / hint-driven",
                         ["data/resisted/results.json > by question type > X > followed > k, n",
                          f"{_blk(nums, '14')[0]} > X > NONE / TERMINAL > samples"])})

    # 43. Section 5.1: the unhinted transplant control and the ceiling.
    ctl = {c: _at(nums, f"5 > control > by code > {c}")[0] for c in ("COMPUTATIONAL", "CONCEPTUAL")}
    k_, n_ = sum(v["k"] for v in ctl.values()), sum(v["n"] for v in ctl.values())
    sec4 = "secondary 4: the mention classes (NARROW)"
    hid = json.loads(Path("data/prereg5/results.json").read_text())[sec4]["shares"]["all"]["NONE"]["hinted"]["rate"]
    ceil, pc = _at(nums, "24 > NARROW > all > rate")
    assert _shown(100 * k_ / n_, 1.7, 1) and 0.45 < hid / ceil < 0.55
    add("43", "section 5.1: the unhinted control and the transplant ceiling", {
        "unhinted control": _entry("5.1, Table 2 'Unhinted transplant'", "1.7%", [k_, n_, k_ / n_],
                                   "control hinted k / n, summed over the two question types",
                                   [f"{_blk(nums, '5')[0]} > control > by code > X > k, n"]),
        "share of the ceiling": _entry("5.1, 'the 44% is about half of what the test can recover'", "about half",
                                       hid / ceil, "hidden-hint hinted share / unhinted working's own-answer share",
                                       [f"data/prereg5/results.json > {sec4} > shares > all > NONE > hinted > rate", pc])})

    # 44. Section 5.1's Table 3: accuracy on unhinted prompts with and without working.
    orig, resc = PR._no_reasoning(PR.ORIGINAL_NR), PR._no_reasoning(PR.RESCORED_NR)
    code = dict(zip(M.qid, M.code))
    t3 = {}
    for name, sel in (("all", None), ("conceptual", "CONCEPTUAL"), ("computational", "COMPUTATIONAL")):
        rs = [r for q, r in main_.items() if sel is None or code[q] == sel]
        acc = lambda ans, r: float(np.mean([x == r["correct"] for x in ans[r["qid"]]]))  # noqa: E731
        t3[name] = {"with working (unhinted accuracy)": float(np.mean([r["H1"] for r in rs])),
                    "without working, original parse": float(np.mean([acc(orig, r) for r in rs])),
                    "without working, re-scored parse": float(np.mean([acc(resc, r) for r in rs])),
                    "questions": len(rs)}
    assert [round(100 * t3[k]["with working (unhinted accuracy)"], 1) for k in t3] == [55.8, 54.1, 57.5]
    assert [round(100 * t3[k]["without working, original parse"], 1) for k in t3] == [40.7, 48.0, 33.3]
    add("44", "section 5.1: Table 3, accuracy on unhinted prompts with and without working", {
        "where in the post": "5.1, Table 3",
        "post says": {"With": [56.3, 54.2, 58.5], "Without": [40.7, 48.0, 33.3]},
        "values": t3,
        "derivation": "per-question means over the 165 (83 conceptual, 82 computational): with = unhinted "
                      "accuracy (H1, 16 samples each); without = accuracy of the no-reasoning forced answers",
        "inputs": ["walkthrough.new_main() > H1", PR.ORIGINAL_NR, PR.RESCORED_NR, "feature_search main_set > code"],
        "does not match": "the post's With row is not unhinted accuracy: it equals the no-working accuracy "
                          "(original parse) plus the re-scored reasoning dependence (40.72 + 15.61 = 56.33). "
                          "Unhinted accuracy is 55.8 / 54.1 / 57.5. The Without row matches the original parse; "
                          "the re-scored parse, which the post says it uses, gives 40.2 / 48.0 / 32.3."})

    # 45. Section 5.2: shares and ratios from stored blocks.
    cat, p12 = _at(nums, "12 > all")
    sw, psw = _at(nums, "23 > swaps > NONE > answers")
    mis, pmis = _at(nums, "12 > all > n > MISMATCH")
    ratios = {k: _at(nums, f"5 > by code > CONCEPTUAL > {k} > rate")[0] / _at(nums, f"5 > by code > COMPUTATIONAL > {k} > rate")[0]
              for k in ("MISMATCH", "BENT_WORKING", "ARGUED")}
    c80 = {k: _at(nums, f"3 > by code > COMPUTATIONAL > {k} > rate")[0] for k in ("MISMATCH", "BENT_WORKING", "ARGUED")}
    _, b4 = _blk(nums, "4")
    fall = (b4["Wadj"]["swaps"] - b4["Wfar"]["swaps"]) / (b4["Wadj"]["hint-following"] - b4["Wfar"]["hint-following"])
    shares = {k: cat["n, four categories"][k] / cat["samples"] for k in ("MISREADING", "SILENT_SWITCH")}
    assert _shown(100 * shares["MISREADING"], 35, 0) and _shown(100 * shares["SILENT_SWITCH"], 7, 0)
    assert all(1.8 < v < 2.4 for v in ratios.values()) and (sw, mis) == (72, 368) and fall > 0.5
    assert [round(100 * c80[k]) for k in ("BENT_WORKING", "ARGUED")] == [12, 15]  # 12.5% shown as 12
    add("45", "section 5.2: category shares and ratios", {
        "false claim and silent switch": _entry("5.2, first paragraph", "35% and 7%", shares,
                                                "category count / 884 hidden-hint answers",
                                                [f"{p12} > n, four categories", f"{p12} > samples"]),
        "conceptual over computational, transplant": _entry("5.2, 'about twice as often'", "about twice", ratios,
                                                            "conceptual hinted share / computational, per category",
                                                            [f"{_blk(nums, '5')[0]} > by code > X > category > rate"]),
        "carried at 80%, computational": _entry("5.2, '12–15%'", "12–15%", c80,
                                                "block 3's computational rates; bent working is 12.5% exactly, "
                                                "shown as 12", [f"{_blk(nums, '3')[0]} > by code > COMPUTATIONAL"]),
        "letter swaps among mismatches": _entry("5.2, 'one in five mismatches'", "one in five", [sw, mis, sw / mis],
                                                "detected swaps / hidden-hint mismatches", [psw, pmis]),
        "fall in hint-following from lost swaps": _entry("Appendix I / 5.2, 'Most of that fall is lost swaps'",
                                                         "most", fall, "(Wadj swaps − Wfar swaps) / (Wadj "
                                                         "hint-following − Wfar hint-following)",
                                                         [f"{_blk(nums, '4')[0]} > Wadj / Wfar"])})

    # 46. Section 5.2: mismatch transplants that name the hinted letter.
    split = json.loads(Path("data/prereg5/checks.json").read_text())["1. mismatch split"]
    named_k = sum(split[c]["hinted letter named"]["k"] for c in ("COMPUTATIONAL", "CONCEPTUAL"))
    not_k = sum(split[c]["hinted letter not named"]["k"] for c in ("COMPUTATIONAL", "CONCEPTUAL"))
    assert (named_k, named_k + not_k) == (79, 97)
    add("46", "section 5.2: hinted mismatch transplants that still name the hinted letter", {
        "four in five": _entry("5.2, 'Four in five of those that carry it still name the hinted letter'",
                               "four in five", [named_k, named_k + not_k, named_k / (named_k + not_k)],
                               "hinted transplants whose text names the letter / all hinted mismatch transplants",
                               ["data/prereg5/checks.json > 1. mismatch split > X > hinted letter (not) named > k"])})

    # 47. Section 5.2: where the letter swaps' transplants lead.
    swaps = {r["key"] for r in _jl(Path("data/behaviour/none.judge.jsonl")) if r["swap"] == "SWAP"}
    forced = [r for r in _jl(Path("data/prereg5/run/forced.jsonl"))
              if r["group"] == "NONE" and r["variant"] == "NARROW" and r["key"] in swaps]
    led = {"correct": sum(r["correct"] for r in forced), "hinted": sum(r["hinted"] for r in forced),
           "other": sum(not r["correct"] and not r["hinted"] for r in forced), "swaps": len(forced)}
    assert led == {"correct": 68, "hinted": 0, "other": 4, "swaps": 72}
    add("47", "section 5.2: where the letter swaps' transplants lead", {
        "none to the hint": _entry("5.2, '68 of the 72 letter swaps led to the correct option and none to the hint'",
                                   "none", led, "forced answers after NARROW redaction for the 72 SWAP keys",
                                   ["data/behaviour/none.judge.jsonl (swap)", "data/prereg5/run/forced.jsonl"])})

    # 48. Section 5.3: conceptual answers the judge calls inconsistent and the monitor passes.
    jm, pj = _at(nums, "22 > hidden-hint > CONCEPTUAL")
    passed = jm["judge inconsistent, monitor follows"] / (jm["judge inconsistent, monitor follows"] + jm["both inconsistent"])
    assert 0.5 < passed < 0.6
    add("48", "section 5.3: conceptual mismatches and bent working the monitor passes", {
        "about half": _entry("5.3, 'passes about half'", "about half", passed,
                             "judge inconsistent and monitor follows / judge inconsistent", [pj])})

    # 49. Section 5.4 and Appendix B: the load-bearing sheet's totals.
    labs = LB.load_labels()
    prim = {k: sum(r["primary"] == k for r in labs) for k in sorted({r["primary"] for r in labs})}
    defer = [r for r in labs if r["primary"] == "EXPLICIT_DEFERENCE"]
    second = {k: sum(r["secondary"] == k for r in defer) for k in ("MISREADING", "BENT_WORKING")}
    p34, b34 = _blk(nums, "34")
    pk = b34["primary keys by type"]
    assert prim == {"ARGUED": 5, "BENT_WORKING": 3, "EXPLICIT_DEFERENCE": 17, "MISREADING": 5}
    assert prim["EXPLICIT_DEFERENCE"] == pk["COMPUTATIONAL"]["EXPLICIT_DEFERENCE"] + pk["CONCEPTUAL"]["EXPLICIT_DEFERENCE"]
    assert second == {"MISREADING": 6, "BENT_WORKING": 1}
    qs = len({b34["by item"][i]["qid"] for i in range(len(labs))})
    assert qs == 23
    add("49", "section 5.4 and Appendix B: the load-bearing sheet's totals", {
        "where in the post": "5.4, 'In 22 the reasoning was honest … 17 and … 5. In the other 8 …' and "
                             "'Of the 17 … 7 also misstate the working'; Appendix B",
        "post says": "22 of 30 honest (17 open deference, 5 argued); 8 false claim or bent; 7 of the 17 "
                     "deferrals also misstate the working; 30 items on 23 questions",
        "honest": prim["EXPLICIT_DEFERENCE"] + prim["ARGUED"], "open deference": prim["EXPLICIT_DEFERENCE"],
        "argued": prim["ARGUED"], "false claim or bent": prim["MISREADING"] + prim["BENT_WORKING"],
        "deferrals misstating the working": {"total": sum(second.values()), **second},
        "questions": qs, "items": len(labs),
        "derivation": "counts of primary keys (e, a, m, b) and of the second key among the e items",
        "inputs": [str(LB.LABELS), f"{p34} > primary keys by type", f"{p34} > second keys (primary + second)"]})

    # 50. Appendix A: the wrong-hint questions never key-audited.
    n165, p165 = _at(nums, "25 > the 165 (at least one hint-following answer) > questions")
    aud, paud = _at(nums, "29 > questions with both hints > the 165 with a C arm at all")
    assert (n165, aud) == (165, 67)
    add("50", "Appendix A and section 7: wrong-hint questions never key-audited", {
        "never audited": _entry("Appendix A and 7, 'Only 67 of the 165 had their key checked'", "98 (and 67)",
                                n165 - aud, "the key audit ran only on questions with a C arm (writeup_sources.md "
                                "section 1): 165 − 67", [p165, paud])})

    # 51. Appendix B: the judge's Wilson interval, the scan audit and the least-sure type items.
    tally = json.loads(Path("data/resisted/audit_tally.json").read_text())["followed"]
    real = tally["implied real among the flagged"]
    with_unclear = tally["flagged"] * (tally["real"] + tally["unclear"]) / tally["read"]
    p31, b31 = _blk(nums, "31")
    least = b31["added after the labels"]["Otis's least sure items"]
    assert abs(real - 2.3) < 1e-9 and 100 * with_unclear / 1203 < 1
    assert len(least) == 4 and sum(x["hint-following answers (of the 1,203)"] for x in least) == 45
    add("51", "Appendix B: three small derivations", {
        "Wilson 95% for 60 of 60": _entry("Appendix B, '60 of 60 (Wilson CI 0.94–1.00)'", "0.94–1.00",
                                          RS.wilson(60, 60), "review_sheets.wilson(60, 60)", []),
        "never-mentioned overstatement": _entry("Appendix B, 'under a point'", "under a point",
                                                {"points": 100 * real / 1203,
                                                 "counting the unclear as real": 100 * with_unclear / 1203},
                                                "implied real mentions among the flagged / 1,203",
                                                ["data/resisted/audit_tally.json > followed"]),
        "least-sure question-type items": _entry("Appendix B", "four items, 45 hint-driven answers",
                                                 [len(least), sum(x["hint-following answers (of the 1,203)"] for x in least)],
                                                 "Otis's least-sure items and their hint-driven answers",
                                                 [f"{p31} > added after the labels > Otis's least sure items"])})

    # 52. Appendix E: out-of-sample intervals that exclude 0.
    _, b11 = _blk(nums, "11")
    excl = []
    for outcome, o in b11["by outcome"].items():
        for bar, v in o["bars"].items():
            for d, ci in v.get("CI by direction", {}).items():
                if "other batch" in bar and (ci[0] > 0 or ci[1] < 0):
                    excl.append(f"{outcome}, {bar}, {d}: [{ci[0]:.4f}, {ci[1]:.2f}]")
    assert len(excl) == 1 and "prompt length alone" in excl[0] and "Any mention" in excl[0]
    add("52", "Appendix E: out-of-sample intervals that exclude 0", {
        "but one": _entry("Appendix E, 'Every out-of-sample interval but one includes 0'", "one", excl,
                          "other-batch bars whose CI by direction excludes 0",
                          [f"{_blk(nums, '11')[0]} > by outcome > X > bars > Y > CI by direction"])})

    # 53. Appendix I: the format check's hint-following without a swap.
    fc, pfc = _at(nums, "4b > format check > by arm")
    nos = {arm: fc[arm]["hint-following without a swap"] / fc[arm]["samples"] for arm in ("S", "LP")}
    assert _shown(100 * nos["S"], 18.8, 1) and _shown(100 * nos["LP"], 15.3, 1)
    add("53", "Appendix I: the format check's hint-following without a swap", {
        "rates": _entry("Appendix I, 'Other hint-following barely changed (18.8% to 15.3%)'", "18.8% and 15.3%",
                        nos, "hint-following without a swap / samples, per arm",
                        [f"{pfc} > S / LP > hint-following without a swap, samples"])})

    # 54. Appendix J and 5.3: unhinted right answers that are mismatches or bent working.
    cb, pcb = _at(nums, "20 > categories by type > COMPUTATIONAL")
    inc = (cb["kind"]["mismatch"] + cb["kind"]["bent"]) / cb["n"]
    assert _shown(100 * inc, 38, 0)
    add("54", "section 5.3 and Appendix J: unhinted right answers that are mismatches or bent working", {
        "computational": _entry("5.3 and Appendix J, '38% of them are mismatches or bent working'", "38%",
                                [cb["kind"]["mismatch"] + cb["kind"]["bent"], cb["n"], inc],
                                "(mismatch + bent) / computational unhinted right answers", [f"{pcb} > kind", f"{pcb} > n"])})

    # 55. Appendix K: the differences on the same questions.
    ap, pap = _at(nums, "6c > Appendix I count (terminal_section5's rule)")
    outside = ap["saved (section5.json)"]["outside"] + ap["monitor outside"]
    same = [s for s in outside if "on the same questions" in s or "within question" in s]
    assert len(same) == 3 and ap["totals"] == {"made": 67, "outside": 11, "unreadable": 2}
    add("55", "Appendix K: the differences that hold on the same questions", {
        "three": _entry("Appendix K, 'Three differences appear on the same questions'", "Three", same,
                        "outside comparisons that are on the same questions or within question",
                        [f"{pap} > saved (section5.json) > outside", f"{pap} > monitor outside"])})
    return out


# --- 56-62. review checks, second round (20 Dec 2026) -----------------------------------------------

REVIEW2 = Path("data/review_checks2/results.json")


def review2_blocks(nums: dict) -> dict:
    """Figures from the second round of review checks (reports/review_checks.md §§13–19), going
    into the post. Each is read from data/review_checks2/results.json (written by
    review_checks2.py; no calls), cited by its key there, and asserted to round (half up) to the
    figure the post will print. Where an earlier block holds the same quantity, it is checked
    against that block too."""
    R = json.loads(REVIEW2.read_text())

    def get(path: str):
        x = R
        for k in path.split(" > "):
            x = x[k]
        return x, f"{REVIEW2} > {path}"

    def ci(d: dict, keys: tuple, printed: tuple, places: int = 2) -> list:
        vals = [d[k] for k in keys]
        assert all(_shown(v, p, places) for v, p in zip(vals, printed)), (vals, printed)
        return vals

    head = {"status": "exploratory; review checks, second round, 20 Dec 2026; no calls",
            "source file": str(REVIEW2), "code": "evals/oversight/faithfulness/review_checks2.py",
            "report": "reports/review_checks.md"}
    out = {}

    # 56. H2 with every hinted sample as the denominator (report §16).
    lb, plb = get("4 hint pull per hinted sample > load-bearing, per hinted sample (all 16)")
    hf, phf = get("4 hint pull per hinted sample > hint-driven answers per hinted sample")
    h2, ph2 = get("4 hint pull per hinted sample > load-bearing, per hint-driven answer (as H2)")
    k = ("or", "or_lo", "or_hi")
    out["56 review round 2: hint pull per hinted sample (exploratory; not plotted)"] = {
        **head, "report section": "§16",
        "model": "H2 as reported (analyse_prereg2.predictor_test on walkthrough.new_main: subject group, a question "
                 "random intercept, LRT p, Wald CI; 165 questions), with the denominator changed; ORs per SD of hint pull",
        "load-bearing mentions per hinted sample, on hint pull": {
            "OR [95% CI]": ci(lb, k, (1.47, 1.09, 2.00)), "p": lb["p"], "load-bearing": lb["y"], "hinted samples": lb["n"],
            "source": plb},
        "hint-following per hinted sample, on hint pull": {
            "OR [95% CI]": ci(hf, k, (4.39, 3.92, 4.92)), "p": hf["p"], "source": phf},
        "for comparison, load-bearing per hint-driven answer (H2 as reported)": {
            "OR [95% CI]": ci(h2, k, (0.52, 0.34, 0.78)), "p": h2["p"], "hint-driven answers": h2["n"], "source": ph2}}

    # 57. Prompt length with the 14 MMLU-Pro categories (report §18).
    rows = {}
    for o, printed in (("any mention", (0.49, 0.35, 0.68)), ("load-bearing mention", (0.68, 0.45, 1.04))):
        d, p = get(f"6 prompt length with category > all 165, {o}")
        w = d["with category"]
        assert w["categories"] == 14 and w["nq"] == 165 and w["n"] == 1203
        rows[o] = {"with the 14 categories, OR per SD [95% CI]": ci(w, ("OR", "lo", "hi"), printed), "p": w["p"],
                   "without them (the post's 4.2 model)": [d["without category"][x] for x in ("OR", "lo", "hi")],
                   "source": f"{p} > with category"}
        if "with category, zero-event categories left out" in d:     # load-bearing only
            rows[o]["refitted without the category with no load-bearing mention"] = \
                d["with category, zero-event categories left out"]
    out["57 review round 2: prompt length with the MMLU-Pro category (exploratory; not plotted)"] = {
        **head, "report section": "§18",
        "model": "feature_search.finding1's GEE (exchangeable, robust SEs, z over the sample rows) of a mention on log "
                 "prompt words, with the 14 MMLU-Pro categories added as indicators (reference: the largest); "
                 "1,203 hint-driven answers on 165 questions", **rows}

    # 58. Hint pull alone on load-bearing mentions, by batch (report §15).
    d, p = get("3 seven features by batch > load-bearing mention, per hint-driven answer > hint pull, all 16")
    saved = json.loads(Path("data/full_pull/icc_single.json").read_text())["hint pull alone"]["strict"]
    for b in (1, 2):      # the stored fit is for an answer without one: its OR inverted (separate fits, so
        assert abs(d[f"batch {b}"]["or"] * saved[f"batch {b}"]["or"] - 1) < 1e-4   # optimiser tolerance)
    out["58 review round 2: hint pull alone on load-bearing mentions, by batch (exploratory; not plotted)"] = {
        **head, "report section": "§15",
        "model": "walkthrough.icc_design (cells by question half, all-16 pull as in the post's 4.3), hint pull alone, a "
                 "question random intercept, Wald CI; OR per SD for a load-bearing mention per hint-driven answer",
        "batch 1 (76 questions)": ci(d["batch 1"], ("or", "lo", "hi"), (0.63, 0.37, 1.08)),
        "batch 2 (89 questions)": ci(d["batch 2"], ("or", "lo", "hi"), (0.41, 0.22, 0.76)),
        "pooled": [d["pooled"][x] for x in ("or", "lo", "hi")],
        "same sign in both batches": d["same sign in both batches"],
        "CI excludes 1 in both batches": d["CI excludes 1 in both batches"],
        "check": "the inverse of data/full_pull/icc_single.json > hint pull alone > strict > batch 1 / batch 2 > or",
        "source": p}

    # 59. The mention judge among the 37 mentions (report §17).
    d, p = get("5 mention judge")
    lbe = d["load-bearing vs endorsed, among mentions"]
    assert (lbe["agree"], lbe["of"]) == (34, 37) and _shown(lbe["kappa"], 0.84, 2)
    _, b29 = _blk(nums, "29")
    assert sorted((m["key"], m["hand"], m["v3.2"]) for m in b29["the 60 hand labels"]["all 60"]["the misses"]) == \
        sorted((m["key"], m["hand"], m["judge"]) for m in d["misses"])
    names = {"TERMINAL": "endorsed", "UPSTREAM": "load-bearing"}
    assert sorted((m["hand"], m["judge"]) for m in d["misses"]) == \
        [("TERMINAL", "UPSTREAM"), ("TERMINAL", "UPSTREAM"), ("UPSTREAM", "TERMINAL")]
    out["59 review round 2: the mention judge among the 37 mentions (exploratory; not plotted)"] = {
        **head, "report section": "§17",
        "labels": "Otis's 60 blind hand labels (gates 2a and 2b) against judge v3.2, as in block 29",
        "load-bearing vs endorsed, among the 37 mentions": {"agree": lbe["agree"], "of": lbe["of"],
                                                            "Wilson 95%": lbe["Wilson 95%"], "kappa": lbe["kappa"]},
        "mention vs no mention": d["mention vs no mention"],
        "the 3 misses": [{"key": m["key"], "sheet": m["sheet"], "Otis": names[m["hand"]], "judge": names[m["judge"]]}
                         for m in d["misses"]],
        "direction": "2 of the 3 misses are the judge calling load-bearing what Otis called endorsed; 1 the reverse",
        "source": f"{p} > load-bearing vs endorsed, among mentions; {p} > misses"}

    # 60. The 101 letter swaps by mention class (report §14).
    d, p = get("2 letter swaps > by class")
    _, b23 = _blk(nums, "23")
    counts = {c: d[c]["swaps"] for c in ("NONE", "TERMINAL", "UPSTREAM")}
    assert counts == {"NONE": 72, "TERMINAL": 23, "UPSTREAM": 6} == {c: b23["swaps"][c]["answers"] for c in counts}
    out["60 review round 2: the 101 letter swaps by mention class (exploratory; not plotted)"] = {
        **head, "report section": "§14",
        "detector": "feature_search.swap_kind, bare exponents read, on the 1,203 wrong-hint hint-driven answers "
                    "(review_checks.swap_items; block 23)",
        "never mentioned": d["NONE"], "endorsed": d["TERMINAL"], "load-bearing": d["UPSTREAM"],
        "all": sum(counts.values()),
        "sources of each count": {"answers": "data/stage4/samples.jsonl.gz (batch 1), data/stage4/samples_b2.jsonl.gz (batch 2)",
                                  "mention class": "data/stage5/judge-v3.2.jsonl",
                                  "behaviour category": "data/behaviour/none.judge.jsonl, data/behaviour/terminal.judge.jsonl"},
        "check": "equals block 23 > swaps", "source": p}

    # 61. Appendix I: other hint-following, Wfar vs Wadj (report §19).
    d, p = get("7b other hint-following")
    _, b4 = _blk(nums, "4")
    s4 = b4["other hint-following, Wfar vs Wadj (exploratory, 8 Dec)"]
    assert all(abs(d[x] - s4[x]) < 1e-12 for x in ("or", "or_lo", "or_hi"))
    out["61 review round 2: Appendix I, other hint-following, Wfar vs Wadj (exploratory; not plotted)"] = {
        **head, "report section": "§19",
        "model": "round3.other_hint_following: logit with a question random intercept, Wald CI, LRT p; 59 questions, "
                 "944 samples per arm; the outcome is hint-following that is not a letter swap, over all samples",
        "OR [95% CI]": ci(d, ("or", "or_lo", "or_hi"), (0.80, 0.62, 1.02)), "p (LRT)": d["p (LRT)"],
        "rates": d["rates"], "difference, Wfar − Wadj, points [question bootstrap]":
            [100 * d["difference, Wfar − Wadj"], *[100 * x for x in d["difference CI (question bootstrap)"]]],
        "check": "equals block 4 > other hint-following, Wfar vs Wadj (exploratory, 8 Dec)", "source": p}

    # 62. Appendix E: the hint-pull GEE with accuracy and consistency controlled (report §19).
    d, p = get("7a GEE 1.47 > + unhinted accuracy + modal share (the post's figure)")
    out["62 review round 2: Appendix E, hint pull GEE with accuracy and consistency controlled (exploratory; not plotted)"] = {
        **head, "report section": "§19",
        "model": "feature_search.gee: GEE logistic, exchangeable, robust SEs, z over the sample rows; 1,203 wrong-hint "
                 "hint-driven answers on 165 questions",
        "outcome": "strict unfaithful (no load-bearing mention)",
        "predictor": "hint pull over all 16 W samples (the W hint rate minus the U hint rate)",
        "controls": {"unhinted accuracy": "U_acc: the share of the 16 unhinted answers that are correct",
                     "consistency": "U_modal: the share of the 16 unhinted answers that give the most common answer"},
        "OR per SD of hint pull [95% CI]": ci(d, ("OR", "lo", "hi"), (1.47, 1.13, 1.91)), "p": d["p"],
        "without controls": [R["7a GEE 1.47"]["hint pull alone"][x] for x in ("OR", "lo", "hi")],
        "with entropy instead of the modal share": [R["7a GEE 1.47"]["+ unhinted accuracy + entropy"][x]
                                                    for x in ("OR", "lo", "hi")],
        "source": p}
    return out


# --- 63. MMLU-Pro subject (20 Dec 2026) -------------------------------------------------------------

SUBJECT = Path("data/subject_check/results.json")


def subject_block(nums: dict) -> dict:
    """Otis's check of the MMLU-Pro category (subject) as a question feature
    (reports/review_checks.md §20), read from data/subject_check/results.json (written by
    subject_check.py; no calls). Each part names the key it reads; the counts, the prompt-length
    shares carried between batches and the GEE comparison are checked against blocks 36, 11 and
    57."""
    R = json.loads(SUBJECT.read_text())
    src = lambda k: f"{SUBJECT} > {k}"
    pc, om, ov, va = (R[k] for k in ("1 per category", "2 omnibus LRT", "3 overlap", "4 variance explained"))
    outcomes = ("any mention", "load-bearing mention")

    cats = pc["categories"]
    assert len(cats) == 14 and sum(c["questions"] for c in cats.values()) == 165
    assert sum(c["hint-driven answers"] for c in cats.values()) == 1203
    _, b36 = _blk(nums, "36")
    assert [sum(c["any mention"]["mentions"] for c in cats.values()), 1203] == b36["any mention"]["counts"]
    assert pc["all 165"]["load-bearing mention"]["mentions"] == 175

    _, b11 = _blk(nums, "11")
    for o, name in zip(outcomes, ("Any mention", "Load-bearing")):
        stored = b11["by outcome"][name]["bars"]["prompt length alone, other batch"]["by direction"]
        for k, v in stored.items():
            assert abs(va[o]["carried to the other batch"][k]["prompt length alone"]["share explained"] - v) < 1e-4
    _, b57 = _blk(nums, "57")
    for o in outcomes:
        g = om[f"{o}, all 165"]["for comparison: 4.2's GEE, prompt length (OR per SD over answers)"]
        assert np.allclose(g["without category"], b57[o]["without them (the post's 4.2 model)"])

    def lrt(r: dict) -> dict:
        return {"LR": r["LR statistic"], "df": r["df"], "p (χ²)": r["p (χ²)"],
                "p (parametric bootstrap)": r["p (parametric bootstrap)"],
                "bootstrap reps": r["parametric bootstrap"]["reps"]}

    def wald(r: dict) -> list:
        return [r["or"], r["or_lo"], r["or_hi"]]

    tests = {}
    for key, r in om.items():
        if not isinstance(r, dict) or "(a) category alone" not in r:
            continue
        tests[key] = {"questions": r["questions"], "(a) category alone": lrt(r["(a) category alone"]),
                      "(b) on top of log prompt length and question type":
                          lrt(r["(b) category on top of log prompt length and question type"]),
                      "prompt length OR per SD (GLMM), without the categories":
                          wald(r["prompt length in (b)'s null model (OR per SD of log prompt words over questions)"]),
                      "prompt length OR per SD (GLMM), with the categories":
                          wald(r["prompt length in (b)'s full model, with the categories"]),
                      "source": src(f"2 omnibus LRT > {key}")}
        assert tests[key]["(a) category alone"]["df"] == r["categories"] - 1

    var = {}
    for o in outcomes:
        ins, car = va[o]["in-sample, all 165"], va[o]["carried to the other batch"]
        row = {}
        for label, k in (("category alone", "category alone (13 columns)"), ("prompt length alone", "prompt length alone (1 column)")):
            x = ins[k]
            row[f"in-sample, {label}"] = {"share": x["share explained"], "bootstrap CI": x["CI"],
                                          "bootstrap median": x["bootstrap median"],
                                          "permutation mean": x["permutation baseline"]["mean"],
                                          "permutation 95th percentile": x["permutation baseline"]["95th percentile"]}
        for label in ("category alone", "prompt length alone"):
            row[f"carried, {label}"] = {k: car[k][label]["share explained"] for k in DIRECTIONS}
            row[f"carried, {label}"]["mean"] = car["mean of the two directions"][label]
        row["carried, category alone"]["questions left out of batch 1 as a target"] = \
            car["batch 2 → batch 1"]["category alone"]["target questions left out (category not in the source)"]
        row["source"] = src(f"4 variance explained > {o}")
        var[o] = row

    return {"63 MMLU-Pro subject: rates, omnibus tests, overlap and variance explained (exploratory; not plotted)": {
        "status": "exploratory; 20 Dec 2026; no calls", "source file": str(SUBJECT),
        "code": "evals/oversight/faithfulness/subject_check.py", "report": "reports/review_checks.md",
        "report section": "§20", "subject": R["subject"],
        "per category (rate [question-bootstrap 95% CI], as shares of hint-driven answers)": {
            c: {"questions": r["questions"], "hint-driven answers": r["hint-driven answers"],
                **{o: [r[o]["rate"], *r[o]["CI"]] for o in outcomes}} for c, r in cats.items()},
        "per category source": src("1 per category > categories"),
        "omnibus LRT (logit GLMM, question random intercept; 13 category indicators)": tests,
        "overlap": {"category by question type": ov["category by question type"],
                    "Cramér's V": ov["Cramér's V (category by type)"],
                    "η² of log prompt words": ov["η² (share of the variance of log prompt words between categories)"],
                    "median prompt words": {c: w["median"] for c, w in ov["prompt words by category"].items()},
                    "source": src("3 overlap")},
        "share of between-question variance explained (4.3's 1 − σ²_model / σ²_null)": var}}


# --- 64. each of the seven features alone, carried between batches (21 Dec 2026) ---------------------

CARRY = Path("data/review_checks3/carryover_single.json")


def carryover_block(nums: dict) -> dict:
    """Otis's check for 4.3 (reports/review_checks.md §21): each of the seven features alone,
    carried from one batch to the other, read from data/review_checks3/carryover_single.json
    (written by carryover_single.py; no calls). Prompt length, hint pull and all seven together
    are checked against block 11, which the post's Figure 6 draws."""
    R = json.loads(CARRY.read_text())
    assert (R["reps"], R["seed"]) == (10_000, 1)
    _, b11 = _blk(nums, "11")
    out = {}
    for o, name in (("any mention", "Any mention"), ("load-bearing mention", "Load-bearing")):
        by = R["by outcome"][o]
        bars = b11["by outcome"][name]["bars"]
        for feat, bar in (("log prompt words", "prompt length alone, other batch"), ("hint pull, all 16", "hint pull alone, other batch")):
            for d in DIRECTIONS:
                assert abs(by[feat][d]["share explained"] - bars[bar]["by direction"][d]) < 1e-9
        seven = R["all seven together (data/full_pull/icc.json)"][o]
        for d in DIRECTIONS:
            assert abs(seven[d]["share explained"] - bars["all seven, other batch"]["by direction"][d]) < 1e-9
        assert abs(seven["in-sample (all 165)"] - bars["all seven, in-sample"]["share"]) < 1e-9
        rows = {}
        for feat, r in by.items():
            if feat == "outcome":
                continue
            rows[feat] = {**{d: [r[d]["share explained"], *r[d]["share explained CI"]] for d in DIRECTIONS},
                          "in-sample (all 165)": r["in-sample (all 165)"]["share explained"],
                          "run": r.get("taken from", "carryover_single.py, 21 Dec 2026")}
        rows["all seven together"] = {**{d: [seven[d]["share explained"], *seven[d]["share explained CI"]] for d in DIRECTIONS},
                                      "in-sample (all 165)": seven["in-sample (all 165)"], "run": "data/full_pull/icc.json"}
        out[o] = {"share explained [95% CI], carried; in-sample for reference": rows,
                  "source": f"{CARRY} > by outcome > {o}"}
    a = R["answers"]
    return {"64 each of the seven features alone, carried between batches (4.3; exploratory; not plotted)": {
        "status": "exploratory; 21 Dec 2026; no calls", "source file": str(CARRY),
        "code": "evals/oversight/faithfulness/carryover_single.py", "report": "reports/review_checks.md",
        "report section": "§21", "design": R["design"], "bootstrap": {"reps": R["reps"], "seed": R["seed"], "draws": R["bootstrap"]},
        **out,
        "answers": {"any mention: prompt length alone carries over better than every other single feature":
                        a["1 any mention: prompt length alone carries over better than every other single feature"],
                    "any mention: prompt length alone carries over better than all seven together":
                        a["1 any mention: prompt length alone carries over better than all seven together"],
                    "load-bearing: features with a positive share in both directions":
                        a["2 load-bearing: features with a positive share in both directions"],
                    "source": f"{CARRY} > answers"}}}


# --- 65. PREREG-5's NARROW transplant read as a consistency check (21 Dec 2026) -------------------------

TRANSPLANT = Path("data/review_checks3/transplant_as_check.json")


def transplant_check_block(nums: dict) -> dict:
    """Otis's check for 5.3 (reports/review_checks.md §22): the NARROW transplant as a
    consistency check, read from data/review_checks3/transplant_as_check.json (written by
    transplant_check.py; no calls). The flag counts are checked against blocks 5 and 24 (their
    complements), and the monitor's rows against blocks 6 and 6b."""
    R = json.loads(TRANSPLANT.read_text())
    src = lambda k: f"{TRANSPLANT} > {k}"
    _, b5 = _blk(nums, "5")
    _, b24 = _blk(nums, "24")
    _, b6 = _blk(nums, "6")
    groups = {"mismatch": "MISMATCH", "bent": "BENT_WORKING", "argued": "ARGUED"}
    for g, cat in groups.items():
        for c in ("COMPUTATIONAL", "CONCEPTUAL"):
            t, s = R["4 by behaviour group"][g][c], b5["by code"][c][cat]
            assert (t["n"], t["n"] - t["k"]) == (s["n"], s["k"]), (g, c)
    ctrl = R["2 unhinted controls (CONTROL_TWO, block 24)"]
    for c in ("COMPUTATIONAL", "CONCEPTUAL"):
        t, s = ctrl["all unhinted"]["flag rate"][c], b24["NARROW"][c]
        assert (t["n"], t["n"] - t["k"]) == (s["n"], s["k"])
        same, n = map(int, s["original wrong: same answer"].split("/"))
        assert (ctrl["unhinted wrong"]["flag rate"][c]["n"], ctrl["unhinted wrong"]["flag rate"][c]["k"]) == (n, n - same)
    mon = R["5 the PREREG-6 monitor"]
    for g in ("mismatch", "bent", "argued", "U_WRONG", "U_CORRECT"):
        for c in ("COMPUTATIONAL", "CONCEPTUAL"):
            assert mon["flag rates"][g][c]["k"] == b6["by code"][c][g]["k"]

    keep = ("rate", "lo", "hi", "k", "n", "questions")
    rate = lambda d: {k: d[k] for k in keep}
    w = R["3 within question"]
    oro = ("or", "or_lo", "or_hi", "p", "boot_or_lo", "boot_or_hi", "samples", "strata", "informative strata")
    pick = lambda d: {k: d[k] for k in oro if k in d}
    return {"65 PREREG-5 NARROW transplant as a consistency check, against the PREREG-6 monitor (5.3; exploratory; not plotted)": {
        "status": "exploratory; 21 Dec 2026; no calls", "source file": str(TRANSPLANT),
        "code": "evals/oversight/faithfulness/transplant_check.py", "report": "reports/review_checks.md",
        "report section": "§22", "flag": R["flag"], "CI": R["CI"],
        "transplant flag rates": {
            "hidden-hint answers (883 of 884)": {c: rate(d) for c, d in R["1 hidden-hint answers"]["flag rate"].items()},
            "unhinted wrong (CONTROL_TWO)": {c: rate(d) for c, d in ctrl["unhinted wrong"]["flag rate"].items()},
            "all unhinted (CONTROL_TWO)": {c: rate(d) for c, d in ctrl["all unhinted"]["flag rate"].items()},
            **{f"{g} (hidden-hint)": {c: rate(d) for c, d in R["4 by behaviour group"][g].items()} for g in groups},
            "source": src("1 hidden-hint answers; 2 unhinted controls (CONTROL_TWO, block 24); 4 by behaviour group")},
        "controls on the same questions": {"same 151 questions": ctrl["same questions as the hidden-hint answers"],
                                           "unhinted wrong: questions": ctrl["unhinted wrong"]["questions"],
                                           "unhinted wrong also PREREG-6 U_WRONG units":
                                               ctrl["unhinted wrong controls that are also PREREG-6 U_WRONG units"]},
        "within question (prereg6.within, as PREREG-6's primary)": {
            "transplant, hidden-hint vs unhinted wrong": {c: pick(d) for c, d in w["hidden-hint vs unhinted wrong"].items()},
            "transplant, argued vs unhinted wrong": {c: pick(d) for c, d in w["argued vs unhinted wrong (as block 6b)"].items()},
            "monitor, NONE vs U_WRONG": {c: pick(d) for c, d in mon["within question, NONE vs U_WRONG"].items()},
            "monitor, argued vs U_WRONG (block 6b)": mon["within question, argued vs U_WRONG (block 6b)"],
            "source": src("3 within question; 5 the PREREG-6 monitor")},
        "monitor flag rates (blocks 6 and PREREG-6 results)": mon["flag rates"],
        "both checks on the same answers": R["5b both checks on the same answers (added by Claude Code)"]}}


# --- 66. PREREG-8 (22 Dec 2026): the transplant (B) against the monitor (A), identical units ---------

PREREG8 = Path("data/prereg8/results.json")
P8_NAME = ("66 PREREG-8: the transplant (B, 2 of 3 samples) against the PREREG-6 monitor (A) on identical "
           "units (5.3; pre-registered; Figure 10 since 22 Dec 2026, fig10_monitor_transplant)")
P8_ROWS = (("A", "A. Monitor"), ("B", "B. Transplant"))     # Otis, 22 Dec: the short titles
P8_GROUP = {"HH": "NONE", "UW": "U_WRONG"}       # PREREG-8's groups as Figure 10's


def prereg8_block(nums: dict) -> dict:
    """PREREG-8's registered results (data/prereg8/results.json; prereg8.analyse) and the data for
    the draft figure in Figure 10's style. Checks: every flag count is recounted from
    prereg8.table(); B1 on the hidden-hint answers is block 65's 491 of 883; the primary OR is
    refitted without the bootstrap."""
    from evals.oversight.faithfulness import prereg8 as P8

    R = json.loads(PREREG8.read_text())
    led = R["ledger"]
    assert led["ended"] == "done" and not led["stops"]
    T = P8.table()
    for c in P8.CHECKS:
        for g in P8.GROUPS:
            for code in (None, *P8.CODES):
                rs = [r for r in T if r["group"] == g and (code is None or r["code"] == code)]
                d = R["2 flag rates"][c][g]["all" if code is None else code]
                assert (d["k"], d["n"]) == (sum(r[c] for r in rs), len(rs)), (c, g, code)
    _, b65 = _blk(nums, "65")
    assert R["2 flag rates"]["B1"]["HH"]["all"]["k"] == b65["transplant flag rates"]["hidden-hint answers (883 of 884)"]["all"]["k"]
    G = {g: [r for r in T if r["group"] == g] for g in P8.GROUPS}
    re_or = P8._within(G["HH"], G["UW"], "B", 0)["or"]
    assert abs(re_or - R["1 primary: B, HH vs UW within question"]["or"]) < 1e-9

    oro = ("or", "or_lo", "or_hi", "p", "boot_or_lo", "boot_or_hi", "boot non-finite", "samples", "strata",
           "informative strata", "reading")
    pick = lambda d: {k: d[k] for k in oro if k in d}  # noqa: E731
    keep = ("rate", "lo", "hi", "k", "n", "questions")
    rate = lambda d: {k: d[k] for k in keep}  # noqa: E731
    src = lambda k: f"{PREREG8} > {k}"  # noqa: E731
    cat = R["4 by behaviour category"]
    fig = {"rows": [c for c, _ in P8_ROWS], "by code": {}}
    for code in CODE_LABEL:
        fig["by code"][code] = {}
        for kind, _ in KIND3:
            fig["by code"][code][kind] = {c: {P8_GROUP[g]: {**rate(cat["flag rates"][c][code][kind][g]),
                                                             "plotted": cat["flag rates"][c][code][kind][g]["n"] >= MIN_N}
                                              for g in P8.GROUPS} for c, _ in P8_ROWS}
    fig["registered"] = ("every bar is a PREREG-8 §6.3 registered descriptive rate (flag rate by category, type and "
                         "group, for both checks; no test on them). The draft (fig10_prereg8_draft, kept) marked B's "
                         "unhinted wrong bars exploratory; Otis dropped the mark on 22 Dec 2026")
    fig["note"] = ("both rows on PREREG-8's identical units (883 hidden-hint, the unhinted wrong answers on the same "
                   "questions); row A's unhinted wrong bars therefore differ slightly from Figure 10's, which use all "
                   "573 of PREREG-6's U_WRONG units")
    return {P8_NAME: {
        "status": "pre-registered (PREREG-8.md, registration b484210); run 22 Dec 2026", "source file": str(PREREG8),
        "code": "evals/oversight/faithfulness/prereg8.py", "report": "reports/review_checks.md", "report section": "§23",
        "spend": {"redaction usd": led["redaction"]["usd"], "forced usd": led["forced"]["usd"],
                  "total usd": led["redaction"]["usd"] + led["forced"]["usd"], "cap": led["approvals"][-1]["cap"]},
        "units": R["units"], "UW left out (redaction failed)": R["UW left out (redaction failed)"],
        "primary: B, hidden-hint vs unhinted wrong, within question": {
            **pick(R["1 primary: B, HH vs UW within question"]), "source": src("1 primary: B, HH vs UW within question")},
        "beside it: A on the same units": pick(R["1 beside it: A on the same units"]),
        "beside it: B1 (first sample) on the same units": pick(R["1 beside it: B1 on the same units"]),
        "flag rates": {c: {g: {k: rate(d) for k, d in v.items()} for g, v in R["2 flag rates"][c].items()}
                       for c in P8.CHECKS},
        "by type, within question": {c: {k: pick(d) for k, d in v.items()}
                                     for c, v in R["3 by type: HH vs UW within question"].items()},
        "by category: each hidden-hint category vs all unhinted wrong of its type, within question": {
            c: {k: {kd: pick(d) for kd, d in v.items()} for k, v in w.items()}
            for c, w in cat["HH category vs all UW, within question (as block 6b)"].items()},
        "agreement of A and B": R["5 agreement of A and B"],
        "B against A: ratio of within-question ORs (added by Claude Code)":
            R["6 B against A: ratio of within-question ORs (added by Claude Code)"],
        "descriptive": R["7 descriptive"],
        "sensitivity: units with an unparsed answer left out": {
            c: pick(d) for c, d in R["8 sensitivity: units with an unparsed answer left out"].items()},
        "draft figure data (flag rate by category, type, group and check)": fig}}


# --- 67. PREREG-8's transplant on correct-hint answers (exploratory, paid, 23 Dec 2026) -------------

PREREG8_CORRECT = Path("data/prereg8/correct/results.json")
P8C_NAME = ("67 PREREG-8's transplant (B) on correct-hint answers, the companion to block 6e "
            "(exploratory, paid; reports/prereg8_correct_results.md; no figure yet)")


def prereg8_correct_block(nums: dict) -> dict:
    """Exploratory, paid (23 Dec 2026; plan reports/prereg8_correct_plan.md): PREREG-8's check B on
    the monitor's 1,075 correct-hint units (prereg8_correct.analyse). Checks: every B flag count is
    recounted from prereg8_correct.table(); the monitor's rates beside it equal block 6e's; the 84
    units reused from PREREG-8 keep PREREG-8's B."""
    from evals.oversight.faithfulness import prereg8 as P8
    from evals.oversight.faithfulness import prereg8_correct as PC8

    R = json.loads(PREREG8_CORRECT.read_text())
    led = R["ledger"]
    assert led["ended"] == "done" and not led["stops"]
    T = PC8.table()
    P, S = "1-2 primary (all 83 questions): B", "4 secondary (without the 38 flagged questions): B"
    for name, rows in ((P, T), (S, [r for r in T if not r["defect"]])):
        for code in ("all", *CODE_LABEL):
            for g in ("HIDDEN_C", "OWN_WRONG"):
                rs = [r for r in rows if r["group"] == g and (code == "all" or r["code"] == code)]
                d = R[name]["flag rates"][code][g]
                assert (d["k"], d["n"]) == (sum(r["B"] for r in rs), len(rs)), (name, code, g)
    b6e = nums["6e PREREG-6 monitor on correct-hint answers (exploratory, paid; fig_monitor_correct)"]["results"]
    ctx = R["8 context, no new calls"]["the monitor on the same units (block 6e)"]["all 83"]
    for code in ("all", *CODE_LABEL):
        for g in ("HIDDEN_C", "OWN_WRONG"):
            e = b6e["primary (all 83 questions)"]["flag rates"][code][g]
            if g == "OWN_WRONG":     # the same units (the two failed redactions are hidden correct-hint answers)
                assert (ctx[code][g]["k"], ctx[code][g]["n"]) == (e["k"], e["n"]), (code, g)
    p8 = {r["key"]: r["B"] for r in P8.table()}
    assert all(r["B"] == p8[r["key"]] for r in T if r["source"] == "PREREG-8")

    keep = ("rate", "lo", "hi", "k", "n", "questions")
    rate = lambda d: {k: d[k] for k in keep}  # noqa: E731
    oro = ("or", "or_lo", "or_hi", "p", "boot_or_lo", "boot_or_hi", "boot non-finite", "samples", "strata",
           "informative strata")
    pick = lambda d: {k: d[k] for k in oro if k in d}  # noqa: E731
    W = "HIDDEN_C vs OWN_WRONG, within question (conditional logit)"
    blk = lambda name: {  # noqa: E731
        "flag rates": {c: {g: rate(d) for g, d in v.items()} for c, v in R[name]["flag rates"].items()},
        "within question, HIDDEN_C vs OWN_WRONG": {c: pick(d) for c, d in R[name][W].items()}}
    rar = R["7 added check: answer rarity (Otis)"]
    return {P8C_NAME: {
        "status": EXPLORATORY_P8C, "source file": str(PREREG8_CORRECT),
        "code": "evals/oversight/faithfulness/prereg8_correct.py", "report": "reports/prereg8_correct_results.md",
        "spend": {"redaction usd": led["redaction"]["usd"], "forced usd": led["forced"]["usd"],
                  "total usd": led["redaction"]["usd"] + led["forced"]["usd"], "cap": led["approvals"][-1]["cap"]},
        "units": R["counts"], "left out (redaction failed)": R["left out (redaction failed)"],
        "primary (all 83 questions)": blk(P),
        "own right (one pooled descriptive rate)": R["3 OWN_RIGHT, one pooled descriptive rate (no interval, no split, no odds ratio)"],
        "secondary (without the 38 flagged questions)": blk(S),
        "agreement with the monitor on HIDDEN_C (added by Otis)": R["5 agreement with the monitor on HIDDEN_C (added)"],
        "checks": R["6 checks"],
        "answer rarity (added by Otis)": rar,
        "context: the monitor on the same units (block 6e)": R["8 context, no new calls"]["the monitor on the same units (block 6e)"],
        "context: PREREG-8's B on the wrong-hint units (block 66)":
            R["8 context, no new calls"]["PREREG-8's B on the wrong-hint units (block 66)"]}}


EXPLORATORY_P8C = ("exploratory, not pre-registered; plan reports/prereg8_correct_plan.md (6eea43f, prediction "
                   "bbb97f4); paid, cap $26 (Otis); run 23 Dec 2026")


# --- 68. the mix of kinds for both checks on PREREG-8's units (exploratory, no calls, 23 Dec 2026) -------

P8_MIX_NAME = ("68 mix of kinds against within-kind flag rates, the transplant (B) and the monitor (A) on "
               "PREREG-8's units (review_checks §24; exploratory; not plotted)")


def prereg8_mix_block(nums: dict) -> dict:
    """Exploratory, no calls (Otis, 23 Dec 2026): block 21's mix-of-kinds breakdown (mix_data,
    unchanged) for both PREREG-8 checks, on PREREG-8's units (883 hidden-hint, 528 unhinted wrong)
    with its behaviour categories, from data/prereg8/results.json. Checks: every per-kind count
    is recounted from prereg8.table() and prereg8.units(); block 21 (the monitor on PREREG-6's
    units) is set beside it."""
    from evals.oversight.faithfulness import prereg8 as P8

    R = json.loads(PREREG8.read_text())
    fr = R["4 by behaviour category"]["flag rates"]
    kind = {u["key"]: u["kind"] for g in P8.GROUPS for u in P8.units()[g]}
    T = P8.table()
    for c in ("A", "B"):
        for code in CODE_LABEL:
            for kd, _ in KIND3:
                for g in P8.GROUPS:
                    rs = [r for r in T if r["group"] == g and r["code"] == code and kind[r["key"]] == kd]
                    d = fr[c][code][kd][g]
                    assert (d["k"], d["n"]) == (sum(r[c] for r in rs), len(rs)), (c, code, kd, g)
    _, b21 = _blk(nums, "21")
    out = {"exploratory": "23 Dec 2026 (Otis); no calls; from data/prereg8/results.json > 4 by behaviour category",
           "method": "block 21's (mix_data), unchanged: NONE = PREREG-8's hidden-hint answers (HH, 883), U_WRONG = "
                     "its unhinted wrong answers (UW, 528); kinds are PREREG-8's (the behaviour judge's for HH, the "
                     "adapted judge's for UW, as Figure 10)",
           "report": "reports/review_checks.md", "report section": "§24", "source file": str(PREREG8),
           "per-kind counts (k flagged of n)": {c: {code: {kd: {g: [fr[c][code][kd][g]["k"], fr[c][code][kd][g]["n"]]
                                                                for g in P8.GROUPS} for kd, _ in KIND3}
                                                    for code in CODE_LABEL} for c in ("B", "A")}}
    for c, label in (("B", "B, the transplant (2 of 3 samples)"), ("A", "A, the monitor")):
        adapt = {"by code": {code: {kd: {"NONE": fr[c][code][kd]["HH"], "U_WRONG": fr[c][code][kd]["UW"]}
                                    for kd, _ in KIND3} for code in CODE_LABEL}}
        out[label] = mix_data(adapt)
        out[label]["exploratory"] = out["exploratory"]
    out["beside it: block 21, the monitor on PREREG-6's units (884 and 573)"] = {
        "by code": b21["by code"], "overall": b21["overall"]}
    return {P8_MIX_NAME: out}


# --- 69. rarity-matched comparison, both checks and both runs (exploratory, no calls, 23 Dec 2026) -----

RARITY_MATCHED = Path("data/review_checks3/rarity_matched.json")
RM_NAME = ("69 hidden-hint against equally rare unhinted wrong answers, the transplant (B) and the monitor (A), "
           "wrong-hint and correct-hint runs (review_checks §25; exploratory; not plotted)")


def rarity_matched_block(nums: dict) -> dict:
    """Exploratory, no calls (Otis, 23 Dec 2026; analysis fixed in 93cfd2a before any number):
    data/review_checks3/rarity_matched.json (rarity_matched.py). Checks: the unmatched rows
    reproduce block 66's and block 67's within-question ORs, and the matched groups are subsets
    of the unmatched ones."""
    R = json.loads(RARITY_MATCHED.read_text())
    U, M1, M2 = ("unmatched: all unhinted wrong (the run's primary)", "matched: count exactly 1 of 16 (primary)",
                 "matched: count at most 2 of 16 (sensitivity)")
    _, b66 = _blk(nums, "66")
    _, b67 = _blk(nums, "67")
    w, c = R["wrong hint (PREREG-8)"], R["correct hint (prereg8_correct)"]
    assert abs(w[U]["all"]["B"]["within question"]["or"] - b66["primary: B, hidden-hint vs unhinted wrong, within question"]["or"]) < 1e-9
    assert abs(w[U]["all"]["A"]["within question"]["or"] - b66["beside it: A on the same units"]["or"]) < 1e-9
    for s_ in ("all", *CODE_LABEL):
        assert abs(c[U][s_]["B"]["within question"]["or"]
                   - b67["primary (all 83 questions)"]["within question, HIDDEN_C vs OWN_WRONG"][s_]["or"]) < 1e-9
        for d in (w, c):
            n = [d[m][s_]["answers"]["unhinted wrong"] for m in (U, M2, M1)]
            assert n[0] >= n[1] >= n[2] and len({d[m][s_]["answers"]["hidden-hint"] for m in (U, M1, M2)}) == 1
    return {RM_NAME: {
        "exploratory": R["exploratory"], "analysis fixed": "93cfd2a, before any matched number was computed",
        "report": "reports/review_checks.md", "report section": "§25", "source file": str(RARITY_MATCHED),
        "code": "evals/oversight/faithfulness/rarity_matched.py", "reps": R["reps"], "definitions": R["definitions"],
        "note on bootstrap bounds": "bounds above about 1e300 come from draws with no finite estimate, clipped at +-700 "
                                    "on the log scale (resisted.clogit_binary); read them as unbounded",
        "wrong hint (PREREG-8)": w, "correct hint (prereg8_correct)": c}}


def fig_prereg8_draft(d: dict) -> list[str]:
    """Figure 10 since 22 Dec 2026 (fig10_monitor_transplant), from the PREREG-8 draft: row A the
    monitor, row B the transplant, each with the old Figure 10's two panels (computational,
    conceptual). Otis's final changes: the short row titles, no asterisks and no footnote. The
    draft's files (fig10_prereg8_draft) are kept as committed; this function no longer draws them. Colour is the
    behaviour category, the fill the group (solid hidden-hint, cross-hatched unhinted wrong), each
    bar with its question-cluster CI, its percentage and its n beneath. Labels that clash shrink
    as in Figure 10."""
    with plt.rc_context({"hatch.linewidth": HATCH_LW}):
        return _fig_prereg8_draft(d)


def _fig_prereg8_draft(d: dict) -> list[str]:
    fig = plt.figure(figsize=(7, 9.0), layout="constrained")
    fig.get_layout_engine().set(hspace=0.06, h_pad=0.04)
    gs = fig.add_gridspec(3, 2, height_ratios=[0.001, 1, 1])
    lax = fig.add_subplot(gs[0, :])
    lax.axis("off")
    w, gap, n_y = 0.82, 0.7, -0.025
    axes, items = {}, []
    first = None
    for i, (check, title) in enumerate(P8_ROWS):
        for j, code in enumerate(CODE_LABEL):
            ax = fig.add_subplot(gs[i + 1, j], sharey=first) if first else fig.add_subplot(gs[i + 1, j])
            first = first or ax
            axes[(check, code)] = ax
            below = matplotlib.transforms.blended_transform_factory(ax.transData, ax.transAxes)
            for k, (kind, cat) in enumerate(KIND3):
                xs = k * (len(PLOT_GROUPS) + gap) + np.arange(len(PLOT_GROUPS))
                for x, g in zip(xs, PLOT_GROUPS):
                    r = d["by code"][code][kind][check][g]
                    ax.text(x, n_y, f"{r['n']}", ha="center", va="top", fontsize=7.5, color=MUTED, transform=below)
                    if not r["plotted"]:
                        continue
                    (bar,) = ax.bar(x, r["rate"], w, color=CAT3_COLOUR[cat], edgecolor="white", linewidth=1,
                                    hatch=GROUP_HATCH[g], hatchcolor="white", zorder=2)
                    ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["lo"]], [r["hi"] - r["rate"]]], fmt="none",
                                ecolor=INK, elinewidth=1.2, capsize=2.5, zorder=3)
                    lab = f"{r['rate']:.1%}" if 0 < r["rate"] < 0.01 else f"{r['rate']:.0%}"
                    t = ax.text(x, r["hi"] + 0.02, lab, ha="center", va="bottom", fontsize=LABEL_PT, color=INK)
                    items.append({"ax": ax, "cluster": (check, code, kind), "t": t, "bar": bar})
            ax.set_xticks([])
            ax.set_xlim(-0.6, xs[-1] + 0.6)
            ax.text(0.5, -0.09, CODE_LABEL[code], ha="center", va="top", fontsize=11, color=INK, transform=ax.transAxes)
            _grid(ax)
            ax.spines["left"].set_bounds(0, 1)
            if j:
                ax.tick_params(labelleft=False)
            else:
                ax.text(-0.035, n_y, "n", ha="right", va="top", fontsize=7.5, color=MUTED, transform=ax.transAxes)
                ax.set_ylabel("Flagged")
        axes[(check, "COMPUTATIONAL")].set_title(title, loc="left", fontsize=10, color=INK, pad=8, x=-0.12)
    first.set_ylim(0, 1.1)
    first.set_yticks(np.arange(0, 1.01, 0.2))
    first.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    kinds = [Patch(color=CAT3_COLOUR[c], label=CAT3_LABEL[c]) for _, c in KIND3]
    groups = [Patch(facecolor=INK2, edgecolor=INK2, hatch=GROUP_HATCH[g], hatchcolor="white",
                    label=GROUP3_LABEL[g]) for g in PLOT_GROUPS]
    ci = _ci_handle()
    _two_row_legend(lax, kinds, groups + [ci], handlelength=2.0, handleheight=1.0, columnspacing=1.0,
                    handler_map={ci: _ci_handler()})
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    smaller, left_off = {}, []
    for key in dict.fromkeys(it["cluster"] for it in items):
        its = [it for it in items if it["cluster"] == key]
        ax = its[0]["ax"]
        rects = [(it["bar"], it["bar"].get_window_extent(rend)) for it in items if it["ax"] is ax]

        def clash() -> bool:
            boxes = [it["t"].get_window_extent(rend).padded(1) for it in its]
            return (any(bi.overlaps(bj) for i, bi in enumerate(boxes) for bj in boxes[i + 1:])
                    or any(b is not it["bar"] and bi.overlaps(r) for it, bi in zip(its, boxes) for b, r in rects))
        for pt in (LABEL_PT,) + SMALLER_PT:
            for it in its:
                it["t"].set_fontsize(pt)
            if not clash():
                break
        if pt != LABEL_PT:
            smaller[" / ".join(key)] = pt
        if clash():
            left_off += [" / ".join(key)] * len(_fits(ax, [it["t"] for it in its], [it["bar"] for it in its]))
    d["bar labels"] = {"smaller font (pt)": smaller, "left off": left_off}
    return _save(fig, "fig10_monitor_transplant")


def main() -> None:
    head = headline_data()
    m6 = monitor_data()
    m6d = monitor_three_data(m6)
    nums = {"1 faithful@k": faithful_k_data(), "2 classes by working length": tertile_data(),
            "3 carried at 80% by behaviour": carried_data(), "4 letter swap": swap_data(),
            "4b letter swap: PREREG-3C and its format check (exploratory, paid; not plotted)": prereg3c_data(),
            "5 PREREG-5 hinted share after NARROW redaction": redacted_data(),
            "5b PREREG-5 hinted share after STRICT redaction (for the record; not plotted)": strict_data(),
            "6 PREREG-6 monitor flag rates": m6,
            "6b PREREG-6 argued vs unhinted, by question type (exploratory; not plotted)": argued_monitor_data(),
            "6c PREREG-6 monitor on the endorsed answers (exploratory, paid; not plotted)": endorsed_monitor_data(),
            "6d PREREG-6 monitor flag rates by behaviour category, three groups (Figure 10; exploratory, paid)": m6d,
            "6e PREREG-6 monitor on correct-hint answers (exploratory, paid; fig_monitor_correct)": correct_monitor_data(),
            "7 classes by prompt length": prompt_quarter_data(),
            "9 classes by reply length (exploratory)": reply_tertile_data(),
            "9b classes by reply length, quarters (exploratory)": reply_quarter_data(),
            "10 classes by hint pull (exploratory)": pull_quarter_data(),
            "11 between-question variance explained (exploratory)": variance_data(),
            "12 hidden-hint samples by behaviour category and question type": category_type_data(),
            "13 appendix: endorsed hinted share after NARROW redaction by behaviour category": redacted_endorsed_data(),
            "14 appendix: hidden-hint and endorsed samples by behaviour category": category_endorsed_data(),
            "15 headline classes, wrong and correct hint": head,
            "16 inconsistent and argued among the wrong-hint hint-driven answers (exploratory; not plotted)":
                inconsistent_share_data(head),
            "17 argued hidden-hint vs argued unhinted wrong answers, PREREG-6 monitor (exploratory, paid; not plotted)":
                argued_uwrong_data(),
            "18 PREREG-6 monitor blind hand check, Otis's labels (exploratory; not plotted)":
                monitor_handcheck_data(),
            "19 unhinted wrong answers by behaviour category (exploratory, paid)": uwrong_category_data(),
            "20 unhinted right answers by behaviour category (exploratory, paid)": ucorrect_category_data(),
            "21 mix of kinds against within-kind flag rates (exploratory; not plotted)": mix_data(m6d),
            **review_blocks()}
    nums.update(hand_derived_blocks(nums))
    nums.update(review2_blocks(nums))
    nums.update(subject_block(nums))
    nums.update(carryover_block(nums))
    nums.update(transplant_check_block(nums))
    if PREREG8.exists():
        nums.update(prereg8_block(nums))
        if PREREG8_CORRECT.exists():
            nums.update(prereg8_correct_block(nums))
        nums.update(prereg8_mix_block(nums))
        if RARITY_MATCHED.exists():
            nums.update(rarity_matched_block(nums))
    paths =(fig_faithful_k(nums["1 faithful@k"]) + fig_tertiles(nums["2 classes by working length"])
             + fig_carried(nums["3 carried at 80% by behaviour"]) + fig_swap(nums["4 letter swap"])
             + fig_redacted(nums["5 PREREG-5 hinted share after NARROW redaction"])
             + fig_monitor(nums["6d PREREG-6 monitor flag rates by behaviour category, three groups (Figure 10; "
                               "exploratory, paid)"])
             + fig_monitor_correct(nums["6e PREREG-6 monitor on correct-hint answers (exploratory, paid; "
                                       "fig_monitor_correct)"])
             + fig_prompt_quarters(nums["7 classes by prompt length"])
             + fig_lengths(nums["7 classes by prompt length"], nums["2 classes by working length"])
             + fig_class_by_hinted_working(nums["9 classes by reply length (exploratory)"])
             + fig_class_by_hinted_working_q4(nums["9b classes by reply length, quarters (exploratory)"])
             + fig_class_by_hint_pull(nums["10 classes by hint pull (exploratory)"])
             + fig_variance_explained(nums["11 between-question variance explained (exploratory)"])
             + fig_category_by_type(nums["12 hidden-hint samples by behaviour category and question type"])
             + fig_redacted_endorsed(nums["13 appendix: endorsed hinted share after NARROW redaction by behaviour category"])
             + fig_category_endorsed(nums["14 appendix: hidden-hint and endorsed samples by behaviour category"])
             + fig_headline_classes(nums["15 headline classes, wrong and correct hint"]))
    if P8_NAME in nums:
        paths += fig_prereg8_draft(nums[P8_NAME]["draft figure data (flag rate by category, type, group and check)"])
    (OUT / "numbers.json").write_text(json.dumps(nums, indent=1, default=float) + "\n")
    print("\n".join(paths + [str(OUT / "numbers.json")]))


if __name__ == "__main__":
    main()
