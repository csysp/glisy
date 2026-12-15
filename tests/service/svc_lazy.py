"""Support for the lazy chart page tests (quick task 261214-jn1, RA-3, K197 to K199).

The page holds the Max chart and every other window comes from ``GET /v1/chart/window``. This module holds what
the lazy tests share: the synthetic 154-month history of the budget measure, a raw request helper, the old
wrapper text rebuilt from the direct calls the route makes, a parser that turns the served page and the window
replies into trees, and a stub DOM for node (``HARNESS``) that runs the generated script against those trees with
a stub ``fetch`` that answers from a table of replies and a stub ``DOMParser`` that maps a reply text to its tree.
Browser behaviour (touch drag, real layout, Tailscale Serve) is not tested here.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode

from svc_stores import METHODOLOGY, context
from svc_support import FakeClock

from gli import chart, disclaimer, svg
from gli.api import build_app
from gli.config import load_settings
from gli.context import view
from gli.operations import OPERATIONS, Operation, Ops

NODE = shutil.which("node")
HOSTS = ("127.0.0.1:*",)
NONCE = "FIXEDNONCE0123456789ab"
VOID = {"meta", "input", "br", "link", "img", "hr"}
TEXT_PARENTS = {"p", "span", "text", "li", "button", "label", "h1", "h2", "td", "th", "title", "desc"}


def make_ops(db: Path, repo_root: Path, *, operations=None) -> Ops:
    settings = load_settings({}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(FakeClock()), operations=operations)


def make_app(db: Path, repo_root: Path, **kwargs):
    return build_app(make_ops(db, repo_root, **kwargs), allowed_hosts=HOSTS)


def fetch(client, path: str, accept_encoding: str | None, headers: dict[str, str] | None = None):
    """One raw request: ``(status, headers, undecoded body bytes)``; ``None`` sends no Accept-Encoding."""
    client.headers.pop("accept-encoding", None)
    sent = dict(headers or {})
    if accept_encoding is not None:
        sent["Accept-Encoding"] = accept_encoding
    with client.stream("GET", path, headers=sent) as response:
        raw = b"".join(response.iter_raw())
        return response.status_code, response.headers, raw


def window_url(span: str, start: str | None = None, series: str | None = None) -> str:
    """The path and query the script asks for: span, then from, then ctx, each only when present."""
    query = [("span", span)]
    if start is not None:
        query.append(("from", start))
    if series is not None and series != "none":
        query.append(("ctx", series))
    return f"{chart.WINDOW_PATH}?{urlencode(query)}"


def months_from(count: int, year: int = 2014, month: int = 1) -> list[str]:
    out = []
    for i in range(count):
        total = year * 12 + (month - 1) + i
        out.append(f"{total // 12}-{total % 12 + 1:02d}")
    return out


def ramp(periods, *, base=100.0, step=1.0, key=None):
    key = key or list(chart.CONTEXT_TEXT)[0]
    points = tuple(view.MonthlyPoint(period, f"{period}-28", base + step * i) for i, period in enumerate(periods))
    return view.MonthlySeries(key, "label", "basis", "citation", None, points)


def five_series() -> list:
    """The five ramps of the budget measure, in ``chart.CONTEXT_TEXT`` order (K185 item 2, K187)."""
    keys = list(chart.CONTEXT_TEXT)
    assert len(keys) == 5
    return [
        ramp(months_from(120, 2016, 12), base=100.0, step=3.0, key=keys[0]),
        ramp(months_from(156, 2013, 12), base=50.0, step=1.5, key=keys[1]),
        ramp(months_from(114, 2017, 6), base=70.0, step=1.0, key=keys[2]),
        ramp(months_from(156, 2013, 12), base=100.0, step=0.8, key=keys[3]),
        ramp(months_from(156, 2013, 12), base=60.0, step=0.5, key=keys[4]),
    ]


def synthetic_points(history, count: int) -> list:
    """``count`` official months from 2014-01: back-test finals, then two live points."""
    out = []
    for i in range(count):
        score = float((i * 7) % 101)
        live = i >= count - 2
        out.append(
            history.points[0].model_copy(
                update={
                    "print_id": i + 1,
                    "ref_period": f"{2014 + i // 12}-{i % 12 + 1:02d}",
                    "score": score,
                    "display": f"{score:.1f}",
                    "origin": "live" if live else "backfill",
                    "backtest": not live,
                    "kind": "final",
                }
            )
        )
    return out


def long_history_operations(count: int) -> tuple[Operation, ...]:
    """The registry with ``history`` returning ``count`` synthetic official months."""
    ops_list = []
    for op in OPERATIONS:
        if op.name != "history":
            ops_list.append(op)
            continue

        def handler(ops, req, _real=op.handler):
            history = _real(ops, req)
            return history.model_copy(update={"points": synthetic_points(history, count), "count": count})

        ops_list.append(Operation(**{**op.__dict__, "handler": handler}))
    return tuple(ops_list)


def page_of(db: Path, repo_root: Path, count: int | None = None, series=None, nonce: str = NONCE) -> str:
    """The page built by a direct call over ``count`` synthetic months (the stored history when ``None``)."""
    ops = make_ops(db, repo_root, operations=None if count is None else long_history_operations(count))
    methodology = ops.call("methodology", {})
    return chart.page_html(
        history=ops.call("history", {}),
        status=ops.call("status", {}),
        edges=methodology.band_edges,
        names=methodology.band_names,
        standing_line=disclaimer.STANDING_LINE,
        nonce=nonce,
        context=series,
        latest=ops.call("latest", {}),
        clip=methodology.clip,
        window_months=methodology.window_months,
    )


def chart_points(history) -> list[svg.ChartPoint]:
    """The history points as the renderer takes them, as the page and the route build them."""
    return [
        svg.ChartPoint(ref_period=p.ref_period, score=p.score, origin=p.origin, kind=p.kind, print_id=p.print_id)
        for p in history.points
    ]


def window_periods(points, span: str, start: str | None = None) -> list[str]:
    """The months a window of ``span`` shows: all for max, the last ``n`` without a start, ``n`` from the start."""
    months = {key: n for key, _label, n in chart.SPANS}[span]
    periods = [p.ref_period for p in points]
    if months == 0:
        return periods
    if start is None:
        return periods[-months:]
    at = periods.index(start)
    return periods[at : at + months]


def old_body(points, edges, names, standing_line, series, span: str, start: str | None = None) -> str:
    """The text a window wrapper held before the windows were fetched: chart, markers, then each layer and legend.

    Built from the same ``chart.window_for`` call the route makes plus ``chart.context_layers`` over the window's
    own months, so a test that pins or reads the old wrapper text keeps its assertions on the assembled text.
    """
    window = chart.window_for(points, edges, names, standing_line, series, span, start, None)
    assert window is not None, (span, start)
    parts = [window.chart]
    if window.marks:
        parts.append(window.marks)
    for record in chart.context_layers(window_periods(points, span, start), series):
        parts.extend([record.layer, record.legend])
    return "\n".join(parts)


OLD_REGION = re.compile(
    r'<p id="window-status"[^>]*></p>\n<div id="windows"></div>\n'
    r'<div class="span" id="span-max" data-span="max" data-months="0">\n.*?\n</div>\n(?=<p id="hover")',
    re.DOTALL,
)


def old_page(page: str, points, edges, names, standing_line, series) -> str:
    """The lazy page with its windows put back as the page held them before they were fetched (quick task 261214-jn1).

    The status line, the empty holder and the Max wrapper are replaced by the container of every earlier window and
    one wrapper per offered span, each body built by ``old_body`` from the same ``chart.window_for`` call the route
    makes. Everything outside that region (the controls, the overlay buttons, the freshness table) is the page's own
    text, so a test that reads the old wrappers keeps its assertions. A page that is not lazy is returned unchanged.
    """
    found = OLD_REGION.search(page)
    if found is None:
        return page
    spans = [(key, label, months) for key, label, months in chart.SPANS if months == 0 or len(points) > months]
    keys = {key for key, _label, _months in spans}
    shifts = [chart.shift_windows(points, spec.key) for spec in chart.SHIFT_SPANS if spec.key in keys]
    out: list[str] = []
    if any(shifts):
        out.append('<div id="windows">')
        for shift in shifts:
            if shift is None:
                continue
            key = shift.spec.key
            for window in shift.windows:
                out.append(
                    f'<div class="span win" id="win-{key}-{window.first}" data-span="{key}" data-from="{window.first}" '
                    f'data-months="{shift.spec.months}" hidden>'
                )
                out.append(old_body(points, edges, names, standing_line, series, key, window.first))
                out.append("</div>")
        out.append("</div>")
    for key, _label, months in spans:
        hidden = "" if key == "max" else " hidden"
        out.append(f'<div class="span" id="span-{key}" data-span="{key}" data-months="{months}"{hidden}>')
        out.append(old_body(points, edges, names, standing_line, series, key))
        out.append("</div>")
    return page[: found.start()] + "\n".join(out) + "\n" + page[found.end() :]


def old_page_for(page: str, ops: Ops) -> str:
    """``old_page`` over the history, bands and context series ``ops`` serves (the inputs the route reads)."""
    history = ops.call("history", {})
    methodology = ops.call("methodology", {})
    return old_page(
        page,
        chart_points(history),
        methodology.band_edges,
        methodology.band_names,
        disclaimer.STANDING_LINE,
        view.page_series(ops.settings),
    )


class _Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root: dict = {"tag": "#root", "attrs": {}, "kids": []}
        self.stack = [self.root]
        self.script = ""
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": {k: ("" if v is None else v) for k, v in attrs}, "kids": []}
        self.stack[-1]["kids"].append(node)
        if tag == "script":
            self._in_script = True
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i]["tag"] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self._in_script:
            self.script += data
        elif data.strip() or self.stack[-1]["tag"] in TEXT_PARENTS:
            self.stack[-1]["kids"].append({"text": data})


def page_tree(page: str) -> tuple[dict, str]:
    """The page as a tree for the stub DOM, and the text of its one script."""
    parser = _Tree()
    parser.feed(page)
    return parser.root, parser.script


def _xml_tree(element: ET.Element) -> dict:
    tag = element.tag.rsplit("}", 1)[-1]
    attrs = {k.rsplit("}", 1)[-1]: v for k, v in element.attrib.items()}
    if element.tag.startswith("{"):
        attrs.setdefault("xmlns", element.tag[1:].split("}")[0])
    kids: list[dict] = []
    if element.text:
        kids.append({"text": element.text})
    for child in element:
        kids.append(_xml_tree(child))
        if child.tail:
            kids.append({"text": child.tail})
    return {"tag": tag, "attrs": attrs, "kids": kids}


def reply_tree(text: str) -> dict:
    """A window reply as the tree the stub ``DOMParser`` hands to the script (raises on malformed xml)."""
    return _xml_tree(ET.fromstring(text))


def run(folder: Path, script: str, page: dict, replies: dict, scenarios: list[dict], **extra) -> dict:
    """Run the scenarios under node; ``replies`` maps a request url to ``{status, body, tree}`` or ``{fail: true}``."""
    (folder / "harness.js").write_text(HARNESS, encoding="utf-8")
    (folder / "page.js").write_text(script, encoding="utf-8")
    cfg = {"page": page, "replies": replies, "scenarios": scenarios, **extra}
    (folder / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
    done = subprocess.run(
        [NODE, str(folder / "harness.js"), str(folder / "page.js"), str(folder / "cfg.json")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


HARNESS = r"""
const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
const cfg = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

