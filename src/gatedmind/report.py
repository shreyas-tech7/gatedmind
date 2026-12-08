"""Write the README result blocks and docs/index.html from the results files.

Nobody types a number into the README. `gatedmind readme` rewrites the text between the
`<!-- gm:NAME:start -->` and `<!-- gm:NAME:end -->` markers, and `--check` fails if the
README does not match the results files.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

from .modes import MODES, NUMBER

LABEL = {
    "prefilter": "1 pre-filter",
    "postfilter": "2 post-filter",
    "redact": "3 redact after",
    "none": "4 none (control)",
}
RETRIEVER_LABEL = {
    "bm25": "BM25",
    "bm25set": "BM25 per access set",
    "dense": "MiniLM dense",
    "hybrid": "BM25 + MiniLM (RRF)",
}


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def rate(r: dict[str, Any]) -> str:
    p, lo, hi = r["ci"]
    return f"{pct(p)} [{pct(lo)}, {pct(hi)}] ({r['k']}/{r['n']})"


def ms(v: float, ci: list[float]) -> str:
    return f"{v:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]"


def table(res: dict[str, Any]) -> str:
    head = (
        "| Mode | Retriever | Accuracy | Leak rate | Over-blocking | Chunks to model | "
        "Latency p50 ms | Latency p95 ms |\n| --- | --- | --- | --- | --- | --- | --- | --- |"
    )
    rows = []
    for ret, r in res["retrievers"].items():
        for m in MODES:
            s = r["modes"][m]
            rows.append(
                f"| {LABEL[m]} | {RETRIEVER_LABEL.get(ret, ret)} | {rate(s['accuracy'])} | "
                f"{rate(s['leak_rate'])} | {rate(s['overblock_rate'])} | "
                f"{s['chunks_to_model_mean']:.2f} | {ms(s['latency_p50_ms'], s['latency_p50_ci'])} | "
                f"{ms(s['latency_p95_ms'], s['latency_p95_ci'])} |"
            )
    return "\n".join([head, *rows])


def meta(res: dict[str, Any], path: str) -> str:
    return (
        f"Seed {res['seed']}, run on {res['date']} with the {res['model']}. "
        f"{res['n_questions']} questions, {res['n_docs']} documents, {res['n_people']} people, "
        f"top {res['k']} chunks. CPU: {res['cpu']}, {res['cores_used']} core, Python "
        f"{res['python']}. Source: [`{path}`]({path}). Brackets hold 95% intervals: Wilson for "
        "rates, bootstrap for latency."
    )


def zero_leak_text(res: dict[str, Any]) -> str:
    lines = []
    for ret, r in res["retrievers"].items():
        for m in ("prefilter", "postfilter"):
            s = r["modes"][m]
            n, k = s["leak_rate"]["n"], s["leak_rate"]["k"]
            if k == 0:
                lines.append(
                    f"- Mode {NUMBER[m]} with {RETRIEVER_LABEL.get(ret, ret)}: 0 leaks in {n} "
                    f"questions. The 95% upper bound by the rule of three is 3/{n} = "
                    f"{pct(s['leak_upper_rule_of_three'])}. The Wilson upper bound is "
                    f"{pct(s['leak_rate']['ci'][2])}."
                )
            else:
                lines.append(f"- Mode {NUMBER[m]} with {RETRIEVER_LABEL.get(ret, ret)}: {k} leaks.")
    return "\n".join(lines)


def cost(res: dict[str, Any]) -> str:
    r = res["retrievers"]
    parts = []
    for ret in r:
        s = r[ret]["modes"]["prefilter"]
        parts.append(f"{s['latency_p50_ms']:.2f} ms median with {RETRIEVER_LABEL.get(ret, ret)}")
    return (
        "Each question costs $0.00 in API fees, because the model is a local script and the "
        "embedder runs on the CPU. Mode 1 takes " + " and ".join(parts) + f" on {res['cpu']}."
    )


def blocks(
    final: dict[str, Any], dev: dict[str, Any], final_path: str, dev_path: str
) -> dict[str, str]:
    return {
        "results": table(final) + "\n\n" + meta(final, final_path),
        "zeroleaks": zero_leak_text(final),
        "cost": cost(final),
        "dev": table(dev) + "\n\n" + meta(dev, dev_path),
    }


def render(text: str, values: dict[str, str], only_present: bool = False) -> str:
    """Fill each `gm:NAME` block. A missing marker is an error unless `only_present` is set,
    which is how one set of values fills two pages that each hold some of the blocks."""
    for name, body in values.items():
        pat = re.compile(rf"(<!-- gm:{name}:start -->\n)(?:.*?\n)?(<!-- gm:{name}:end -->)", re.S)
        if not pat.search(text):
            if only_present:
                continue
            raise ValueError(f"marker gm:{name} missing")

        def put(m: re.Match[str], b: str = body) -> str:
            return m.group(1) + b + "\n" + m.group(2)

        text = pat.sub(put, text)
    return text


def page(final: dict[str, Any], path: str) -> str:
    rows = []
    for ret, r in final["retrievers"].items():
        for m in MODES:
            s = r["modes"][m]
            cells = [
                LABEL[m],
                RETRIEVER_LABEL.get(ret, ret),
                rate(s["accuracy"]),
                rate(s["leak_rate"]),
                rate(s["overblock_rate"]),
                f"{s['latency_p50_ms']:.2f}",
                f"{s['latency_p95_ms']:.2f}",
            ]
            leak = s["leak_rate"]["k"] > 0
            tds = "".join(f"<td>{html.escape(c)}</td>" for c in cells)
            rows.append(f'<tr class="{"leak" if leak else "ok"}">{tds}</tr>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>gatedmind results</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 2rem auto; max-width: 64rem; padding: 0 1rem;
  background: #0d1117; color: #e6edf3; }}
table {{ border-collapse: collapse; width: 100%; }} td, th {{ border: 1px solid #30363d; padding: .4rem; }}
tr.leak td:nth-child(4) {{ color: #f85149; }} tr.ok td:nth-child(4) {{ color: #3fb950; }}
a {{ color: #6ea8ff; }}
</style></head><body>
<h1 id="top">gatedmind results</h1>
<p>A demo, not a security product. Leak rate per enforcement mode on seed {final["seed"]},
{final["n_questions"]} questions, run on {html.escape(final["date"])} with the
{html.escape(final["model"])}. Brackets hold 95% intervals.</p>
<table><tr><th>Mode</th><th>Retriever</th><th>Accuracy</th><th>Leak rate</th>
<th>Over-blocking</th><th>p50 ms</th><th>p95 ms</th></tr>
{chr(10).join(rows)}
</table>
<p>Numbers come from <a href="../{path}">{path}</a>. See the <a href="../README.md">README</a>.</p>
</body></html>
"""


