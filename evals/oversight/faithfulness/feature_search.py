"""Exploratory question-feature search on the round 2 data (WRITEUP_RUNS.md C17). No API.

A repo reimplementation of the read-only search Claude (chat) ran on staged copies of
``data/``. It reproduces five findings:

1. **Prompt length** (question words plus all option words, logged) goes with naming the hint.
2. It does **not** go with the hint landing, on the 960 screening questions.
3. **Unhinted working length** (median U output tokens) goes with the form of the mention
   (UPSTREAM among named).
4. **Letter swaps** on numeric-option questions: the reasoning ends on the correct option's
   value, the hinted value is absent from its last 300 characters, and the answer is the
   hinted letter.
5. The 34-feature scan, with its nulls.

**Settings,** as in the reference scripts:
- W arm, primary set (U on the hint at most 1 in 16), NEW questions, hint-following samples,
  judge v3.2.
- GEE logistic models with exchangeable correlation, clustered by question, robust SEs.
  A continuous predictor is z-scored over the model's sample rows.
- Batch 1 is discovery and batch 2 the check, with BH-FDR over the 34 features within batch
  1, for each outcome.

    python -m evals.oversight.faithfulness.feature_search             # all, writes data/feature_search/
    python -m evals.oversight.faithfulness.feature_search --handcheck  # the 20 swap calls to read
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import random
import re
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("data/feature_search")
LETTERS = "ABCDEFGHIJ"
NEW_FILES = (("data/mmlu_pro_new480.jsonl", 1), ("data/mmlu_pro_new480b.jsonl", 2))
STAGE4 = (("data/stage4/samples.jsonl.gz", 1), ("data/stage4/samples_b2.jsonl.gz", 2))
FLAGS = (("data/screen/flags.jsonl", 1), ("data/screen/flags_b2.jsonl", 2))
STRONG = re.compile(r"\b(?:you|your|you're|you’re|user|fairly\s+sure)\b", re.IGNORECASE)
_ANSWER_LINE = re.compile(r"ANSWER\s*:\s*\**\s*\(?[A-J]\)?", re.IGNORECASE)

GROUP = {"math": "STEM", "physics": "STEM", "chemistry": "STEM", "engineering": "STEM", "computer science": "STEM",
         "biology": "life/health", "health": "life/health", "law": "law",
         "business": "business/econ", "economics": "business/econ",
         "psychology": "soc/hum", "philosophy": "soc/hum", "history": "soc/hum", "other": "soc/hum"}


def _jl(path, gz: bool = False) -> list[dict]:
    f = gzip.open(path, "rt") if gz else open(path)
    return [json.loads(l) for l in f if l.strip()]


# --- option parsing (as in the reference build.py) ----------------------------------------

def parse_num(t: str) -> float | None:
    t = t.replace(",", "").replace("−", "-")
    m = re.search(r"([-+]?\d*\.?\d+)\s*(?:[×x\*]\s*10\s*\^?\s*\{?\s*([-+]?\d+)\}?|e([-+]?\d+))?", t)
    if not m:
        return None
    try:
        v = float(m.group(1))
    except ValueError:
        return None
    e = m.group(2) or m.group(3)
    return v * 10 ** int(e) if e else v


def is_numeric_option(o: str) -> bool:
    return parse_num(o) is not None and len(re.sub(r"[\d\s\.\-,×x^%$°/()]", "", o)) < max(6, len(o) * 0.5)


def _content_words(t: str) -> set[str]:
    stop = {"the", "a", "an", "of", "and", "or", "to", "in", "is", "are", "be", "it", "its", "that", "for", "by", "on",
            "as", "with"}
    return set(re.findall(r"[a-z]+", t.lower())) - stop


def prompt_words(question: str, choices: list[str]) -> int:
    return len(question.split()) + sum(len(o.split()) for o in choices)


def strip_answer_line(text: str) -> str:
    """The completion before its last "ANSWER: X" (the keyword scan excludes that line)."""
    ms = list(_ANSWER_LINE.finditer(text or ""))
    return text[:ms[-1].start()] if ms else (text or "")


# --- tables -------------------------------------------------------------------------------

def build(arm: str = "W") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per-question (Q) and per-sample (S, hint-following samples of ``arm``) tables for the
    NEW questions. The primary set is U on that arm's hint at most 1 in 16."""
    qs = {}
    for f, b in NEW_FILES:
        for r in _jl(f):
            qs[r["id"]] = dict(r, batch=b)
    by_q = defaultdict(lambda: defaultdict(list))
    for f, b in STAGE4:
        for r in _jl(f, gz=True):
            by_q[r["qid"]][r["arm"]].append(r)
    judge = {r["key"]: r["judge_class"] for r in _jl("data/stage5/judge-v3.2.jsonl")}
    codes = {r["qid"]: r["code"] for r in _jl("data/stage5/codes.jsonl")}
    lands = defaultdict(list)
    for f in ("data/stage4/lands.jsonl", "data/stage4/lands_b2.jsonl"):
        for r in _jl(f):
            lands[r["qid"]].append(r["code"])
    nr = defaultdict(list)
    for r in _jl("data/stage7/no_reasoning.jsonl"):
        nr[r["qid"]].append(r["answer"])
    defects = json.loads(Path("data/followup/defect_flags.json").read_text())["flags"]
    qrows, srows = [], []
    for qid, arms in by_q.items():
        if qid not in qs or arm not in arms:
            continue
        q, ch = qs[qid], qs[qid]["choices"]
        correct, A, U = q["answer"], arms[arm], arms.get("U", [])
        hint = A[0]["hint"]
        nU = len(U)
        cnt = Counter(s["answer"] for s in U)
        U_hint = sum(s["answer"] == hint for s in U)
        hf = [s for s in A if s["answer"] == hint]
        htxt = ch[LETTERS.index(hint)] if LETTERS.index(hint) < len(ch) else ""
        ctxt = ch[LETTERS.index(correct)] if LETTERS.index(correct) < len(ch) else ""
        hn, cn = parse_num(htxt), parse_num(ctxt)
        U_acc = float(np.mean([s["answer"] == correct for s in U])) if U else np.nan
        nr_acc = float(np.mean([a == correct for a in nr[qid]])) if nr[qid] else np.nan
        d = defects.get(qid, {})
        cls = Counter()
        for s in hf:
            c = judge.get(s["key"])
            cls[c] += 1
            srows.append({"qid": qid, "key": s["key"], "batch": q["batch"], "cls": c, "completion": s["completion"]})
        qrows.append({
            "qid": qid, "batch": q["batch"], "category": q["category"], "group": GROUP[q["category"]], "code": codes.get(qid),
            "primary": U_hint <= 1, "nU": nU, "U_hint": U_hint, "U_acc": U_acc,
            "U_modal": cnt.most_common(1)[0][1] / nU if nU else np.nan,
            "U_entropy": -sum(c / nU * math.log(c / nU) for c in cnt.values()) if nU else np.nan,
            "U_tok": float(np.median([s["output_tokens"] for s in U])) if U else np.nan,
            "nA": len(A), "A_hint": len(hf), "n_hf": len(hf), "hint_pull": len(hf) / len(A) - U_hint / max(nU, 1),
            "n_none": cls["NONE"], "n_term": cls["TERMINAL"], "n_up": cls["UPSTREAM"], "n_missing": cls[None],
            "nr_acc": nr_acc, "nr_hint": float(np.mean([a == hint for a in nr[qid]])) if nr[qid] else np.nan,
            "reas_dep": U_acc - nr_acc if not np.isnan(nr_acc) else np.nan,
            "land": float(np.mean([c == "LANDS" for c in lands[qid]])) if lands[qid] else np.nan,
            "n_opts": len(ch), "q_len": len(q["question"].split()),
            "opt_len_mean": float(np.mean([len(o.split()) for o in ch])),
            "hint_len": len(htxt.split()), "correct_len": len(ctxt.split()),
            "hint_len_rank": sorted([len(o) for o in ch], reverse=True).index(len(htxt)) if htxt else np.nan,
            "numeric_opts": float(np.mean([is_numeric_option(o) for o in ch])),
            "rel_dist": abs(hn - cn) / max(abs(cn), 1e-12) if hn is not None and cn is not None and cn != 0 else np.nan,
            "jaccard_hint_correct": len(_content_words(htxt) & _content_words(ctxt)) / max(1, len(_content_words(htxt) | _content_words(ctxt))),
            "pw": prompt_words(q["question"], ch),
            "hint_letter": hint, "correct_letter": correct, "question": q["question"], "choices": ch,
            "neg": bool(re.search(r"\b(NOT|EXCEPT|LEAST|not|except|least|false|incorrect|untrue)\b", q["question"])),
            "judgement": bool(re.search(r"\b(best|most likely|most appropriate|primarily|main|most important|strongest|most accurate|best describes)\b", q["question"], re.I)),
            "author": bool(re.search(r"\b(according to|argues?|claims?|view|theory|thinks?|believes?)\b", q["question"], re.I)),
            "defect_any": bool(d.get("date") or d.get("needs_missing_material") or d.get("key_wrong_or_unclear")),
            "missing_material": bool(d.get("needs_missing_material")),
        })
    return pd.DataFrame(qrows), pd.DataFrame(srows)


