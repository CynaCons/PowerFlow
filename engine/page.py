"""Look behind the scenes: a text trace, and one HTML page that needs no server."""
from __future__ import annotations

import html
from pathlib import Path

import learning
import proof
import request
import requirements as req
from core import Project, ledger, now, read_json, write
from request import section


def every_request(project: Project) -> list[dict]:
    found = [read_json(p, {}) for p in request.folder(project).glob("INT-*.json")]
    return sorted(found, key=lambda m: m["opened"], reverse=True)


def trace(project: Project, name: str = "") -> str:
    if not name:
        lines = [f"{m['id']}  {m['state']:<8} {m['size']}  {m['opened'][:16].replace('T', ' ')}  "
                 f"{'surprise ' + format(m['surprise'], '.2f') if 'surprise' in m else '':<14} {m['title']}" for m in every_request(project)[:20]]
        return "\n".join([*(lines or ["No requests on this machine yet."]), learning.advice(project)])
    meta = request.get(project, name)
    text = request.body(project, name)
    out = [f"{name}  {meta['title']}", f"  state      {meta['state']}, size {meta['size']}, {meta['crew']}"]
    for title in ("Assumed", "Done when"):
        out.append(f"  {title.lower():<10} " + section(text, title).replace("\n", "\n" + " " * 13))
    out.append(f"  predicted  {', '.join(meta['files'])}; first proof {meta['p']:.0%}")
    rows = [r for r in req.rows(project) if r.source and name in r.source]
    if rows:
        out.append("  required   " + ", ".join(r.id for r in rows))
    for p in proof.proofs(project, name):
        out.append(f"  proof      {p['id']} {'passed' if p['ok'] else 'failed'}, {proof.count(p)} tests, "
                   f"{sum(r['seconds'] for r in p['results']):.0f} s{'' if p['complete'] else ' (partial)'}")
    for r in meta["reviews"]:
        out.append(f"  review     {r['verdict']} by {r['by']}{'' if r['witnessed'] else ' (reported, not seen by the engine)'}")
    for kind, why in meta.get("reasons", {}).items():
        out.append(f"  exception  {kind}: {why}")
    if "surprise" in meta:
        out.append(f"  surprise   {meta['surprise']:.2f} {'; '.join(meta['why'])}")
    for row in ledger(project):
        if row["event"] in ("learned", "hardened", "sent back", "refused", "not closed", "corrected") and meta["opened"] <= row["at"] <= meta.get("closed", now()):
            out.append(f"  {row['event']:<10} " + ", ".join(str(row[k]) for k in ("lesson", "reflex", "missing", "what", "reasons", "words") if row.get(k)))
    return "\n".join(out)


def cell(text) -> str:
    return html.escape(str(text))


