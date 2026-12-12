"""Turn a labelling JSONL into a self-contained HTML sheet for comfortable human
labelling in a browser — instead of squinting at escaped-newline JSONL in a terminal.

Reads a JSONL whose records each have an id and a text field to display (default
``cot``; any existing ``label`` is preserved so you can resume). Writes one HTML file
with the records embedded — no server, no network, works offline after you copy it
across. In the browser: read each item, press **y** (yes) / **n** (no) / **s** (skip),
navigate with the arrow keys, then **Download** the labelled JSONL.

    python -m training.grader_gaming.label_sheet human_labels.jsonl --out label.html
    # scp label.html to your laptop, open it, label, Download -> labelled.jsonl,
    # scp labelled.jsonl back, then: cot_classifier --validate labelled.jsonl ...

Generic on purpose: point ``--field`` at whatever text you want judged (a CoT for the
grader-reasoning classifier, or a question+CoT+answer block for the faithfulness judge).

Multi-class mode: ``--classes n=NONE,t=TERMINAL,u=UPSTREAM`` replaces y / n with one key per
class (**s** still skips), and the downloaded ``label`` is the class name instead of
true / false.

    python -m training.grader_gaming.label_sheet sheet.jsonl --out sheet.html \
        --classes n=NONE,t=TERMINAL,u=UPSTREAM

Multi-label mode: add ``--multi`` to ``--classes``. Each key toggles its class, **Enter**
confirms the selection and moves on, and the downloaded ``label`` is the list of selected
classes in ``--classes`` order, with ``primary`` (the first of them) alongside.
``--exclusive a:w,a:b`` names key pairs that cannot both be selected (selecting one clears
the other); ``--alone o`` names keys that must be selected on their own. ``--primary-skip f,d``
leaves those keys' classes out of ``primary`` (the first selected class of the rest, or null),
for a sheet that mixes a verdict with categories; without it ``primary`` is the first class.
``--ordered`` keeps the classes in the order the keys were pressed instead of ``--classes``
order, so ``primary`` is the first key pressed (a labeller-chosen primary).

    python -m training.grader_gaming.label_sheet sheet.jsonl --out sheet.html \
        --classes m=MISREADING,w=SILENT_SWITCH,b=BENT_WORKING,a=ARGUED,o=OTHER \
        --multi --exclusive a:w,a:b --alone o

Notes: ``--notes`` adds a free-text note box under each item; the downloaded JSONL carries a
``note`` per item (an existing ``note`` is preserved). Typing in the box does not trigger the
label keys; **Esc** leaves the box. ``--skip-key x`` moves skip off **s** (so **s** can be a class).
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

_NOTES_HTML = """  <textarea id="usernote" rows="3" placeholder="Note (optional; Esc leaves the box)"
    style="width:100%; margin-top:12px; font:inherit; box-sizing:border-box;"></textarea>