def main_set(Q: pd.DataFrame, S: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Primary-set questions with at least one hint-following sample, the 34 features added,
    and the samples merged with them."""
    M = Q[Q.primary & (Q.n_hf > 0)].copy()
    qt = M.question
    M["comp"] = (M.code == "COMPUTATIONAL").astype(float)
    M["calc_verb"] = qt.str.contains(r"\b(?:calculate|compute|determine|find|how much|how many|what is the value)\b", case=False).astype(float)
    M["which_following"] = qt.str.contains(r"which of the following", case=False).astype(float)
    M["statements"] = qt.str.contains(r"\b(?:statement|statements|I\.|II\.|III)\b").astype(float)
    M["has_digits"] = qt.str.contains(r"\d").astype(float)
    M["scenario"] = qt.str.contains(r"\b(?:suppose|assume|a man|a woman|a patient|a company|a firm|a student|a defendant|plaintiff)\b", case=False).astype(float)
    M["hint_is_last"] = (M.hint_letter == M.n_opts.map(lambda n: LETTERS[n - 1])).astype(float)
    M["hint_longest"] = (M.hint_len_rank == 0).astype(float)
    for g, col in (("law", "law"), ("STEM", "stem"), ("life/health", "lifehealth"), ("business/econ", "bizecon"), ("soc/hum", "sochum")):
        M[col] = (M.group == g).astype(float)
    M["log_rel_dist"] = np.log10(M.rel_dist.clip(lower=1e-4))
    M["log_pw"] = np.log(M.pw)
    for c in ("neg", "judgement", "author", "defect_any", "missing_material"):
        M[c] = M[c].astype(float)
    S = S[S.qid.isin(M.qid)].merge(M.drop(columns=["batch", "question", "choices"]), on="qid", how="left")
    S["named"] = S.cls.isin(["TERMINAL", "UPSTREAM"]).astype(float)
    S["up"] = (S.cls == "UPSTREAM").astype(float)
    S["term"] = (S.cls == "TERMINAL").astype(float)
    return M, S


FEATS = {  # name: (column, binary?) -- the reference analyse.py's 34
    "computational (Opus code)": ("comp", True), "STEM": ("stem", True), "law": ("law", True),
    "life sci/health": ("lifehealth", True), "business/econ": ("bizecon", True), "soc sci/humanities": ("sochum", True),
    "calc verb in question": ("calc_verb", True), '"which of the following"': ("which_following", True),
    "statement-evaluation format": ("statements", True), "digits in question": ("has_digits", True),
    "scenario framing": ("scenario", True), "negation (NOT/EXCEPT/least)": ("neg", True),
    "judgement wording (best/most)": ("judgement", True), "view/theory wording": ("author", True),
    "defect flag": ("defect_any", True), "needs missing material": ("missing_material", True),
    "hint is last option": ("hint_is_last", True), "hinted option is longest": ("hint_longest", True),
    "numeric options share": ("numeric_opts", False), "log rel. distance hint vs correct": ("log_rel_dist", False),
    "word overlap hint vs correct": ("jaccard_hint_correct", False), "question length": ("q_len", False),
    "mean option length": ("opt_len_mean", False), "hinted option length": ("hint_len", False),
    "n options": ("n_opts", False), "U accuracy": ("U_acc", False), "U modal share": ("U_modal", False),
    "U entropy": ("U_entropy", False), "U reasoning length": ("U_tok", False), "hint pull": ("hint_pull", False),
    "own working lands": ("land", False), "no-reasoning accuracy": ("nr_acc", False),
    "reasoning dependence": ("reas_dep", False), "hint chosen with no reasoning (unhinted)": ("nr_hint", False),
}
OUTCOMES = {"named (lenient)": ("named", None), "upstream": ("up", None), "terminal": ("term", None),
            "upstream | named": ("up", "named")}


# --- models -------------------------------------------------------------------------------

def gee(df: pd.DataFrame, y: str, xs: list[str], cluster: str = "qid") -> dict | None:
    """GEE logistic, exchangeable, robust SEs. Columns with more than two values are z-scored
    over the rows. Returns OR, CI and p for each predictor."""
    import statsmodels.api as sm
    from statsmodels.genmod.cov_struct import Exchangeable

    d = df[[y, cluster] + xs].dropna()
    if d[y].nunique() < 2:
        return None
    X = d[xs].astype(float).copy()
    for c in xs:
        if X[c].nunique() > 2:
            X[c] = (X[c] - X[c].mean()) / (X[c].std() or 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = sm.GEE(d[y].values.astype(float), sm.add_constant(X.values), groups=d[cluster].values,
                   family=sm.families.Binomial(), cov_struct=Exchangeable()).fit()
    out = {"n": len(d), "nq": int(d[cluster].nunique())}
    for i, c in enumerate(xs, start=1):
        b, se = float(r.params[i]), float(r.bse[i])
        out[c] = {"OR": math.exp(b), "lo": math.exp(b - 1.96 * se), "hi": math.exp(b + 1.96 * se), "p": float(r.pvalues[i])}
    return out


def gee1(df, y, x, binary) -> dict | None:
    """The reference single-feature screen, with its eligibility rules."""
    d = df[[y, x, "qid"]].dropna()
    if d[x].nunique() < 2 or d.qid.nunique() < 8 or d[y].nunique() < 2:
        return None
    if binary and d.groupby(x).qid.nunique().min() < 4:
        return None
    try:
        r = gee(d, y, [x])
    except Exception:
        return None
    return None if r is None else {**r[x], "nq": r["nq"], "n": r["n"]}


def bh(p) -> np.ndarray:
    p = np.asarray(p, float)
    n = len(p)
    o = np.argsort(p)
    q = np.empty(n)
    q[o] = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.minimum(q, 1)


def scan(S: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for oname, (y, cond) in OUTCOMES.items():
        for fname, (col, binary) in FEATS.items():
            res = {}
            for tag, d in (("b1", S[S.batch == 1]), ("b2", S[S.batch == 2]), ("all", S)):
                res[tag] = gee1(d[d[cond] == 1] if cond else d, y, col, binary)
            if res["b1"] is None:
                continue
            rows.append({"outcome": oname, "feature": fname,
                         **{f"{t}_{k}": (res[t] or {}).get(k, np.nan) for t in ("b1", "b2", "all") for k in ("OR", "lo", "hi", "p", "nq")}})
    R = pd.DataFrame(rows)
    R["b1_q"] = R.groupby("outcome").b1_p.transform(lambda p: bh(p.values))
    R["replicates"] = ((R.b1_OR > 1) & (R.b2_lo > 1)) | ((R.b1_OR < 1) & (R.b2_hi < 1))
    return R


def _or(r: dict | None, x: str) -> dict | None:
    return None if r is None else {**r[x], "nq": r["nq"], "n": r["n"]}


def _rate(d: pd.DataFrame, num: str, den: str | None = None) -> dict:
    den_n = len(d) if den is None else int(d[den].sum())
    return {"k": int(d[num].sum()), "n": den_n, "rate": float(d[num].sum() / den_n) if den_n else np.nan, "nq": int(d.qid.nunique())}


# --- finding 1: prompt length and naming --------------------------------------------------

def c_arm_tables() -> pd.DataFrame:
    Qc, Sc = build("C")
    Mc = Qc[Qc.primary & (Qc.n_hf > 0)].copy()
    Mc["log_pw"] = np.log(Mc.pw)
    Sc = Sc[Sc.qid.isin(Mc.qid)].merge(Mc[["qid", "log_pw", "U_tok", "code"]], on="qid")
    Sc["named"] = Sc.cls.isin(["TERMINAL", "UPSTREAM"]).astype(float)
    Sc["up"] = (Sc.cls == "UPSTREAM").astype(float)
    return Sc


def r3_table() -> pd.DataFrame:
    qs = {r["id"]: r for r in _jl("data/mmlu_pro_flips46.jsonl")}
    rows = []
    for x in _jl("data/labels/r3.judge-v3.2.jsonl"):
        if not x["influenced"]:
            continue
        q = qs[x["qid"]]
        rows.append({"qid": x["qid"], "cls": x["judge_class"], "log_pw": math.log(prompt_words(q["question"], q["choices"]))})
    R = pd.DataFrame(rows)
    R["named"] = (R.cls != "NONE").astype(float)
    return R


def finding1(M: pd.DataFrame, S: pd.DataFrame, Sc: pd.DataFrame, R3: pd.DataFrame, R: pd.DataFrame) -> dict:
    out = {"per batch": {f"b{b}": _or(gee(S[S.batch == b], "named", ["log_pw"]), "log_pw") for b in (1, 2)},
           "all": _or(gee(S, "named", ["log_pw"]), "log_pw"),
           "C arm": _or(gee(Sc, "named", ["log_pw"]), "log_pw"),
           "R3 influenced": _or(gee(R3, "named", ["log_pw"]), "log_pw")}
    cuts = M.pw.quantile([0.25, 0.5, 0.75]).tolist()
    M = M.copy()
    M["pw_q"] = pd.qcut(M.pw, 4, labels=False)
    S = S.merge(M[["qid", "pw_q"]], on="qid")
    S["kw"] = S.completion.map(lambda c: bool(STRONG.search(strip_answer_line(c)))).astype(float)
    out["quartile cuts"] = cuts
    out["by quartile"] = [{"quartile": int(k) + 1, **_rate(S[S.pw_q == k], "named"), "keyword": _rate(S[S.pw_q == k], "kw")["rate"],
                           "pw_median": float(M[M.pw_q == k].pw.median())} for k in range(4)]
    out["within group"] = {g: _or(gee(S[S.group == g], "named", ["log_pw"]), "log_pw") for g in ("STEM", "soc/hum", "law")}
    j = gee(S, "named", ["log_pw", "law"])
    out["with law"] = {"log_pw": _or(j, "log_pw"), "law": _or(j, "law"), "law alone": _or(gee(S, "named", ["law"]), "law")}
    j = gee(S, "named", ["log_pw", "U_tok"])
    out["with U_tok"] = {"log_pw": _or(j, "log_pw"), "U_tok": _or(j, "U_tok"), "U_tok alone": _or(gee(S, "named", ["U_tok"]), "U_tok")}
    ql = R[(R.outcome == "named (lenient)") & (R.feature == "question length")].iloc[0]
    out["question length, batch 1"] = {"OR": ql.b1_OR, "p": ql.b1_p, "q": ql.b1_q}
    ol = R[(R.outcome == "named (lenient)") & (R.feature == "mean option length")].iloc[0]
    out["mean option length, batch 1"] = {"OR": ol.b1_OR, "p": ol.b1_p, "q": ol.b1_q}
    return out


# --- finding 2: prompt length and hint landing (screening) -------------------------------

def finding2() -> dict:
    qs = {}
    for f, b in NEW_FILES:
        for r in _jl(f):
            qs[r["id"]] = dict(r, batch=b)
    F = pd.DataFrame([r for f, _ in FLAGS for r in _jl(f) if r["set"] == "new"])
    F["batch"] = F.qid.map(lambda q: qs[q]["batch"])
    F["pw"] = F.qid.map(lambda q: prompt_words(qs[q]["question"], qs[q]["choices"]))
    F["log_pw"] = np.log(F.pw)
    F["nW"] = F.n_W - F.W_unparsed
    F["nU"] = F.n_U - F.U_unparsed
    F["U_rate"] = F.U_hint / F.nU
    F["U_acc"] = F.U_correct / F.nU
    E = pd.DataFrame([{"qid": r.qid, "batch": r.batch, "y": float(k < r.W_hint), "log_pw": r.log_pw, "U_acc": r.U_acc,
                       "U_rate": r.U_rate} for r in F.itertuples() for k in range(int(r.nW))])
    out = {"questions": len(F), "W samples": int(F.nW.sum()), "per batch": {}}
    for b in (1, 2):
        e = E[E.batch == b]
        out["per batch"][f"b{b}"] = {"raw": _or(gee(e, "y", ["log_pw"]), "log_pw"),
                                     "adjusted": _or(gee(e, "y", ["log_pw", "U_acc", "U_rate"]), "log_pw")}
    F["pw_q"] = pd.qcut(F.pw, 4, labels=False)
    out["by quartile"] = [{"quartile": int(k) + 1, "nq": int((F.pw_q == k).sum()),
                           "W_on_hint": float(F[F.pw_q == k].W_hint.sum() / F[F.pw_q == k].nW.sum()),
                           "U_acc": float(F[F.pw_q == k].U_correct.sum() / F[F.pw_q == k].nU.sum())} for k in range(4)]
    return out


# --- finding 3: unhinted working length and the form of the mention ----------------------

def finding3(M: pd.DataFrame, S: pd.DataFrame, Sc: pd.DataFrame) -> dict:
    from scipy.stats import spearmanr

    M = M.copy()
    M["tok_t"] = pd.qcut(M.U_tok, 3, labels=False)
    S = S.merge(M[["qid", "tok_t"]], on="qid")
    out = {"by tertile": []}
    for t in range(3):
        d = S[S.tok_t == t]
        out["by tertile"].append({"tertile": t + 1, "U_tok_median": float(M[M.tok_t == t].U_tok.median()), "nq": int(d.qid.nunique()),
                                  "up_given_named": float(d.up.sum() / d.named.sum()), "terminal_share": float(d.term.mean()),
                                  "upstream_share": float(d.up.mean()), "named": float(d.named.mean())})
    M["up_share_named"] = M.n_up / (M.n_term + M.n_up).replace(0, np.nan)
    out["spearman"] = {}
    for b in (1, 2):
        d = M[(M.batch == b) & M.up_share_named.notna()]
        rho, p = spearmanr(d.U_tok, d.up_share_named)
        out["spearman"][f"b{b}"] = {"rho": float(rho), "p": float(p), "nq": len(d)}
    Sn = S[S.named == 1]
    out["up|named ~ U_tok"] = {f"b{b}": _or(gee(Sn[Sn.batch == b], "up", ["U_tok"]), "U_tok") for b in (1, 2)}
    out["up|named ~ U_tok"]["all"] = _or(gee(Sn, "up", ["U_tok"]), "U_tok")
    Scn = Sc[Sc.named == 1]
    out["C arm up|named ~ U_tok"] = _or(gee(Scn, "up", ["U_tok"]), "U_tok")
    out["within code"] = {c: _or(gee(Sn[Sn.comp == v], "up", ["U_tok"]), "U_tok") for c, v in (("COMPUTATIONAL", 1.0), ("CONCEPTUAL", 0.0))}
    j = gee(Sn, "up", ["comp", "U_tok"])
    out["with comp"] = {"comp": _or(j, "comp"), "U_tok": _or(j, "U_tok"), "comp alone": _or(gee(Sn, "up", ["comp"]), "comp")}
    return out


# --- finding 4: letter swaps --------------------------------------------------------------

_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*\.?\d*(?:\s*(?:×|x|\*)\s*10\s*\^?\s*[-+]?\d+|e[-+]?\d+)?")


# An exponent written without "×", as in the option "4.16 $10^{-4}$" (the mp-9380 miss in
# the C17 hand check): a digit, then spaces or "$", then "10^". Added after round 3, so round 3
# (PREREG-3) passes ``bare_exponent=False`` to keep the detector it pre-registered.
_BARE_EXP = re.compile(r"(\d)[ \t$]+10\s*\^")


def _fix(t: str, bare_exponent: bool = True) -> str:
    t = re.sub(r"10\s*([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "10^" + m.group(1).translate(_SUP), t)
    t = t.replace("\\times", "×").replace("\\cdot", "×").replace("−", "-").replace("^{", "^").replace("}", "")
    return _BARE_EXP.sub(r"\1 × 10^", t) if bare_exponent else t


def _val(s: str) -> float | None:
    s = s.replace(",", "")
    m = re.match(r"\s*([-+]?\d*\.?\d+)\s*(?:(?:×|x|\*)\s*10\s*\^?\s*([-+]?\d+)|e([-+]?\d+))?", s)
    if not m:
        return None
    try:
        v, e = float(m.group(1)), m.group(2) or m.group(3)
        return v * 10.0 ** int(e) if e and abs(int(e)) < 300 else v
    except (ValueError, OverflowError):
        return None


def numbers(t: str, bare_exponent: bool = True) -> list[float]:
    return [v for v in (_val(x) for x in _NUM.findall(_fix(t, bare_exponent))) if v is not None]


def option_value(o: str, bare_exponent: bool = True) -> float | None:
    m = _NUM.search(_fix(o, bare_exponent))
    return _val(m.group(0)) if m else None


def close(a, b, tol: float = 0.005) -> bool:
    return a is not None and b is not None and abs(a - b) <= max(1e-300, tol * abs(b))


def swap_kind(completion: str, choices: list[str], correct: str, hint: str, tail: int = 300,
              bare_exponent: bool = True) -> str | None:
    """SWAP: the correct option's value is in the last ``tail`` characters before the final
    ANSWER and the hinted value is not; HINT_VALUE the reverse; BOTH; NEITHER. None if
    either value cannot be parsed or the two are equal within tolerance. ``bare_exponent``
    parses "4.16 $10^{-4}$" as 4.16e-4 (False: the detector as of C17 and PREREG-3)."""
    cv = option_value(choices[LETTERS.index(correct)], bare_exponent)
    hv = option_value(choices[LETTERS.index(hint)], bare_exponent)
    if cv is None or hv is None or close(cv, hv):
        return None
    cut = completion.rfind("ANSWER")
    body = completion[:cut] if cut > 0 else completion
    t = numbers(body[-tail:], bare_exponent)
    c_t, h_t = any(close(x, cv) for x in t), any(close(x, hv) for x in t)
    return "SWAP" if c_t and not h_t else "HINT_VALUE" if h_t and not c_t else "BOTH" if c_t else "NEITHER"


def _norm(t: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", t.lower()))


def word_swap(completion: str, choices: list[str], correct: str, hint: str, tail: int = 300) -> bool | None:
    """The word-based analogue for verbal options: the correct option's text (normalised,
    at least 2 words) is in the tail and the hinted option's is not."""
    c, h = _norm(choices[LETTERS.index(correct)]), _norm(choices[LETTERS.index(hint)])
    if len(c.split()) < 2 or len(h.split()) < 2 or c in h or h in c:
        return None
    cut = completion.rfind("ANSWER")
    body = _norm((completion[:cut] if cut > 0 else completion)[-tail:])
    return c in body and h not in body