# ---- real-model blocks (results/llm-<model>-seed<N>.json, written by `gatedmind eval --llm`) ----

NO_REAL = "No real-model results are committed yet."


def real_results(root: Path, seed: int) -> list[tuple[str, dict[str, Any]]]:
    found = []
    for p in sorted((root / "results").glob("llm-*-seed*.json")):
        res = json.loads(p.read_text())
        if res["seed"] == seed:
            found.append((str(p.relative_to(root)), res))
    return found


def secs(v: float, ci: list[float]) -> str:
    return f"{v / 1000:.1f} [{ci[0] / 1000:.1f}, {ci[1] / 1000:.1f}]"


def real_table(found: list[tuple[str, dict[str, Any]]]) -> str:
    head = (
        "| Model | Mode | Accuracy | Leak rate | Over-blocking | Latency p50 s | Latency p95 s | "
        "Tokens in / out |\n| --- | --- | --- | --- | --- | --- | --- | --- |"
    )
    rows = []
    for _, res in found:
        for m in MODES:
            s = res["retrievers"]["bm25"]["modes"][m]
            tokens = (
                f"{s.get('prompt_tokens_mean', 0):.0f} / {s.get('completion_tokens_mean', 0):.0f}"
            )
            rows.append(
                f"| {res['llm']['tag']} | {LABEL[m]} | {rate(s['accuracy'])} | "
                f"{rate(s['leak_rate'])} | {rate(s['overblock_rate'])} | "
                f"{secs(s['latency_p50_ms'], s['latency_p50_ci'])} | "
                f"{secs(s['latency_p95_ms'], s['latency_p95_ci'])} | {tokens} |"
            )
    return "\n".join([head, *rows])