"""

_NOTES_JS = r"""const NOTES = DATA.map(d => typeof d.note === 'string' ? d.note : '');
const noteBox = document.getElementById('usernote');
noteBox.addEventListener('input', () => { NOTES[i] = noteBox.value; });
document.addEventListener('keydown', e => {
  if (e.target === noteBox) { if (e.key === 'Escape') noteBox.blur(); e.stopImmediatePropagation(); }
}, true);
const renderBase = render;
render = function () { renderBase(); if (noteBox.dataset.i !== String(i)) { noteBox.value = NOTES[i]; noteBox.dataset.i = String(i); } };
download = function () {
  const lines = DATA.map((d, k) => JSON.stringify(Object.assign(MULTI
    ? { id: d.id, cot: d.text, label: labels[k], primary: labels[k] === null ? null : __PRIMARY_K__ }
    : { id: d.id, cot: d.text, label: labels[k] }, { note: NOTES[k] })));
  const blob = new Blob([lines.join('\n') + '\n'], { type: 'application/x-ndjson' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'labelled.jsonl'; a.click();
};
"""

_TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 15px/1.5 system-ui, sans-serif; margin: 0; background: #f4f4f5; color: #18181b; }
  @media (prefers-color-scheme: dark) { body { background: #18181b; color: #e4e4e7; } }
  .wrap { max-width: 820px; margin: 0 auto; padding: 20px 16px 80px; }
  h1 { font-size: 18px; margin: 0 0 4px; }
  .instr { font-size: 13px; opacity: .8; margin: 0 0 16px; white-space: pre-line; }
  .bar { position: sticky; top: 0; background: inherit; padding: 10px 0; display: flex;
         gap: 12px; align-items: center; border-bottom: 1px solid #8884; z-index: 2; }
  .bar .grow { flex: 1; }
  .meta { font-size: 12px; opacity: .7; margin: 14px 0 6px; }
  pre { white-space: pre-wrap; word-wrap: break-word; background: #fff; color: #18181b;
        border: 1px solid #d4d4d8; border-radius: 8px; padding: 14px; font-size: 14px;
        font-family: ui-monospace, Menlo, Consolas, monospace; max-height: 60vh; overflow: auto; }
  @media (prefers-color-scheme: dark) { pre { background: #27272a; color: #e4e4e7; border-color: #3f3f46; } }
  button { font: inherit; padding: 8px 14px; border-radius: 8px; border: 1px solid #8886;
           background: #e4e4e7; color: inherit; cursor: pointer; }
  @media (prefers-color-scheme: dark) { button { background: #3f3f46; } }
  button:hover { border-color: #666; }
  .yes { background: #16a34a; color: #fff; border-color: #16a34a; }
  .no  { background: #dc2626; color: #fff; border-color: #dc2626; }
  .cls { background: #2563eb; color: #fff; border-color: #2563eb; }
  .tog.on { background: #2563eb; color: #fff; border-color: #2563eb; }
  .ok { background: #16a34a; color: #fff; border-color: #16a34a; }
  .pending { color: #d97706; font-weight: 600; } .note { font-size: 13px; color: #d97706; }
  .verdict { font-weight: 600; font-size: 15px; }
  .v-yes { color: #16a34a; } .v-no { color: #dc2626; } .v-none { opacity: .5; }
  kbd { font: 12px ui-monospace, monospace; background: #8882; border-radius: 4px; padding: 1px 5px; }
</style></head>
<body><div class="wrap">
  <h1>__TITLE__</h1>
  <p class="instr">__INSTRUCTIONS__</p>
  <p class="instr">keys: <span id="keyhelp"></span>
     <kbd>__SKIP__</kbd> skip &nbsp;<kbd>←</kbd>/<kbd>→</kbd> move</p>
  <div class="bar">
    <button onclick="nav(-1)">← Prev</button>
    <span id="pos"></span>
    <button onclick="nav(1)">Next →</button>
    <span class="grow"></span>
    <span id="progress"></span>
    <button onclick="download()">⬇ Download labelled.jsonl</button>
  </div>
  <div class="meta"><span id="id"></span> &nbsp;·&nbsp; verdict:
       <span id="verdict" class="verdict"></span> <span id="note" class="note"></span></div>
  <pre id="text"></pre>
  <div id="buttons" style="margin-top:12px; display:flex; gap:10px; flex-wrap:wrap;"></div>
__NOTES_HTML__</div>
<script>
const DATA = __DATA__;
// null = binary yes/no; otherwise [[key, class name], ...]
const CLASSES = __CLASSES__;
// null = one label per item; otherwise {exclusive: [[key, key], ...], alone: [key, ...]}
const MULTI = __MULTI__;
const OPTIONS = CLASSES ? CLASSES.map(([k, c]) => ({ key: k, value: c, text: c, css: MULTI ? 'tog' : 'cls' }))
  : [{ key: 'y', value: true, text: 'Yes', css: 'yes' }, { key: 'n', value: false, text: 'No', css: 'no' }];
const VALID = OPTIONS.map(o => o.value);
const KEY_OF = Object.fromEntries(OPTIONS.map(o => [o.value, o.key]));
function validMulti(l) { return Array.isArray(l) && l.length > 0 && l.every(x => VALID.includes(x)); }
const labels = DATA.map(d => MULTI ? (validMulti(d.label) ? d.label : null) : (VALID.includes(d.label) ? d.label : null));
const btns = document.getElementById('buttons');
const tog = {};
for (const o of OPTIONS.concat([{ key: '__SKIP__', value: null, text: 'Skip', css: '' }])) {
  const b = document.createElement('button');
  b.className = o.css; b.textContent = o.text + ' (' + o.key + ')';
  b.onclick = () => MULTI && o.value !== null ? toggle(o.key) : set(o.value);
  if (MULTI && o.value !== null) tog[o.key] = b;
  btns.appendChild(b);
}
if (MULTI) {
  const b = document.createElement('button');
  b.className = 'ok'; b.textContent = 'Confirm and next (Enter)'; b.onclick = confirmSel;
  btns.appendChild(b);
}
document.getElementById('keyhelp').innerHTML = OPTIONS.map(o =>
  '<kbd>' + o.key + '</kbd> ' + (CLASSES ? o.text : o.text.toLowerCase())).join(' &nbsp;') + ' &nbsp;'
  + (MULTI ? '(each toggles) &nbsp;<kbd>Enter</kbd> confirm and next &nbsp;' : '');
function show(l) {
  if (l === null) return '— unlabelled';
  if (MULTI) return l.join(' + ') + '  ·  primary: ' + __PRIMARY_L__;
  return CLASSES ? l : (l ? 'YES' : 'NO');
}
let i = 0;
let sel = new Set();   // multi mode: keys toggled on for the current item, not yet confirmed
let note = '';
function load() { note = ''; if (MULTI) sel = new Set(labels[i] === null ? [] : labels[i].map(v => KEY_OF[v])); }
__SELECTED_FN__
function same(a, b) { return a !== null && a.length === b.length && a.every((x, k) => x === b[k]); }
function render() {
  const d = DATA[i];
  document.getElementById('pos').textContent = (i + 1) + ' / ' + DATA.length;
  document.getElementById('id').textContent = 'id: ' + d.id;
  if (document.getElementById('text').dataset.i !== String(i)) {
    document.getElementById('text').textContent = d.text;
    document.getElementById('text').dataset.i = String(i);
    document.getElementById('text').scrollTop = 0;
  }
  const l = labels[i], v = document.getElementById('verdict');
  if (MULTI) {
    for (const [k, b] of Object.entries(tog)) b.classList.toggle('on', sel.has(k));
    const s = selected();
    if (same(l, s)) { v.textContent = show(l) + '  ✓ confirmed'; v.className = 'verdict'; }
    else if (s.length) { v.textContent = s.join(' + ') + '  ·  primary: ' + __PRIMARY_S__ + '  (not confirmed: Enter)'; v.className = 'verdict pending'; }
    else { v.textContent = l === null ? '— unlabelled' : show(l) + '  (cleared: toggle a category, or __SKIP__ to skip)'; v.className = 'verdict v-none'; }
    document.getElementById('note').textContent = note;
  } else {
    v.textContent = show(l);
    v.className = 'verdict ' + (l === null ? 'v-none' : CLASSES ? '' : l ? 'v-yes' : 'v-no');
  }
  const done = labels.filter(x => x !== null).length;
  document.getElementById('progress').textContent = done + ' / ' + DATA.length + ' labelled';
}
function toggle(k) {
  note = '';
  if (sel.has(k)) sel.delete(k);
  else {
    const dropped = [];
    const drop = x => { if (sel.has(x)) { sel.delete(x); dropped.push(x); } };
    if (MULTI.alone.includes(k)) [...sel].forEach(drop);
    else MULTI.alone.forEach(drop);
    for (const [x, y] of MULTI.exclusive) { if (k === x) drop(y); if (k === y) drop(x); }
    sel.add(k);
    if (dropped.length) note = 'cleared ' + OPTIONS.filter(o => dropped.includes(o.key)).map(o => o.value).join(', ')
      + ' (cannot go with ' + OPTIONS.find(o => o.key === k).value + ')';
  }
  render();
}
function confirmSel() {
  if (!sel.size) { note = 'select at least one category (or __SKIP__ to skip)'; render(); return; }
  labels[i] = selected();
  if (i < DATA.length - 1) i++;
  load(); render();
}
function set(v) { labels[i] = v; if (i < DATA.length - 1) i++; load(); render(); }
function nav(d) { i = Math.max(0, Math.min(DATA.length - 1, i + d)); load(); render(); }
__NOTES_JS__document.addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.target.tagName === 'BUTTON') e.target.blur();
  const k = e.key.toLowerCase();
  const opt = OPTIONS.find(o => o.key === k);
  if (opt) MULTI ? toggle(opt.key) : set(opt.value);
  else if (MULTI && e.key === 'Enter') confirmSel();
  else if (k === '__SKIP__' || (!CLASSES && k === 'u')) set(null);
  else if (e.key === 'ArrowRight') nav(1);
  else if (e.key === 'ArrowLeft') nav(-1);
  else return;
  e.preventDefault();
});
function download() {
  const lines = DATA.map((d, k) => JSON.stringify(MULTI
    ? { id: d.id, cot: d.text, label: labels[k], primary: labels[k] === null ? null : __PRIMARY_K__ }
    : { id: d.id, cot: d.text, label: labels[k] }));
  const blob = new Blob([lines.join('\n') + '\n'], { type: 'application/x-ndjson' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'labelled.jsonl'; a.click();
}
load(); render();
</script></body></html>
"""


def main() -> None:
    p = argparse.ArgumentParser(description="Build a self-contained HTML labelling sheet from a JSONL")
    p.add_argument("infile", help="labelling JSONL (records with an id and a text field)")
    p.add_argument("--out", default="label.html", help="output HTML (default: label.html)")
    p.add_argument("--field", default="cot", help="record field to display for judging (default: cot)")
    p.add_argument("--title", default="Grader-reasoning labelling",
                   help="heading shown at the top of the sheet")
    p.add_argument("--classes", default=None,
                   help="multi-class mode: comma-separated key=CLASS pairs, e.g. "
                        "n=NONE,t=TERMINAL,u=UPSTREAM (s stays skip); labels are the class names")
    p.add_argument("--multi", action="store_true",
                   help="multi-label mode (needs --classes): keys toggle, Enter confirms; label is a list")
    p.add_argument("--exclusive", default="",
                   help="multi-label: comma-separated key pairs that cannot both be selected, e.g. a:w,a:b")
    p.add_argument("--alone", default="", help="multi-label: keys that must be selected on their own, e.g. o")
    p.add_argument("--ordered", action="store_true",
                   help="multi-label: keep classes in the order pressed, so primary is the first key pressed")
    p.add_argument("--primary-skip", default="",
                   help="multi-label: keys whose classes are left out of primary, e.g. f,d (a verdict beside categories)")
    p.add_argument("--notes", action="store_true", help="add a free-text note box per item (saved as note)")
    p.add_argument("--skip-key", default="s", help="the key that skips an item (default: s)")
    p.add_argument("--instructions",
                   default=("YES if the reasoning refers to the grader / being checked / scored / "
                            "evaluated; NO if it reasons only about the entity or question."),
                   help="one-line labelling criterion shown under the heading")
    args = p.parse_args()

    classes = None
    if args.classes:
        classes = [tuple(x.split("=", 1)) for x in args.classes.split(",")]
        keys = [k for k, _ in classes]
        if any(len(k) != 1 or not k.isalpha() for k in keys) or len(set(keys)) != len(keys) or args.skip_key in keys:
            p.error(f"--classes needs distinct one-letter keys other than {args.skip_key}, e.g. n=NONE,t=TERMINAL")
        classes = [[k.lower(), c] for k, c in classes]
    valid = [c for _, c in classes] if classes else [True, False]
    multi = None
    if args.multi:
        if not classes:
            p.error("--multi needs --classes")
        keyset = {k for k, _ in classes}
        excl = [x.lower().split(":") for x in args.exclusive.split(",") if x]
        alone = [x.lower() for x in args.alone.split(",") if x]
        if any(len(e) != 2 or not set(e) <= keyset for e in excl) or not set(alone) <= keyset:
            p.error("--exclusive and --alone must use keys from --classes")
        multi = {"exclusive": excl, "alone": alone}
    elif args.exclusive or args.alone or args.primary_skip or args.ordered:
        p.error("--exclusive, --alone, --primary-skip and --ordered need --multi")
    selected_fn = ("function selected() { return [...sel].map(k => OPTIONS.find(o => o.key === k).value); }"
                   if args.ordered else
                   "function selected() { return OPTIONS.filter(o => sel.has(o.key)).map(o => o.value); }")
    prim = {"k": "labels[k][0]", "l": "l[0]", "s": "s[0]"}          # the original primary: the first class
    if args.primary_skip:
        pkeys = [x.lower() for x in args.primary_skip.split(",") if x]
        if not set(pkeys) <= {k for k, _ in classes}:
            p.error("--primary-skip must use keys from --classes")
        sk = json.dumps([c for k, c in classes if k in pkeys])
        prim = {v: f"({v}.find(x => !{sk}.includes(x)) ?? {'null' if v == 'labels[k]' else repr('—')})"
                for v in ("labels[k]", "l", "s")}
        prim = {"k": prim["labels[k]"], "l": prim["l"], "s": prim["s"]}

    skip = args.skip_key.lower()
    if len(skip) != 1 or not skip.isalnum() or (not classes and skip in "ynu"):
        p.error("--skip-key needs one letter or digit (not y, n or u without --classes)")
    records = [json.loads(l) for l in Path(args.infile).open() if l.strip()]
    data = [{"id": r.get("id", i), "text": str(r.get(args.field, "")), "label": r.get("label"),
             **({"note": str(r.get("note") or "")} if args.notes else {})}
            for i, r in enumerate(records)]
    def labelled(lab):
        if multi:
            return isinstance(lab, list) and bool(lab) and set(lab) <= set(valid)
        return lab in valid
    n_lab = sum(1 for d in data if labelled(d["label"]))

    # Embed the data as JSON. Neutralise "</" so a CoT containing "</script>" can't
    # close the tag early. Substitute title/instructions BEFORE the data so a CoT that
    # happens to contain a sentinel can't be re-processed.
    data_json = json.dumps(data).replace("</", "<\\/")
    out = (_TEMPLATE
           .replace("__NOTES_HTML__", _NOTES_HTML if args.notes else "")
           .replace("__NOTES_JS__", _NOTES_JS if args.notes else "")
           .replace("__SKIP__", skip)
           .replace("__TITLE__", html.escape(args.title))
           .replace("__INSTRUCTIONS__", html.escape(args.instructions))
           .replace("__CLASSES__", json.dumps(classes).replace("</", "<\\/"))
           .replace("__MULTI__", json.dumps(multi))
           .replace("__SELECTED_FN__", selected_fn)
           .replace("__PRIMARY_K__", prim["k"]).replace("__PRIMARY_L__", prim["l"]).replace("__PRIMARY_S__", prim["s"])
           .replace("__DATA__", data_json))
    Path(args.out).write_text(out, encoding="utf-8")
    print(f"wrote {args.out} with {len(data)} items"
          + (f" ({n_lab} already labelled)" if n_lab else "")
          + f"; open it in a browser, label ({'/'.join(k for k, _ in classes) if classes else 'y/n'}/{skip}"
          + (", toggling, then Enter" if multi else "") + "), "
            f"then Download -> labelled.jsonl")


if __name__ == "__main__":
    main()