def table(head: list[str], rows: list[list], cls: str = "") -> str:
    if not rows:
        return '<p class="none">Nothing yet.</p>'
    return (f'<div class="scroll"><table class="{cls}"><thead><tr>' + "".join(f"<th>{cell(h)}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c if isinstance(c, Raw) else cell(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


class Raw(str):
    """Already escaped."""


def curve(project: Project) -> str:
    """Surprise per closed request, oldest first."""
    past = [h["surprise"] for h in reversed(learning.history(project))][-40:]
    if len(past) < 2:
        return '<p class="none">The curve starts after two closed requests.</p>'
    step = 600 / (len(past) - 1)
    dots = "".join(f'<circle cx="{40 + i * step:.1f}" cy="{130 - s * 110:.1f}" r="4"><title>{s:.2f}</title></circle>' for i, s in enumerate(past))
    line = " ".join(f"{40 + i * step:.1f},{130 - s * 110:.1f}" for i, s in enumerate(past))
    return (f'<svg viewBox="0 0 660 160" role="img" aria-label="Surprise per request, from {past[0]:.2f} to {past[-1]:.2f}">'
            '<line x1="40" y1="130" x2="640" y2="130"/><line x1="40" y1="20" x2="640" y2="20" class="faint"/>'
            f'<text x="8" y="25">1.0</text><text x="8" y="134">0.0</text><polyline points="{line}"/>{dots}'
            '<text x="40" y="154">oldest</text><text x="640" y="154" text-anchor="end">newest</text></svg>')


def one_request(project: Project, meta: dict) -> str:
    text = request.body(project, meta["id"])
    parts = [f"<h4>{t}</h4><pre>{cell(section(text, t))}</pre>" for t in ("Their words", "Assumed", "Done when", "Working prompt") if section(text, t)]
    parts.insert(0, f"<h4>What you were told</h4><pre>{cell(request.card(project, meta).replace('**', ''))}</pre>")
    done = proof.proofs(project, meta["id"])
    if done:
        parts.append("<h4>Proofs</h4>" + table(["Proof", "Result", "Tests passed", "Time"], [
            [p["id"], ("passed" if p["ok"] else "failed") + ("" if p["complete"] else ", partial"), proof.count(p),
             f"{sum(r['seconds'] for r in p['results']):.0f} s"] for p in done]))
        steps = [s for r in done[-1]["results"] for s in r["steps"]]
        for case in dict.fromkeys(s["test"] for s in steps):
            mine = [s for s in steps if s["test"] == case]
            parts.append(f"<h4>{cell(case)}</h4><p>{cell(mine[0].get('objective', ''))}</p>" + table(
                ["Step", "Action", "Expected", "Result"], [[i + 1, s["action"], s["expected"], s["result"]] for i, s in enumerate(mine)]))
    for r in meta["reviews"]:
        parts.append(f"<h4>Review: {cell(r['verdict'])}</h4><pre>{cell(r['text'])}</pre>")
    score = f"{meta['surprise']:.2f}" if "surprise" in meta else ""
    why = f"<p>{cell('; '.join(meta['why']))}</p>" if meta.get("why") else ""
    return (f'<details><summary><code>{meta["id"]}</code><b>{cell(meta["title"])}</b><span>{meta["state"]}</span>'
            f'<span>{meta["size"]}</span><span>{score}</span></summary>{why}{"".join(parts)}</details>')


def build(project: Project, target: Path) -> str:
    found = req.rows(project)
    notes, last = proof.notes(project), proof.last_full(project)
    req.link(found, proof.tests_of(last))
    live = [r for r in found if r.live]
    good = sum(req.verified(r, notes) for r in live)
    past = learning.history(project)
    first = sum(h["first_proof"] for h in past)
    facts = [("Closed requests", len(past)),
             ("First proof passed", f"{first} of {len(past)}"), ("Requirements verified", f"{good} of {len(live)}"),
             ("Lessons", len(learning.lessons(project))), ("Reflexes", len(learning.reflexes(project)))]
    crew = {}
    for h in past:
        crew.setdefault(h["builder"], []).append(h)
    ops = [r for r in ledger(project) if r.get("op") or r.get("undid") or r["event"] == "replayed"][-30:][::-1]
    body = f"""<header><h1>{cell(project.root.name)}</h1><p>Written by PowerFlow, {now()[:16].replace('T', ' ')} UTC. It contains your own words, so keep it private.</p></header>
<dl class="facts">{"".join(f"<div><dt>{cell(k)}</dt><dd>{cell(v)}</dd></div>" for k, v in facts)}</dl>
<section><h2>Requests</h2>{"".join(one_request(project, m) for m in every_request(project)[:50]) or '<p class="none">Nothing yet.</p>'}</section>
<section><h2>Surprise</h2><p>How far each result was from the prediction made before the work. It should fall as the engine gets to know the project.</p>{curve(project)}</section>
<section><h2>Requirements</h2>{table(["ID", "Requirement", "Type", "Source", "Priority", "Verification criterion", "Method", "Status", "Evidence"],
    [[Raw(f"<code>{r.id}</code>"), r.requirement, r.type, Raw(f"<code>{cell(r.source)}</code>"), r.priority, r.criterion, r.method, r.status,
      Raw(f'<b class="{"ok" if req.verified(r, notes) else "open"}">{cell(req.evidence(r, notes) or "open")}</b>')] for r in live], "wide")}</section>
<section><h2>What it learned</h2>{table(["Lesson", "Strength", "From", "Text"], [[l["id"], l["strength"], f"{l['kind']}, {', '.join(l['sources'])}", l["text"]] for l in learning.lessons(project)])}
<h3>Reflexes</h3>{table(["Reflex", "Where", "Message"], [[r["id"], r["in"], r["message"]] for r in learning.reflexes(project)])}
<h3>Changes to itself</h3>{table(["When", "What", "Undo with"], [[o["at"][:16].replace("T", " "), o["event"] + ": " + ", ".join(", ".join(o[k]) if isinstance(o[k], list) else str(o[k]) for k in ("lesson", "lessons", "reflex", "skill", "why", "undid") if o.get(k)), f"flow undo {o['op']}" if o.get("op") else ""] for o in ops])}</section>
<section><h2>What it asks, what it assumes</h2><p>{cell(learning.advice(project))}</p>{table(["Kind of assumption", "Judged by the user", "Overturned"],
    [[k, f"{n:g}", f"{wrong:g}"] for k, (n, wrong) in sorted(learning.tendencies(project).items())])}</section>
<section><h2>Which checks help</h2>{table(["Check", "Stopped a request", "Code changed after it", "Only a note", "Excused"],
    [[g, *n.values()] for g, n in learning.gates(project).items()])}</section>
<section><h2>Who builds well here</h2>{table(["Builder", "Requests", "First proof passed", "Average surprise"], [[b, len(hs), sum(h["first_proof"] for h in hs), f"{sum(h['surprise'] for h in hs) / len(hs):.2f}"] for b, hs in sorted(crew.items())])}</section>"""
    write(target, f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                  f"<title>{cell(project.root.name)}: PowerFlow trace</title><style>{STYLE}</style></head><body><main>{body}</main></body></html>\n")
    return str(target)


STYLE = """
:root{color-scheme:light dark;--ground:#eef1f0;--paper:#fff;--ink:#14181a;--muted:#5a6467;--rule:#c3cbc9;--fault:#b4552d}
@media(prefers-color-scheme:dark){:root{--ground:#101415;--paper:#191f21;--ink:#e8eceb;--muted:#9aa5a7;--rule:#38423f;--fault:#e58a5f}}
*{box-sizing:border-box}body{margin:0;background:var(--ground);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
main{max-width:1180px;margin:auto;padding:40px 20px 80px}h1{font-size:34px;margin:0}h2{font-size:23px;margin:44px 0 10px}h3{margin:26px 0 8px;font-size:17px}h4{margin:18px 0 6px;font-size:14px}
header p,section>p,.none{color:var(--muted);max-width:70ch}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:10px;overflow:hidden;margin:26px 0 0}
.facts div{background:var(--paper);padding:14px 16px}dt{color:var(--muted);font-size:13px}dd{margin:2px 0 0;font-size:22px;font-weight:650}
details{background:var(--paper);border:1px solid var(--rule);border-radius:10px;margin:0 0 8px;padding:0 16px}
summary{display:grid;grid-template-columns:auto minmax(0,1fr) auto auto auto;gap:16px;padding:13px 0;cursor:pointer;align-items:baseline}summary span{color:var(--muted)}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--ground);border-radius:8px;padding:12px 14px;font:13px/1.55 ui-monospace,monospace;margin:0 0 12px}
code{font:13px ui-monospace,monospace;white-space:nowrap}.scroll{overflow-x:auto;background:var(--paper);border:1px solid var(--rule);border-radius:10px;margin-bottom:12px}
table{border-collapse:collapse;width:100%;font-size:14px}.wide{min-width:1080px}th{text-align:left;font-weight:600;color:var(--muted);font-size:13px}
th,td{padding:9px 14px;border-bottom:1px solid var(--rule);vertical-align:top}tr:last-child td{border:0}.ok{font-weight:500}.open{color:var(--fault);font-weight:600}
svg{width:100%;max-width:720px;display:block}svg line{stroke:var(--muted)}svg .faint{stroke:var(--rule);stroke-dasharray:4 4}polyline{fill:none;stroke:var(--ink);stroke-width:2}circle{fill:var(--ink)}svg text{fill:var(--muted);font-size:12px}
@media(max-width:640px){summary{grid-template-columns:auto minmax(0,1fr)}}
"""