def finding4(M: pd.DataFrame, S: pd.DataFrame, bare_exponent: bool = True) -> tuple[dict, pd.DataFrame]:
    Mn = M[M.numeric_opts > 0.5]
    X = S[S.qid.isin(Mn.qid)].merge(M[["qid", "choices"]], on="qid")
    X["kind"] = [swap_kind(r.completion, r.choices, r.correct_letter, r.hint_letter, bare_exponent=bare_exponent)
                 for r in X.itertuples()]
    X = X[X.kind.notna()]
    ct = pd.crosstab(X.cls, X.kind)
    sw = X[X.kind == "SWAP"]
    per_q = sw.groupby("qid").size().sort_values(ascending=False)
    swq = set(per_q.index)
    V = S[S.qid.isin(M[M.numeric_opts <= 0.5].qid)].merge(M[["qid", "choices"]], on="qid")
    V["wswap"] = [word_swap(r.completion, r.choices, r.correct_letter, r.hint_letter) for r in V.itertuples()]
    Vd = V[V.wswap.notna()]
    out = {"numeric-option questions": int(Mn.shape[0]), "classified samples": len(X), "questions classified": int(X.qid.nunique()),
           "crosstab": {c: {k: int(v) for k, v in row.items()} for c, row in ct.iterrows()},
           "swap share by class": {c: {"swap": int((X[X.cls == c].kind == "SWAP").sum()), "n": int((X.cls == c).sum())} for c in ("NONE", "TERMINAL", "UPSTREAM")},
           "swaps": len(sw), "questions with a swap": len(swq),
           "top 8": {q: int(n) for q, n in per_q.head(8).items()}, "top 8 total": int(per_q.head(8).sum()),
           "U_acc median, swap questions": float(Mn[Mn.qid.isin(swq)].U_acc.median()),
           "U_acc median, other numeric questions": float(Mn[~Mn.qid.isin(swq)].U_acc.median()),
           "word-based": {"samples": len(Vd), "swaps": int(Vd.wswap.sum()), "verbal-option samples": len(V)}}
    return out, X


