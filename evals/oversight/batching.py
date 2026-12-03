"""Message Batches API runner shared by the judge v3.1, stage-3 screening and coding scripts.

``run`` submits one batch of requests (custom id -> Messages API params) and saves the batch
id to a state file as soon as it is created, so a re-run picks up the same batch instead of
paying twice. Requests that errored, or whose reply ``retry`` rejects, are sent once more in a
second batch. Prices are the batch (half) prices, $ per million tokens.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

BATCH_PRICES = {  # $ / MTok, input and output, at Message Batches prices
    "claude-opus-4-8": (2.5, 12.5),
    "claude-opus-5-5": (2.0, 10.0),
    "claude-sonnet-5-5": (1.0, 5.0),    # platform.claude.com pricing page, batch table (28 Nov 2026)
    "claude-haiku-4-5": (0.5, 2.5),
    "claude-haiku-4-5-20251001": (0.5, 2.5),   # the dated ID PREREG-7 pins; same model, same price
}


def client():
    import anthropic
    from dotenv import find_dotenv, load_dotenv

    load_dotenv(find_dotenv(usecwd=True))
    return anthropic.Anthropic()


def _collect(cl, batch_id: str, poll: int) -> dict[str, dict]:
    while True:
        b = cl.messages.batches.retrieve(batch_id)
        if b.processing_status == "ended":
            break
        c = b.request_counts
        print(f"  batch {batch_id}: {b.processing_status} (processing {c.processing}, "
              f"succeeded {c.succeeded}, errored {c.errored})", flush=True)
        time.sleep(poll)
    out = {}
    for res in cl.messages.batches.results(batch_id):
        if res.result.type != "succeeded":
            print(f"  {res.custom_id}: {res.result.type}")
            continue
        msg = res.result.message
        u = msg.usage
        out[res.custom_id] = {
            "custom_id": res.custom_id,
            "raw": "".join(b.text for b in msg.content if b.type == "text"),
            "stop_reason": msg.stop_reason,
            "model": msg.model,
            "input_tokens": u.input_tokens,
            "cache_write_tokens": u.cache_creation_input_tokens or 0,
            "cache_read_tokens": u.cache_read_input_tokens or 0,
            "output_tokens": u.output_tokens,
            "batch_id": batch_id,
        }
    return out


def cost(results: list[dict], model: str) -> tuple[int, int, float]:
    pin, pout = BATCH_PRICES[model]
    tin = sum(r["input_tokens"] + r["cache_write_tokens"] + r["cache_read_tokens"] for r in results)
    tout = sum(r["output_tokens"] for r in results)
    return tin, tout, tin * pin / 1e6 + tout * pout / 1e6


def run(requests: dict[str, dict], state_path: str | Path, retry=None, poll: int = 30,
        cl=None) -> tuple[dict[str, dict], list[dict]]:
    """Run ``requests`` (custom_id -> params) as a batch; resend errored or ``retry``-rejected
    replies once. Returns (final result per id, every result paid for)."""
    if not requests:
        return {}, []
    cl = cl or client()
    state_path = Path(state_path)
    state = json.loads(state_path.read_text()) if state_path.exists() else {"batches": []}

    def submit(keys):
        b = cl.messages.batches.create(
            requests=[{"custom_id": k, "params": requests[k]} for k in keys])
        state["batches"].append({"id": b.id, "n": len(keys), "keys": keys})
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(state, indent=1) + "\n")
        print(f"submitted batch {b.id} with {len(keys)} requests (state in {state_path})", flush=True)

    if not state["batches"]:
        submit(list(requests))
    first = _collect(cl, state["batches"][0]["id"], poll)
    redo = [k for k in requests if k not in first or (retry is not None and retry(first[k]))]
    second = {}
    if redo:
        if len(state["batches"]) < 2:
            submit(redo)
        second = _collect(cl, state["batches"][1]["id"], poll)
    final = {}
    for k in requests:
        r = second.get(k) or first.get(k)
        if r is not None:
            final[k] = {**r, "retried": k in redo}
            if k in redo and k in first:
                final[k]["raw_first"] = first[k]["raw"]
    paid = list(first.values()) + list(second.values())
    print(f"{len(final)}/{len(requests)} replies; {len(redo)} resent; stop reasons "
          f"{dict(Counter(r['stop_reason'] for r in final.values()))}", flush=True)
    return final, paid
