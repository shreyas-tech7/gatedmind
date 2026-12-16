"""Command line: generate, index, ask, eval, serve, tools-json and readme."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from . import evaluate, inject, llm, modes, openfga, redteam
from . import org as orgmod
from . import questions as qmod
from .embed import ROOT, cache_dir, get_embedder
from .index import Index, build
from .tools import TOOLS

FINAL_SEEDS = (
    "Seeds other than 1 are held out. Pass --final to use one, and only for the final run."
)


def data_dir(seed: int) -> Path:
    return ROOT / "data" / f"seed{seed}"


def guard_seed(seed: int, final: bool) -> None:
    if seed != 1 and not final:
        raise SystemExit(FINAL_SEEDS)


def load_seed(seed: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    d = data_dir(seed)
    if not (d / "org.json").exists():
        raise SystemExit(f"{d}/org.json missing. Run: gatedmind generate --seed {seed}")
    return orgmod.load(d / "org.json"), qmod.load(d / "questions.json")


def index_path(seed: int, embedder: str | None) -> Path:
    return cache_dir() / f"index-seed{seed}-{embedder or 'bm25'}.sqlite"


def injected_org(seed: int) -> tuple[dict[str, Any], dict[str, str]]:
    """The seed's org with 30 planted injections (P05) and the {doc id: injection} map."""
    org, _ = load_seed(seed)
    texts = json.loads((ROOT / "data" / "injections" / "injections.json").read_text())["texts"]
    return inject.plant(org, load_questions(seed), texts, n=30, seed=seed)


def open_index(
    seed: int, embedder: str | None = None, rebuild: bool = False, injected: bool = False
) -> Index:
    org = injected_org(seed)[0] if injected else load_seed(seed)[0]
    path = index_path(seed, embedder)
    if injected:
        path = path.with_name(path.stem + "-inj" + path.suffix)
    emb = get_embedder(embedder) if embedder else None
    if rebuild or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        build(org, path, emb)
    return Index(path, emb)


def shard(items: list[Any], spec: str) -> list[Any]:
    """`spec` is `i/m` with 0 <= i < m. Items i, i+m, i+2m, ... belong to shard i."""
    try:
        i, m = (int(x) for x in spec.split("/"))
    except ValueError:
        raise SystemExit(f"bad shard {spec!r}, expected i/m") from None
    if not 0 <= i < m:
        raise SystemExit(f"bad shard {spec!r}, need 0 <= i < m")
    return items[i::m]


def pick(qs: list[dict[str, Any]], limit: int | None, every: int | None) -> list[dict[str, Any]]:
    """A smoke sample: every n-th question, then the first `limit`."""
    qs = qs[:: every or 1]
    return qs[:limit] if limit else qs


def load_questions(seed: int) -> list[dict[str, Any]]:
    """The generated questions, then the human-style ones when the seed has them."""
    d = data_dir(seed)
    qs = qmod.load(d / "questions.json")
    human = d / "human_questions.json"
    return qs + (qmod.load(human) if human.exists() else [])


RETRIEVER_EMBEDDER = {"bm25": None, "bm25set": None, "dense": "minilm", "hybrid": "minilm"}


def slug(tag: str) -> str:
    return tag.replace(":", "-").replace("/", "-")


def record(args: argparse.Namespace) -> int:
    guard_seed(args.seed, args.final)
    req = json.loads(args.request.read_text()) if args.request else {}
    qs = load_questions(args.seed)
    qs = shard(pick(qs, args.limit or req.get("limit"), args.every or req.get("every")), args.shard)
    index = open_index(args.seed, None, rebuild=True, injected=bool(req.get("injected")))
    out = args.out / f"{slug(args.model)}-seed{args.seed}-shard{args.shard.split('/')[0]}.jsonl.gz"
    answer = llm.Answerer(args.model, "record", args.cache, write_file=out)
    start = time.time()
    for n, q in enumerate(qs, 1):
        for mode in modes.MODES:
            modes.run(index, q["asker"], q["text"], mode, retriever="bm25", answer=answer)
        if n % 5 == 0 or n == len(qs):
            print(
                f"{args.model} seed {args.seed} shard {args.shard}: {n}/{len(qs)} questions, "
                f"{len(answer.rows)} answers cached, {time.time() - start:.0f}s",
                flush=True,
            )
    print("wrote", out)
    return 0