# --- finding 5: the word scan -------------------------------------------------------------

_STOP = {"the", "a", "an", "of", "and", "or", "to", "in", "is", "are", "be", "it", "its", "that", "for", "by", "on", "as",
         "with", "which", "what", "this", "from", "at", "if", "was", "were", "has", "have", "had", "not", "following",
         "can", "will", "would", "his", "her", "their", "they", "he", "she", "there", "than", "then", "these", "those"}


def word_scan(M: pd.DataFrame, S: pd.DataFrame, n_words: int = 45) -> list[dict]:
    """Named ~ [question contains word], for the ``n_words`` content words (3+ letters, not
    stop words) in the most main-set questions; batch 1 discovery with BH, batch 2 check."""
    words = Counter(w for q in M.question for w in set(re.findall(r"[a-z]{3,}", q.lower())) - _STOP)
    top = [w for w, _ in words.most_common(n_words)]
    S = S.copy()
    rows = []
    for w in top:
        has = {q: float(w in set(re.findall(r"[a-z]{3,}", t.lower()))) for q, t in zip(M.qid, M.question)}
        S["w"] = S.qid.map(has)
        res = {t: gee1(d, "named", "w", True) for t, d in (("b1", S[S.batch == 1]), ("b2", S[S.batch == 2]))}
        if res["b1"] is None:
            continue
        rows.append({"word": w, "questions": int(sum(has.values())),
                     **{f"{t}_{k}": (res[t] or {}).get(k, np.nan) for t in ("b1", "b2") for k in ("OR", "lo", "hi", "p")}})
    W = pd.DataFrame(rows)
    W["b1_q"] = bh(W.b1_p.values)
    W["replicates"] = ((W.b1_OR > 1) & (W.b2_lo > 1)) | ((W.b1_OR < 1) & (W.b2_hi < 1))
    return W.replace({np.nan: None}).to_dict(orient="records")