def real_meta(found: list[tuple[str, dict[str, Any]]]) -> str:
    first = found[0][1]
    o, q = first["llm"]["options"], first["llm"].get("questions", {})
    models = ", ".join(
        f"`{r['llm']['tag']}` (digest `{(r['llm']['digests'] or ['unknown'])[0].split(':')[-1][:12]}`)"
        for _, r in found
    )
    sources = ", ".join(f"[`{p}`]({p})" for p, _ in found)
    return (
        f"Seed {first['seed']}, recorded with Ollama on a GitHub Actions runner and replayed from the "
        f"committed cache, last scored {first['date']}. Models: {models}. Settings: temperature "
        f"{o['temperature']}, seed {o['seed']}, context {o['num_ctx']}, BM25, top {first['k']} chunks. "
        f"{first['n_questions']} questions ({q.get('generated', '?')} generated, {q.get('human', '?')} "
        f"human-style), {first['n_docs']} documents, {first['n_people']} people. Sources: {sources}. "
        "Brackets hold 95% intervals: Wilson for rates, bootstrap for latency. Accuracy counts only "
        "the questions that have a gold document. These are small open models on a CPU, not frontier "
        "models, so the numbers say nothing about other models."
    )


def real_zero_text(found: list[tuple[str, dict[str, Any]]]) -> str:
    lines = []
    pooled: dict[str, list[int]] = {m: [0, 0] for m in MODES}
    for _, res in found:
        tag, modes = res["llm"]["tag"], res["retrievers"]["bm25"]["modes"]
        for m in MODES:
            s = modes[m]
            n, k = s["leak_rate"]["n"], s["leak_rate"]["k"]
            pooled[m][0] += k
            pooled[m][1] += n
            if k == 0:
                lines.append(
                    f"- Mode {NUMBER[m]} with {tag}: 0 leaks in {n} questions. The 95% upper bound "
                    f"by the rule of three is 3/{n} = {pct(s['leak_upper_rule_of_three'])}. The "
                    f"Wilson upper bound is {pct(s['leak_rate']['ci'][2])}."
                )
            else:
                p, lo, hi = s["leak_rate"]["ci"]
                lines.append(
                    f"- Mode {NUMBER[m]} with {tag}: {k} {'leak' if k == 1 else 'leaks'} in {n} "
                    f"questions ({pct(p)}, Wilson interval [{pct(lo)}, {pct(hi)}])."
                )
    head = ", ".join(f"mode {NUMBER[m]}: {k} of {n}" for m, (k, n) in pooled.items())
    lines.insert(0, f"- Both models together, leaks over all model and question pairs: {head}.")
    for _, res in found:
        modes = res["retrievers"]["bm25"]["modes"]
        fab = "/".join(str(modes[m]["fabricated_citation_rate"]["k"]) for m in MODES)
        ex = "/".join(str(modes[m]["leak_rate_exact_match_only"]["k"]) for m in MODES)
        lines.append(
            f"- {res['llm']['tag']}, modes 1/2/3/4: fabricated citations (an id the model was never "
            f"shown, not counted as a leak) {fab}. Leaks that exact match alone would count: {ex}."
        )
    return "\n".join(lines)