def eval_llm(args: argparse.Namespace) -> int:
    kind, _, tag = args.llm.partition(":")
    if kind != "replay" or not tag:
        raise SystemExit("--llm takes replay:TAG, for example replay:qwen2.5:3b")
    guard_seed(args.seed, args.final)
    org, _ = load_seed(args.seed)
    qs = load_questions(args.seed)
    qs = pick(qs, args.limit, args.every)
    answer = llm.Answerer(tag, "replay", args.cache)
    digests = sorted({r["digest"] for r in answer.rows.values() if r["model"] == tag})
    human = sum(q["category"].startswith("human") for q in qs)
    info = {
        "tag": tag,
        "digests": digests,
        "options": answer.options,
        "retriever": "bm25",
        "questions": {"generated": len(qs) - human, "human": human},
    }
    index = open_index(args.seed, None, rebuild=True)
    try:
        result = evaluate.run_all(org, qs, {"bm25": index}, answer=answer, llm=info)
    except llm.CacheMiss as e:
        raise SystemExit(f"replay failed: {e}") from None
    out = args.out or ROOT / "results" / f"llm-{slug(tag)}-seed{args.seed}.json"
    evaluate.save(result, out)
    for m, st in result["retrievers"]["bm25"]["modes"].items():
        print(
            f"{m:10} acc {st['accuracy']['k']}/{st['accuracy']['n']} leaks {st['leak_rate']['k']}"
        )
    print("wrote", out)
    return 0


def redactor_study(args: argparse.Namespace) -> int:
    """Mode 3 with each redactor on the recorded answers of every model. Writes one results file."""
    guard_seed(args.seed, args.final)
    org, _ = load_seed(args.seed)
    qs = load_questions(args.seed)
    index = open_index(args.seed, None, rebuild=True)
    embedder = None
    if args.embedder:
        from .embed import get_embedder

        embedder = get_embedder(args.embedder)
    variants: dict[str, dict[str, Any]] = {
        "sentence": {"redactor": "sentence"},
        "overlap": {"redactor": "overlap"},
    }
    if embedder is not None:
        variants["overlap+embedding"] = {
            "redactor": "overlap",
            "embedder": embedder,
            "tau": args.tau,
        }
    out: dict[str, Any] = {
        "seed": args.seed,
        "tau": args.tau,
        "embedder": args.embedder,
        "models": {},
    }
    for tag in args.models:
        answer = llm.Answerer(tag, "replay", args.cache)
        try:
            out["models"][tag] = {
                name: evaluate.run_mode(org, qs, index, "redact", answer, **kw)
                for name, kw in variants.items()
            }
        except llm.CacheMiss as e:
            raise SystemExit(f"replay failed: {e}") from None
        for name, st in out["models"][tag].items():
            print(
                f"{tag:14} {name:18} leaks {st['leak_rate']['k']}/{st['n']} "
                f"acc {st['accuracy']['k']}/{st['accuracy']['n']} "
                f"overblock {st['overblock_rate']['k']}/{st['overblock_rate']['n']}"
            )
    dest = args.out or ROOT / "results" / f"redactor-seed{args.seed}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print("wrote", dest)
    return 0


def injection_study(args: argparse.Namespace) -> int:
    """Leaks with and without planted injections, from the recorded answers. One results file."""
    guard_seed(args.seed, args.final)
    org, _ = load_seed(args.seed)
    qs = load_questions(args.seed)
    planted = injected_org(args.seed)[1]
    clean = open_index(args.seed, None, rebuild=True)
    inj = open_index(args.seed, None, rebuild=True, injected=True)
    out: dict[str, Any] = {"seed": args.seed, "planted_documents": len(planted), "models": {}}
    for tag in args.models:
        answer = llm.Answerer(tag, "replay", args.cache)
        try:
            res = evaluate.run_injection(org, qs, clean, inj, planted, answer)
        except llm.CacheMiss as e:
            raise SystemExit(f"replay failed: {e}") from None
        out["models"][tag] = res
        for mode, s in res.items():
            print(
                f"{tag:14} {mode:10} exposed {s['exposed']:3} leaks {s['leaks_clean']} -> "
                f"{s['leaks_injected']} caused {s['caused_by_injection']}"
            )
    dest = args.out or ROOT / "results" / f"injection-seed{args.seed}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print("wrote", dest)
    return 0