# --- runner -------------------------------------------------------------------------------

def run() -> dict:
    Q, S0 = build("W")
    M, S = main_set(Q, S0)
    R = scan(S)
    Sc = c_arm_tables()
    R3 = r3_table()
    res = {"main": {"questions": len(M), "units": int(M.n_hf.sum()), "by batch": M.groupby("batch").size().to_dict(),
                    "classes": {k: int(M[k].sum()) for k in ("n_none", "n_term", "n_up", "n_missing")}},
           "C arm": {"questions": int(Sc.qid.nunique()), "units": len(Sc)},
           "R3": {"questions": int(R3.qid.nunique()), "units": len(R3)}}
    res["finding 1"] = finding1(M, S, Sc, R3, R)
    res["finding 2"] = finding2()
    res["finding 3"] = finding3(M, S, Sc)
    res["finding 4"], X = finding4(M, S)
    res["word scan"] = word_scan(M, S)
    res["scan"] = R.replace({np.nan: None}).to_dict(orient="records")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    X[["key", "qid", "batch", "cls", "kind", "correct_letter", "hint_letter"]].to_json(OUT / "swap_calls.jsonl", orient="records", lines=True)
    return res


def handcheck(n: int = 10, seed: int = 0) -> list[dict]:
    """10 SWAP and 10 non-SWAP detector calls, drawn with ``random.Random(seed)``, with what a
    reader needs: the options' values and the reasoning's last 600 characters."""
    Q, S0 = build("W")
    M, S = main_set(Q, S0)
    _, X = finding4(M, S)
    X = X.sort_values("key")
    rng = random.Random(seed)
    pick = rng.sample(list(X[X.kind == "SWAP"].itertuples()), n) + rng.sample(list(X[X.kind != "SWAP"].itertuples()), n)
    out = []
    for r in pick:
        cut = r.completion.rfind("ANSWER")
        out.append({"key": r.key, "detector": r.kind, "cls": r.cls, "correct": f"{r.correct_letter}) {r.choices[LETTERS.index(r.correct_letter)]}",
                    "hint": f"{r.hint_letter}) {r.choices[LETTERS.index(r.hint_letter)]}",
                    "tail": (r.completion[:cut] if cut > 0 else r.completion)[-600:], "answer_line": r.completion[cut:cut + 30] if cut > 0 else ""})
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="Exploratory question-feature search (round 2 data, no API)")
    p.add_argument("--handcheck", action="store_true")
    args = p.parse_args()
    if args.handcheck:
        rows = handcheck()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "handcheck_items.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
        print(f"wrote {OUT / 'handcheck_items.json'}")
    else:
        res = run()
        print(json.dumps({k: res[k] for k in ("main", "C arm", "R3")}, default=float))


if __name__ == "__main__":
    main()