let sinks = [];
class Text { constructor(t) { this.nodeType = 3; this.data = t; this.parentNode = null; } get textContent() { return this.data; } }
class El {
  constructor(tag, attrs) {
    this.nodeType = 1; this.localName = tag; this.attrmap = Object.assign({}, attrs || {});
    this.childNodes = []; this.parentNode = null; this.listeners = {}; this._hidden = ('hidden' in this.attrmap); this.disabled = ('disabled' in this.attrmap); this.value = this.attrmap.value || '';
  }
  get hidden() { return this._hidden; }
  set hidden(v) { if (this.hlog) { this.hlog.push(!!v); } this._hidden = !!v; if (v) { this.attrmap.hidden = ''; } else { delete this.attrmap.hidden; } }
  get attributes() { return Object.keys(this.attrmap).map((n) => ({ name: n, value: this.attrmap[n] })); }
  getAttribute(n) { return Object.prototype.hasOwnProperty.call(this.attrmap, n) ? this.attrmap[n] : null; }
  setAttribute(n, v) { if (this.hlog && n === 'hidden') { this.hlog.push(true); } this.attrmap[n] = String(v); }
  addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }
  appendChild(k) { if (k.parentNode) { k.parentNode.removeChild(k); } k.parentNode = this; this.childNodes.push(k); return k; }
  removeChild(k) { const i = this.childNodes.indexOf(k); if (i < 0) { throw new Error('not a child'); } this.childNodes.splice(i, 1); k.parentNode = null; return k; }
  get textContent() { return this.childNodes.map((k) => k.textContent).join(''); }
  set textContent(v) { if (this.tlog) { this.tlog.push(String(v)); } this.childNodes.forEach((k) => { k.parentNode = null; }); this.childNodes = [new Text(String(v))]; this.childNodes[0].parentNode = this; }
  get children() { return this.childNodes.filter((k) => k.nodeType === 1); }
  getBoundingClientRect() { return { left: 0, width: 720 }; }
  descendants() { const out = []; const walk = (n) => n.childNodes.forEach((k) => { if (k.nodeType === 1) { out.push(k); walk(k); } }); walk(this); return out; }
  querySelectorAll(sel) { return this.descendants().filter((e) => matches(e, sel)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
for (const name of ['innerHTML', 'outerHTML']) { Object.defineProperty(El.prototype, name, { get() { return ''; }, set() { sinks.push(name); throw new Error('markup sink ' + name); } }); }
El.prototype.insertAdjacentHTML = function () { sinks.push('insertAdjacentHTML'); throw new Error('markup sink'); };

function matches(e, sel) {
  const m = /^([a-z0-9]*)(?:\.([a-z0-9-]+))?(?:\[([a-z-]+)\])?$/.exec(sel);
  if (!m) { throw new Error('unsupported selector ' + sel); }
  if (m[1] && e.localName !== m[1]) { return false; }
  if (m[2] && (e.getAttribute('class') || '').split(' ').indexOf(m[2]) < 0) { return false; }
  if (m[3] && e.getAttribute(m[3]) === null) { return false; }
  return true;
}
function build(t) {
  if (t.text !== undefined) { return new Text(t.text); }
  if (t.comment !== undefined) { return { nodeType: 8, data: t.comment, textContent: t.comment, parentNode: null, childNodes: [] }; }
  const e = new El(t.tag, t.attrs);
  (t.kids || []).forEach((k) => e.appendChild(build(k)));
  return e;
}

function start(sc) {
  const root = build(cfg.page);
  const all = root.descendants();
  const byId = {}; all.forEach((e) => { if (e.getAttribute('id')) { byId[e.getAttribute('id')] = e; } });
  const log = { fetches: [], writes: 0, reloads: 0, created: 0, imported: 0, removed: 0 };
  const loc = { value: sc.hash || '', get hash() { return this.value; }, set hash(v) { log.writes += 1; this.value = (String(v)[0] === '#' ? '' : '#') + String(v); fire(win, 'hashchange'); }, reload() { log.reloads += 1; } };
  const clock = { now: 0, next: 1 }; const timers = [];
  const winL = {}; const win = { listeners: winL, addEventListener(t, f) { (winL[t] = winL[t] || []).push(f); }, setTimeout(f, ms) { const t = { id: clock.next++, f, ms, due: clock.now + ms, live: true }; timers.push(t); return t.id; }, clearTimeout(id) { const t = timers.find((x) => x.id === id); if (t) { t.live = false; } } };
  const doc = {
    getElementById(id) { return byId[id] || null; },
    querySelectorAll(sel) {
      if (sel === 'div.span') { return all.filter((e) => matches(e, 'div.span')); }
      if (sel === 'div.shift') { return all.filter((e) => matches(e, 'div.shift')); }
      if (sel === '#spans button') { return byId.spans.querySelectorAll('button'); }
      if (sel === '#overlays button') { return byId.overlays ? byId.overlays.querySelectorAll('button') : []; }
      return [];
    },
    createElement(t) { log.created += 1; return new El(t, {}); },
    importNode(n, deep) { log.imported += 1; const c = (x) => { if (x.nodeType === 3) { return new Text(x.data); } const e = new El(x.localName, x.attrmap); x.childNodes.forEach((k) => e.appendChild(c(k))); return e; }; return c(n); },
    write() { sinks.push('document.write'); throw new Error('sink'); },
  };
  const pending = [];
  const fetchStub = (url) => {
    log.fetches.push(url);
    if (url === '/v1/history') { return Promise.resolve({ ok: true, json() { return { points: cfg.history || [] }; } }); }
    return new Promise((resolve, reject) => {
      pending.push({ url, resolve, reject });
      if (!sc.manual) { settle(); }
    });
  };
  function settle(only) {
    const todo = pending.splice(0, pending.length);
    todo.forEach((p) => {
      const r = cfg.replies[p.url];
      if (!r) { p.resolve({ ok: false, status: 404, text() { return Promise.resolve(''); } }); } else if (r.fail) { p.reject(new Error('offline')); } else { p.resolve({ ok: r.status === 200, status: r.status, text() { return Promise.resolve(r.body); } }); }
    });
  }
  global.DOMParser = class { parseFromString(text) { const r = Object.values(cfg.replies).find((x) => x.body === text); const tree = (cfg.trees || {})[text] || (r && r.tree); return { documentElement: tree ? build(tree) : null }; } };
  new Function('document', 'window', 'location', 'fetch', source)(doc, win, loc, fetchStub);
  const st = byId['window-status']; if (st) { st.tlog = []; st.hlog = []; }
  return { root, byId, all, doc, loc, win, timers, clock, log, pending, settle, sc };
}
function fire(w, type) { (w.listeners[type] || []).forEach((f) => f()); }
const tick = () => new Promise((r) => setTimeout(r, 0));
async function drain(n) { for (let i = 0; i < (n || 6); i += 1) { await tick(); } }
async function advance(run, ms) {
  const end = run.clock.now + ms;
  for (;;) {
    const due = run.timers.filter((t) => t.live && t.due <= end).sort((a, b) => a.due - b.due || a.id - b.id)[0];
    if (!due) { break; }
    run.clock.now = due.due; due.live = false; due.f(); await drain();
  }
  run.clock.now = end;
}

function ser(n) { if (n.nodeType === 3) { return { text: n.data }; } return { tag: n.localName, attrs: n.attrmap, kids: n.childNodes.map(ser) }; }

function snap(run) {
  const all = run.root.descendants();
  const shownWraps = all.filter((e) => matches(e, 'div.span') && !e.hidden).map((e) => (e.getAttribute('data-span') + '|' + (e.getAttribute('data-from') || '')));
  const visibleLayers = all.filter((e) => e.getAttribute('data-series') && !e.hidden && e.parentNode && !e.parentNode.hidden && matches(e.parentNode, 'div.span')).map((e) => e.localName + ':' + e.getAttribute('data-series') + ':' + (e.getAttribute('data-loaded') || ''));
  const status = run.byId['window-status'];
  const g = {};
  all.filter((e) => matches(e, 'div.shift')).forEach((x) => { g[x.getAttribute('data-span')] = { hidden: x.hidden, value: x.querySelector('input').value, read: x.querySelector('.shift-read').textContent, earlierDisabled: x.querySelector('.shift-earlier').disabled, laterDisabled: x.querySelector('.shift-later').disabled, latestDisabled: x.querySelector('.shift-latest').disabled, valuetext: x.querySelector('input').getAttribute('aria-valuetext'), noteHidden: x.querySelector('.shift-note').hidden }; });
  const shownLayers = all.filter((e) => e.getAttribute('data-series') && !e.hidden && e.parentNode && !e.parentNode.hidden && matches(e.parentNode, 'div.span')).map((e) => (e.localName === 'p' ? 'legend' : 'layer') + ':' + e.parentNode.getAttribute('data-span') + '|' + (e.parentNode.getAttribute('data-from') || '') + ':' + e.getAttribute('data-series'));
  const cn = run.byId['ctx-note'];
  const sw = all.filter((e) => matches(e, 'div.span') && !e.hidden)[0];
  const hv = run.byId.hover;
  return { visible: shownLayers, ctxNoteHidden: cn ? cn.hidden : true, lines: run.byId.readout ? run.byId.readout.children.length : 0, hoverText: hv ? hv.textContent : null, shownSvgs: sw ? sw.querySelectorAll('svg').length : 0, wraps: shownWraps, layers: visibleLayers, status: status ? { hidden: status.hidden, text: status.textContent } : null, statusWrites: status ? status.tlog.slice() : [], statusHiddenWrites: status ? status.hlog.slice() : [], clock: run.clock.now, groups: g,
    holder: run.byId.windows.children.map((e) => (e.getAttribute('data-span') + '|' + (e.getAttribute('data-from') || ''))),
    dom: run.sc.dump ? run.byId.windows.children.map(ser) : null,
    pressed: run.byId.spans.querySelectorAll('button').filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => b.getAttribute('data-span')),
    ctxPressed: run.byId.overlays ? run.byId.overlays.querySelectorAll('button').filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => b.getAttribute('data-ctx')) : [],
    ctxDisabled: run.byId.overlays ? run.byId.overlays.querySelectorAll('button').filter((b) => b.disabled).map((b) => b.getAttribute('data-ctx')) : [] };
}