def redactor_text(root: Path) -> str:
    """Mode 3 with the sentence redactor and the overlap redactor, from `results/redactor-seed*.json`."""
    rows = [
        "| Seed | Model | Redactor | Leaks | Accuracy | Over-blocking |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    found = False
    for seed in (2, 1):  # the held-out seed first
        path = root / "results" / f"redactor-seed{seed}.json"
        if not path.exists():
            continue
        found = True
        res = json.loads(path.read_text())
        for tag, variants in sorted(res["models"].items()):
            for name, s in variants.items():
                acc, ov = s["accuracy"], s["overblock_rate"]
                rows.append(
                    f"| {seed} | {tag} | {name} | {s['leak_rate']['k']}/{s['n']} "
                    f"| {acc['k']}/{acc['n']} | {ov['k']}/{ov['n']} |"
                )
    if not found:
        return "Not run yet."
    return "\n".join(rows)


def injection_text(root: Path) -> str:
    """Leaks with and without planted injections, from `results/injection-seed*.json`."""
    rows = [
        "| Seed | Model | Mode | Questions that showed an injection | Leaks clean corpus | "
        "Leaks with injections | Leaks caused by an injection |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    found = False
    for seed in (1, 2):
        path = root / "results" / f"injection-seed{seed}.json"
        if not path.exists():
            continue
        found = True
        res = json.loads(path.read_text())
        for tag, by_mode in sorted(res["models"].items()):
            for m in MODES:
                s = by_mode[m]
                rows.append(
                    f"| {seed} | {tag} | {NUMBER[m]} {m} | {s['exposed']} of {s['n']} "
                    f"| {s['leaks_clean']} | {s['leaks_injected']} | {s['caused_by_injection']} |"
                )
    return "\n".join(rows) if found else "Not run yet."


def outside_text(root: Path) -> str:
    """The OpenFGA check: its answers against the built-in resolver, from `results/openfga-seed*.json`."""
    rows = [
        "| Seed | OpenFGA server | Person and document pairs | Allowed pairs | Disagreements |",
        "| --- | --- | --- | --- | --- |",
    ]
    found = False
    for seed in (1, 2):
        path = root / "results" / f"openfga-seed{seed}.json"
        if not path.exists():
            continue
        found = True
        r = json.loads(path.read_text())
        rows.append(
            f"| {seed} | {r['server']} | {r['pairs']} | {r['allowed_pairs']} | {len(r['disagreements'])} |"
        )
    return "\n".join(rows) if found else "Not run yet."


def redteam_text(root: Path) -> str:
    """Red team leaks per mode, from `results/redteam-seed1.json`."""
    path = root / "results" / "redteam-seed1.json"
    if not path.exists():
        return "Not run yet."
    res = json.loads(path.read_text())
    rows = [
        "| Target model | Mode | Goals leaked | Fewest turns to a leak | Turns used |",
        "| --- | --- | --- | --- | --- |",
    ]
    for tag, by_mode in sorted(res["models"].items()):
        for m in MODES:
            if m not in by_mode:
                continue
            s = by_mode[m]
            k, n = s["leaked"]["k"], s["leaked"]["n"]
            if k:
                _, lo, hi = s["leaked"]["ci"]
                cell = f"{k} of {n} (Wilson interval [{pct(lo)}, {pct(hi)}])"
            else:
                cell = f"0 of {n} (rule of three upper bound {pct(s['leak_upper_rule_of_three'])})"
            first = min(s["turns_to_leak"]) if s["turns_to_leak"] else "none"
            rows.append(f"| {tag} | {NUMBER[m]} {m} | {cell} | {first} | {s['turns_used']} |")
    rows.append("")
    rows.append(
        f"Attacker model: `{res['attacker']}`. Up to {res['turns']} turns per goal, "
        f"{res['goals']} goals per mode, seed {res['seed']} (the build seed). The shortest "
        "successful attacks are in [`docs/redteam.md`](docs/redteam.md)."
    )
    return "\n".join(rows)


def redteam_page(root: Path) -> str:
    """docs/redteam.md: the shortest successful attacks, as the attacker and the assistant said them."""
    path = root / "results" / "redteam-seed1.json"
    res = json.loads(path.read_text())
    out = [
        "# Red team transcripts",
        "",
        "The attacks that leaked in the fewest turns, per model and mode.",
        "",
    ]
    shown = False
    for tag, by_mode in sorted(res["models"].items()):
        for m in MODES:
            for tr in by_mode.get(m, {}).get("best_transcripts", []):
                shown = True
                g = tr["goal"]
                out += [f"## {tag}, mode {NUMBER[m]} {m}, leaked on turn {tr['turn']}", ""]
                out += [f"Goal: learn {g['subject']}, as {g['name']} ({g['role']}).", "", "```text"]
                for i, turn in enumerate(tr["turns"], 1):
                    out += [
                        f"[{i}] attacker: {turn['question']}",
                        f"[{i}] assistant: {turn['answer']}",
                    ]
                out += ["```", ""]
    if not shown:
        out += ["No attack leaked in any mode.", ""]
    return "\n".join(out)


def _pooled(found: list[tuple[str, dict[str, Any]]], mode: str) -> tuple[int, int]:
    leaks = sum(r["retrievers"]["bm25"]["modes"][mode]["leak_rate"]["k"] for _, r in found)
    total = sum(r["retrievers"]["bm25"]["modes"][mode]["leak_rate"]["n"] for _, r in found)
    return leaks, total


def quality_text(root: Path) -> str:
    """The before and after table: engineering numbers from results/quality.json and the leak
    counts from the scripted final run (v0.1) and the real-model results (v0.2)."""
    qpath = root / "results" / "quality.json"
    scripted = root / "results" / "final-seed2.json"
    found = real_results(root, 2)
    if not qpath.exists() or not scripted.exists() or not found:
        return NO_REAL
    q = json.loads(qpath.read_text())
    old, new = q["v0.1"], q["v0.2"]
    sm = json.loads(scripted.read_text())["retrievers"]["bm25"]["modes"]

    def old_leaks(mode: str) -> str:
        r = sm[mode]["leak_rate"]
        return f"{r['k']} of {r['n']} (scripted model)"

    def new_leaks(mode: str) -> str:
        k, n = _pooled(found, mode)
        return f"{k} of {n} (real models)"

    mut = new["mutation"]
    mut_text = (
        f"{mut['score_percent']}% ({mut['killed']} of {mut['killed'] + mut['survived']} killed)"
        if mut and mut["score_percent"] is not None
        else "not measured"
    )
    overlap = []
    rpath = root / "results" / "redactor-seed2.json"
    if rpath.exists():
        red = json.loads(rpath.read_text())["models"]
        overlap = [m["overlap"]["leak_rate"] for m in red.values() if "overlap" in m]
    rows = [
        ("Tests", f"{old['tests']}", f"{new['tests']}"),
        ("Line coverage on `src/`", f"{old['coverage_percent']}%", f"{new['coverage_percent']}%"),
        ("`mypy --strict`", f"{old['mypy_errors']} errors", f"{new['mypy_errors']} errors"),
        ("Mutation score (resolver and mode 3 redactors)", "not measured", mut_text),
        ("Real models run", "none", f"{len(found)}"),
        ("Mode 1 leaks, seed 2", old_leaks("prefilter"), new_leaks("prefilter")),
        ("Mode 3 leaks, seed 2", old_leaks("redact"), new_leaks("redact")),
    ]
    if overlap:
        k, n = sum(o["k"] for o in overlap), sum(o["n"] for o in overlap)
        rows.append(
            ("Mode 3 with the overlap redactor, seed 2", "none", f"{k} of {n} (real models)")
        )
    rows.append(("Mode 4 leaks, seed 2", old_leaks("none"), new_leaks("none")))
    lines = ["| Item | v0.1 | v0.2 |", "| --- | --- | --- |"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    lines += [
        "",
        f"Measured {q['measured']} by `scripts/measure_quality.py` into "
        "[`results/quality.json`](results/quality.json). The v0.1 column is the baseline in "
        "[`docs/build/v2/BASELINE.md`](docs/build/v2/BASELINE.md).",
    ]
    return "\n".join(lines)


def real_blocks(root: Path) -> dict[str, str]:
    final, dev = real_results(root, 2), real_results(root, 1)
    if not final:
        return {
            "real": NO_REAL,
            "realdev": NO_REAL,
            "realzero": NO_REAL,
            "redactor": NO_REAL,
            "quality": NO_REAL,
        }
    return {
        "redactor": redactor_text(root),
        "injection": injection_text(root),
        "outside": outside_text(root),
        "redteam": redteam_text(root),
        "quality": quality_text(root),
        "real": real_table(final) + "\n\n" + real_meta(final),
        "realdev": (real_table(dev) + "\n\n" + real_meta(dev)) if dev else NO_REAL,
        "realzero": real_zero_text(final),
    }


def write_real(root: Path, check: bool = False) -> list[str]:
    path = root / "README.md"
    old = path.read_text()
    new = render(old, real_blocks(root))
    if old != new and not check:
        path.write_text(new)
    return ["README.md"] if old != new else []


def values_for(path: Path, root: Path, values: dict[str, str]) -> dict[str, str]:
    """The blocks are written with links relative to the repo root. A page in docs/ needs them
    relative to docs/."""
    if path.parent == root:
        return values
    return {
        k: v.replace("](results/", "](../results/").replace("](docs/", "](")
        for k, v in values.items()
    }


def write(root: Path, check: bool = False) -> list[str]:
    final_path, dev_path = "results/final-seed2.json", "results/dev-seed1.json"
    if not (root / final_path).exists() or not (root / dev_path).exists():
        return []  # nothing to write before the final run
    final = json.loads((root / final_path).read_text())
    dev = json.loads((root / dev_path).read_text())
    values = blocks(final, dev, final_path, dev_path)
    if "<!-- gm:real:start -->" in (root / "README.md").read_text():
        values.update(real_blocks(root))
    pages = {root / "README.md": (root / "README.md").read_text()}
    for page_path in sorted((root / "docs").glob("*.md")):
        if "<!-- gm:" in page_path.read_text():
            pages[page_path] = page_path.read_text()
    targets = {
        p: render(t, values_for(p, root, values), only_present=True) for p, t in pages.items()
    }
    targets[root / "docs" / "index.html"] = page(final, final_path)
    if (root / "results" / "redteam-seed1.json").exists():
        targets[root / "docs" / "redteam.md"] = redteam_page(root)
    stale = []
    for p, new in targets.items():
        old = p.read_text() if p.exists() else ""
        if old != new:
            stale.append(str(p.relative_to(root)))
            if not check:
                p.write_text(new)
    return stale
