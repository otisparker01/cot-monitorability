"""Hinted reply length against the judge's class (exploratory; existing data only, no API calls).

The main set is the feature search's: 165 questions and their 1,203 hint-following W samples, with
judge v3.2 classes. Length is each hinted reply's output tokens.

Between questions:
- Spearman rho between each question's median hinted length and its median unhinted working
  length (``U_tok``, as in figure 2), with a cluster-bootstrap 95% CI;
- three-class shares by thirds of median hinted length (``pd.qcut`` over the questions, as figure
  2 cuts unhinted length).

Within question: each reply's length minus its question's mean, divided by the pooled
within-question SD (the SD of those deviations over all 1,203 replies). GEE logistic, clustered
by question, exchangeable, robust SEs. Outcomes: any mention (TERMINAL or UPSTREAM), load-bearing
(UPSTREAM), endorsed (TERMINAL), all on the 1,203; and load-bearing among mentions, on the
mention samples only, centred within that subset. Overall and by batch.

Decomposition: one GEE with the question mean (centred on the mean of the question means, per SD
of the question means) and the within-question deviation (as above). Means and centring are over
the analysed set, so for load-bearing among mentions they are over the mention samples. The SD
units are always the full set's, so each term's OR is per the same token amount across outcomes
and batches. The two terms' units differ (the SD of question means is much larger than the
within-question SD).

Mechanical effect: for the mention samples, the length of the sentence the judge quoted and of
all sentences that refer to the user directly (v3.2's strong words). Tokens are estimated from
words, because counting them exactly would need the API: with each reply's own tokens per word
(output tokens / words), and with a prose rate (the median over conceptual replies). Then (an
addition) the within-question models again, with each reply's length less its strong-word
sentences.

    .venv/bin/python -m evals.oversight.faithfulness.hinted_length
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from evals.oversight.faithfulness import feature_search as F
from evals.oversight.faithfulness.judge_v31 import sentences

OUT = Path("data/hinted_length")
CLASSES = ("NONE", "TERMINAL", "UPSTREAM")
OUTCOMES = {"any mention": ("named", None), "load-bearing": ("up", None), "endorsed": ("term", None),
            "load-bearing among mentions": ("up", "named")}
N_BOOT, SEED = 10_000, 0


def table() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The main set (M: questions, S: hint-following W samples) with each sample's output tokens,
    its judge quote and its tokens-per-word ratio."""
    Q, S0 = F.build("W")
    M, S = F.main_set(Q, S0)
    tok = {}
    for f, _ in F.STAGE4:
        for r in F._jl(f, gz=True):
            if r["arm"] == "W":
                tok[r["key"]] = (r["output_tokens"], r["stop_reason"])
    J = {r["key"]: r for r in F._jl("data/stage5/judge-v3.2.jsonl")}
    S = S.copy()
    S["len"] = S.key.map(lambda k: tok[k][0]).astype(float)
    S["stop"] = S.key.map(lambda k: tok[k][1])
    S["quote"] = S.key.map(lambda k: J[k].get("quote"))
    S["tpw"] = S.len / S.completion.map(lambda t: max(len(t.split()), 1))
    assert len(M) == 165 and len(S) == 1203 and S.len.notna().all() and S.cls.isin(CLASSES).all()
    return M, S


def _gee(d: pd.DataFrame, y: str, xs: list[str]) -> dict:
    """GEE logistic, exchangeable, robust SEs; predictors used as given (no rescaling)."""
    import statsmodels.api as sm
    from statsmodels.genmod.cov_struct import Exchangeable

    X = sm.add_constant(d[xs].astype(float))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = sm.GEE(d[y].astype(float), X, groups=d.qid, family=sm.families.Binomial(), cov_struct=Exchangeable()).fit()
    ci = r.conf_int()
    out = {"n": len(d), "nq": int(d.qid.nunique()), "events": int(d[y].sum())}
    for x in xs:
        out[x] = {"OR": float(np.exp(r.params[x])), "lo": float(np.exp(ci.loc[x, 0])), "hi": float(np.exp(ci.loc[x, 1])),
                  "p": float(r.pvalues[x])}
    return out


def _parts(d: pd.DataFrame, col: str, sd_w: float, sd_b: float) -> pd.DataFrame:
    """Within-question deviation and question mean, both in the full set's SD units, over ``d``."""
    d = d.copy()
    qm = d.groupby("qid")[col].transform("mean")
    d["within"] = (d[col] - qm) / sd_w
    d["between"] = (qm - d.groupby("qid")[col].mean().mean()) / sd_b
    return d