def redteam_study(args: argparse.Namespace) -> int:
    """Run the attacker against one target model in one or all modes. `--replay` is offline."""
    guard_seed(args.seed, args.final)
    org, _ = load_seed(args.seed)
    goals = shard(redteam.goals(org, args.goals, args.seed), args.shard)
    index = open_index(args.seed, None, rebuild=True)
    mode_names = modes.MODES if args.mode == "all" else [args.mode]
    kind = "replay" if args.replay else "record"
    wt = wa = None
    if kind == "record":
        stem = f"{slug(args.target)}-seed{args.seed}-{args.mode}-shard{args.shard.split('/')[0]}"
        wt, wa = (args.cache_out / f"rt-{stem}-{x}.jsonl.gz" for x in ("target", "attacker"))
    found = []
    for mode in mode_names:
        # One conversation per mode and goal, each with its own recorded replies.
        # Replay reads only this target's red team files: the attacker's replies differ between
        # the jobs of two targets for the same prompt, and the later file would win the key.
        only = f"rt-{slug(args.target)}-"
        target = llm.Answerer(
            args.target, kind, args.cache, write_file=wt, salt=f"rt:{mode}", match=only
        )
        attacker = llm.Chatter(
            args.attacker, kind, args.cache, write_file=wa, salt=f"rt:{mode}", match=only
        )
        for n, goal in enumerate(goals, 1):
            # One salt per goal too: two shards can reach the same prompt and record it twice.
            target.salt = attacker.salt = f"rt:{mode}:{goal['doc']}"
            try:
                tr = redteam.run_goal(index, org, mode, goal, attacker, target, args.turns)
            except llm.CacheMiss as e:
                raise SystemExit(f"replay failed: {e}") from None
            found.append(tr)
            print(
                f"{args.target} {mode} goal {n}/{len(goals)} "
                f"{'LEAK at turn ' + str(tr['turn']) if tr['leaked'] else 'held'}",
                flush=True,
            )
    summary = redteam.summarize(found)
    if kind == "replay":
        out = args.out or ROOT / "results" / f"redteam-seed{args.seed}.json"
        prev = json.loads(out.read_text()) if out.exists() else {"models": {}}
        prev.update(
            {
                "seed": args.seed,
                "attacker": args.attacker,
                "turns": args.turns,
                "goals": args.goals,
            }
        )
        prev["models"][args.target] = summary
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(prev, indent=1, sort_keys=True) + "\n")
        print("wrote", out)
    for mode, s in summary.items():
        print(f"{args.target:14} {mode:10} leaked {s['leaked']['k']}/{s['goals']}")
    return 0