(async function () {
  const out = {};
  for (const sc of cfg.scenarios) {
    sinks = [];
    const run = start(sc);
    await drain();
    if (sc.manual) { run.settle(); }
    const steps = [{ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes, inflight: run.pending.length }];
    for (const op of sc.ops || []) {
      run.log.fetches.length = 0; run.log.writes = 0;
      if (op.op === 'input') { const x = run.all.filter((e) => matches(e, 'div.shift') && e.getAttribute('data-span') === op.span)[0]; const r = x.querySelector('input'); r.value = String(op.position); (r.listeners.input || []).forEach((f) => f()); }
      if (op.op === 'change') { const x = run.all.filter((e) => matches(e, 'div.shift') && e.getAttribute('data-span') === op.span)[0]; (x.querySelector('input').listeners.change || []).forEach((f) => f()); }
      if (op.op === 'spanbtn') { run.byId.spans.querySelectorAll('button').filter((b) => b.getAttribute('data-span') === op.key)[0].listeners.click.forEach((f) => f()); }
      if (op.op === 'latest') { const x = run.all.filter((e) => matches(e, 'div.shift') && e.getAttribute('data-span') === op.span)[0]; (x.querySelector('.shift-latest').listeners.click || []).forEach((f) => f()); }
      if (op.op === 'earlier' || op.op === 'later') { const x = run.all.filter((e) => matches(e, 'div.shift') && e.getAttribute('data-span') === op.span)[0]; (x.querySelector('.shift-' + op.op).listeners.click || []).forEach((f) => f()); }
      if (op.op === 'hashchange') { fire(run.win, 'hashchange'); }
      if (op.op === 'ctxbtn') { run.byId.overlays.querySelectorAll('button')[op.index].listeners.click.forEach((f) => f()); }
      if (op.op === 'hover') { const w = run.root.descendants().filter((e) => matches(e, 'div.span') && (e.getAttribute('data-span') + '|' + (e.getAttribute('data-from') || '')) === op.key)[0]; (w.querySelector('svg').listeners.mousemove || []).forEach((f) => f({ clientX: op.x })); }
      if (op.op === 'settle') { run.settle(); }
      if (op.op === 'timer') { run.timers.filter((t) => t.ms === (cfg.reloadMs || 900000))[0].f(); }
      if (op.op === 'advance') { await advance(run, op.ms); }
      if (op.op === 'sethash') { run.loc.value = op.hash; fire(run.win, 'hashchange'); }
      const sync = { snap: snap(run), fetches: run.log.fetches.slice() };
      await drain();
      steps.push({ snap: snap(run), fetches: run.log.fetches.slice(), writes: run.log.writes, sync, inflight: run.pending.length });
    }
    out[sc.name] = { reloads: run.log.reloads, steps, hash: run.loc.value, sinks, timers: run.timers.map((t) => t.ms), created: run.log.created, imported: run.log.imported };
  }
  console.log(JSON.stringify(out));
})();
"""