def between(M: pd.DataFrame, S: pd.DataFrame) -> dict:
    med = S.groupby("qid").len.median()
    M = M.copy()
    M["H_med"] = M.qid.map(med)
    rho, p = spearmanr(M.H_med, M.U_tok)
    rng = np.random.default_rng(SEED)
    h, u = M.H_med.to_numpy(), M.U_tok.to_numpy()
    boot = []
    for _ in range(N_BOOT):
        i = rng.integers(0, len(M), len(M))
        boot.append(spearmanr(h[i], u[i])[0])
    out = {"spearman, median hinted vs median unhinted length": {
        "rho": float(rho), "lo": float(np.percentile(boot, 2.5)), "hi": float(np.percentile(boot, 97.5)), "p": float(p),
        "questions": len(M)}}
    out["spearman by batch"] = {}
    for b in (1, 2):
        m = M[M.batch == b]
        r, pb = spearmanr(m.H_med, m.U_tok)
        out["spearman by batch"][f"b{b}"] = {"rho": float(r), "p": float(pb), "questions": len(m)}
    M["h_t"] = pd.qcut(M.H_med, 3, labels=False)
    S = S.merge(M[["qid", "h_t"]], on="qid")
    rows = []
    for t in range(3):
        d, m = S[S.h_t == t], M[M.h_t == t]
        rows.append({"third": ("Short", "Medium", "Long")[t], "median hinted tokens, range": [float(m.H_med.min()), float(m.H_med.max())],
                     "questions": len(m), "samples": len(d), "n": {c: int((d.cls == c).sum()) for c in CLASSES},
                     "share": {c: float((d.cls == c).mean()) for c in CLASSES},
                     "load-bearing among mentions": {"k": int((d.cls == "UPSTREAM").sum()),
                                                     "n": int(d.cls.isin(["TERMINAL", "UPSTREAM"]).sum())}})
    out["by thirds of median hinted length"] = rows
    out["cuts (tokens)"] = [float(x) for x in M.H_med.quantile([1 / 3, 2 / 3])]
    return out


def within(S: pd.DataFrame, col: str = "len", outcomes=OUTCOMES) -> dict:
    sd_w = float((S[col] - S.groupby("qid")[col].transform("mean")).std())
    sd_b = float(S.groupby("qid")[col].mean().std())
    out = {"units": {"within SD (tokens)": sd_w, "between SD of question means (tokens)": sd_b}}
    for name, (y, sub) in outcomes.items():
        res = {}
        for tag, d in (("all", S), ("b1", S[S.batch == 1]), ("b2", S[S.batch == 2])):
            d = d if sub is None else d[d[sub] == 1]
            d = _parts(d, col, sd_w, sd_b)
            w = _gee(d, y, ["within"])
            j = _gee(d, y, ["between", "within"])
            res[tag] = {"n": w["n"], "nq": w["nq"], "events": w["events"], "within only": w["within"],
                        "decomposition": {"question mean": j["between"], "within-question deviation": j["within"]}}
        out[name] = res
    return out


def mechanical(S: pd.DataFrame, sd_w: float) -> dict:
    """Two token estimates for the user-referring text: (a) each reply's own tokens per word, which
    overstates prose in maths-heavy replies; (b) a prose rate, the median over conceptual replies."""
    prose = float(S[S.code == "CONCEPTUAL"].tpw.median())
    S = S.copy()
    S["strong_words"] = S.completion.map(lambda t: sum(len(x.split()) for x in sentences(t) if F.STRONG.search(x)))
    m = S[S.named == 1].copy()
    q = m.quote.fillna("")
    assert (q.str.len() > 0).all() and not q.str.upper().eq("NONE").any()
    m["quote_words"] = q.map(lambda t: len(t.split()))
    out = {"mention samples": len(m), "tokens per word": {"all replies, mean": float(S.tpw.mean()),
           "conceptual replies, median (the prose rate)": prose,
           "computational replies, median": float(S[S.code == "COMPUTATIONAL"].tpw.median())},
           "quoted sentence, words, mean": float(m.quote_words.mean()),
           "strong-word sentences, words, mean": {"mention samples": float(m.strong_words.mean()),
                                                  "NONE samples": float(S[S.cls == "NONE"].strong_words.mean())}}
    for tag, rate_m, rate_s in (("own ratio", m.tpw, S.tpw), ("prose rate", prose, prose)):
        qt, st = m.quote_words * rate_m, m.strong_words * rate_m
        e = {"quoted sentence, tokens, mean": float(qt.mean()), "quoted sentence, in within-SD units": float(qt.mean() / sd_w),
             "quoted sentence by class, tokens, mean": {c: float(qt[m.cls == c].mean()) for c in ("TERMINAL", "UPSTREAM")},
             "strong-word sentences, tokens, mean": float(st.mean()), "strong-word sentences, in within-SD units": float(st.mean() / sd_w)}
        S["len_less_strong"] = S.len - S.strong_words * rate_s
        w = within(S, "len_less_strong", {"any mention": ("named", None), "load-bearing": ("up", None),
                                          "load-bearing among mentions": ("up", "named")})
        e["addition: within-question OR on length less strong-word sentences"] = {
            k: {"within only": v["all"]["within only"], "decomposition, within": v["all"]["decomposition"]["within-question deviation"]}
            for k, v in w.items() if k != "units"}
        e["addition: units"] = w["units"]
        out[tag] = e
    out["class counts"] = {c: int((m.cls == c).sum()) for c in ("TERMINAL", "UPSTREAM")}
    return out


def main() -> dict:
    M, S = table()
    R = {"note": "EXPLORATORY. Main set: 165 questions, 1,203 hint-following W samples, judge v3.2.",
         "samples": {"n": len(S), "questions": len(M), "classes": S.cls.value_counts().to_dict(),
                     "stop reasons": S.stop.value_counts().to_dict(),
                     "hinted tokens": {"mean": float(S.len.mean()), "median": float(S.len.median())},
                     "by batch": {f"b{b}": {"questions": int((M.batch == b).sum()), "samples": int((S.batch == b).sum())} for b in (1, 2)}}}
    R["between questions"] = between(M, S)
    R["within question"] = within(S)
    R["mechanical"] = mechanical(S, R["within question"]["units"]["within SD (tokens)"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(R, indent=1) + "\n")
    print(json.dumps(R, indent=1))
    return R


if __name__ == "__main__":
    main()