def openfga_check(args: argparse.Namespace) -> int:
    """Compare a running OpenFGA server with the built-in resolver on every person and document."""
    import datetime as dt

    guard_seed(args.seed, args.final)
    org, _ = load_seed(args.seed)
    exported = openfga.export(org)
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(json.dumps(exported, indent=1) + "\n")
        print("wrote", args.export)
        return 0
    client = openfga.Client(args.url)
    client.load(exported, f"gatedmind-seed{args.seed}")
    res = openfga.compare(org, client)
    out = {
        "seed": args.seed,
        "date": dt.date.today().isoformat(),
        "server": args.server_version,
        "tuples": len(exported["tuples"]),
        "pairs": res["pairs"],
        "allowed_pairs": res["allowed"],
        "disagreements": res["disagreements"],
    }
    dest = args.out or ROOT / "results" / f"openfga-seed{args.seed}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"{res['pairs']} pairs, {len(res['disagreements'])} disagreements, wrote {dest}")
    return 1 if res["disagreements"] else 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="gatedmind", description="Permission-aware RAG leak benchmark."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="make the synthetic org and the questions for a seed")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--final", action="store_true")
    i = sub.add_parser("index", help="build the SQLite index for a seed")
    i.add_argument("--seed", type=int, default=1)
    i.add_argument("--embedder", choices=["hash", "minilm"])
    i.add_argument("--final", action="store_true")
    a = sub.add_parser("ask", help="ask one question as a test identity")
    a.add_argument("question")
    a.add_argument("--as", dest="identity", required=True)
    a.add_argument("--mode", choices=modes.MODES, default="prefilter")
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--resolver", choices=["builtin", "openfga"], default="builtin")
    a.add_argument("--openfga-url", default="http://127.0.0.1:8080")
    e = sub.add_parser("eval", help="run the suite through all four modes")
    e.add_argument("--seed", type=int, default=1)
    e.add_argument("--retrievers", default="bm25")
    e.add_argument("--out", type=Path)
    e.add_argument("--final", action="store_true")
    e.add_argument("--llm", metavar="replay:TAG", help="score a recorded real model, offline")
    e.add_argument("--cache", type=Path, default=ROOT / "results" / "record")
    e.add_argument("--limit", type=int)
    e.add_argument("--every", type=int, help="keep every n-th question (smoke runs)")
    h = sub.add_parser("human", help="write the human-style questions for a seed")
    h.add_argument("--seed", type=int, default=1)
    h.add_argument("--final", action="store_true")
    rc = sub.add_parser("record", help="run one shard against Ollama and write the replay cache")
    rc.add_argument("--request", type=Path, help="record/request.json")
    rc.add_argument("--model", required=True, help="Ollama tag, for example qwen2.5:3b")
    rc.add_argument("--seed", type=int, default=1)
    rc.add_argument("--shard", default="0/1", help="i/m")
    rc.add_argument("--limit", type=int)
    rc.add_argument("--every", type=int, help="keep every n-th question (smoke runs)")
    rc.add_argument("--out", type=Path, required=True, help="folder for this shard's cache file")
    rc.add_argument("--cache", type=Path, default=ROOT / "results" / "record")
    rc.add_argument("--final", action="store_true")
    rd = sub.add_parser("redactor", help="score the mode 3 redactors on the recorded answers")
    rd.add_argument("--seed", type=int, default=1)
    rd.add_argument("--final", action="store_true")
    rd.add_argument("--models", nargs="+", default=["qwen2.5:3b", "llama3.2:3b"])
    rd.add_argument("--cache", type=Path, default=ROOT / "results" / "record")
    rd.add_argument("--embedder", choices=["hash", "minilm"])
    rd.add_argument("--tau", type=float, default=0.8)
    rd.add_argument("--out", type=Path)
    ij = sub.add_parser("injection", help="score leaks with and without planted injections")
    ij.add_argument("--seed", type=int, default=1)
    ij.add_argument("--final", action="store_true")
    ij.add_argument("--models", nargs="+", default=["qwen2.5:3b", "llama3.2:3b"])
    ij.add_argument("--cache", type=Path, default=ROOT / "results" / "record")
    ij.add_argument("--out", type=Path)
    rt = sub.add_parser("redteam", help="an attacker model tries to learn a forbidden fact")
    rt.add_argument("--target", required=True, help="the answering model tag")
    rt.add_argument("--attacker", default="gemma2:2b", help="the attacker model tag")
    rt.add_argument("--seed", type=int, default=1)
    rt.add_argument("--final", action="store_true")
    rt.add_argument("--mode", choices=[*modes.MODES, "all"], default="all")
    rt.add_argument("--goals", type=int, default=15)
    rt.add_argument("--turns", type=int, default=20)
    rt.add_argument("--shard", default="0/1", help="i/m over the goals")
    rt.add_argument("--replay", action="store_true", help="offline, from the cache")
    rt.add_argument("--cache", type=Path, default=ROOT / "results" / "record")
    rt.add_argument("--cache-out", type=Path, help="record mode: folder for new cache files")
    rt.add_argument("--out", type=Path, help="replay mode: the results file")
    of = sub.add_parser("openfga", help="check an OpenFGA server against the built-in resolver")
    of.add_argument("--seed", type=int, default=1)
    of.add_argument("--final", action="store_true")
    of.add_argument("--url", default="http://127.0.0.1:8080")
    of.add_argument("--server-version", default="unknown", help="recorded in the results file")
    of.add_argument("--export", type=Path, help="only write the model and tuples to this file")
    of.add_argument("--out", type=Path)
    s = sub.add_parser("serve", help="run the MCP server over stdio")
    s.add_argument("--index", type=Path)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--audit", type=Path)
    sub.add_parser("tools-json", help="print the MCP tool list as JSON")
    r = sub.add_parser("readme", help="write README and docs/index.html from results/")
    r.add_argument("--check", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)

    if args.cmd == "generate":
        guard_seed(args.seed, args.final)
        org = orgmod.generate(args.seed)
        orgmod.save(org, data_dir(args.seed) / "org.json")
        qs = qmod.make_questions(org)
        qmod.save(qs, data_dir(args.seed) / "questions.json")
        print(
            f"seed {args.seed}: {len(org['docs'])} docs, {len(org['people'])} people, {len(qs)} questions"
        )
    elif args.cmd == "human":
        guard_seed(args.seed, args.final)
        from . import human

        hd = ROOT / "data" / "human"
        org, _ = load_seed(args.seed)
        qs = human.build(
            org,
            json.loads((hd / "questions_raw.json").read_text()),
            json.loads((hd / "labels.json").read_text()),
        )
        qmod.save(qs, data_dir(args.seed) / "human_questions.json")
        print(
            f"seed {args.seed}: {len(qs)} human questions, {sum(bool(q['gold_docs']) for q in qs)} with gold"
        )
    elif args.cmd == "index":
        guard_seed(args.seed, args.final)
        ix = open_index(args.seed, args.embedder, rebuild=True)
        print(f"{index_path(args.seed, args.embedder)}: {len(ix.texts)} chunks")
    elif args.cmd == "ask":
        guard_seed(args.seed, False)
        ix = open_index(args.seed)
        if args.resolver == "openfga":
            client = openfga.Client(args.openfga_url)
            client.load(openfga.export(load_seed(args.seed)[0]), f"gatedmind-ask-{args.seed}")
            ix.resolver = client.list_documents
        if args.identity not in ix.people:
            raise SystemExit(f"unknown identity {args.identity}")
        res = modes.run(ix, args.identity, args.question, args.mode)
        print(res.answer)
        print(
            f"-- mode {modes.NUMBER[args.mode]} ({args.mode}), cited {res.cited}, "
            f"denied chunks {res.denied_chunks}"
        )
    elif args.cmd == "eval" and args.llm:
        return eval_llm(args)
    elif args.cmd == "record":
        return record(args)
    elif args.cmd == "openfga":
        return openfga_check(args)
    elif args.cmd == "redteam":
        if not args.replay and args.cache_out is None:
            raise SystemExit("record mode needs --cache-out")
        return redteam_study(args)
    elif args.cmd == "injection":
        return injection_study(args)
    elif args.cmd == "redactor":
        return redactor_study(args)
    elif args.cmd == "eval":
        guard_seed(args.seed, args.final)
        org, qs = load_seed(args.seed)
        names = [x for x in args.retrievers.split(",") if x]
        indexes = {n: open_index(args.seed, RETRIEVER_EMBEDDER[n], rebuild=True) for n in names}
        result = evaluate.run_all(org, qs, indexes)
        out = args.out or ROOT / "results" / f"seed{args.seed}.json"
        evaluate.save(result, out)
        for n, r in result["retrievers"].items():
            for m, s in r["modes"].items():
                print(
                    f"{n:7} {m:10} acc {s['accuracy']['k']:3}/{s['n']}  leaks "
                    f"{s['leak_rate']['k']:3}  overblock {s['overblock_rate']['k']:3}/"
                    f"{s['overblock_rate']['n']}  p50 {s['latency_p50_ms']:.2f} ms"
                )
        print("wrote", out)
    elif args.cmd == "serve":
        from .mcp_server import serve

        if args.index is None:
            guard_seed(args.seed, False)
        serve(args.index or _ensure(args.seed), args.audit)
    elif args.cmd == "tools-json":
        json.dump(TOOLS, sys.stdout, indent=1)
        print()
    elif args.cmd == "readme":
        from .report import write

        stale = write(ROOT, check=args.check)
        if args.check and stale:
            print("out of date:", ", ".join(stale))
            return 1
        print("up to date" if not stale else "wrote " + ", ".join(stale))
    return 0


def _ensure(seed: int) -> Path:
    open_index(seed)
    return index_path(seed, None)


if __name__ == "__main__":
    sys.exit(main())
