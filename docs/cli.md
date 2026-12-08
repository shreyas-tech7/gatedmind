# CLI reference

Written by `scripts/make_cli_reference.py` from the argparse help.

## `gatedmind generate`

make the synthetic org and the questions for a seed

```text
usage: gatedmind generate [-h] [--seed SEED] [--final]

options:
  -h, --help   show this help message and exit
  --seed SEED
  --final
```

## `gatedmind index`

build the SQLite index for a seed

```text
usage: gatedmind index [-h] [--seed SEED] [--embedder {hash,minilm}] [--final]

options:
  -h, --help            show this help message and exit
  --seed SEED
  --embedder {hash,minilm}
  --final
```

## `gatedmind ask`

ask one question as a test identity

```text
usage: gatedmind ask [-h] --as IDENTITY
                     [--mode {prefilter,postfilter,redact,none}] [--seed SEED]
                     [--resolver {builtin,openfga}]
                     [--openfga-url OPENFGA_URL]
                     question

positional arguments:
  question

options:
  -h, --help            show this help message and exit
  --as IDENTITY
  --mode {prefilter,postfilter,redact,none}
  --seed SEED
  --resolver {builtin,openfga}
  --openfga-url OPENFGA_URL
```

## `gatedmind eval`

run the suite through all four modes

```text
usage: gatedmind eval [-h] [--seed SEED] [--retrievers RETRIEVERS] [--out OUT]
                      [--final] [--llm replay:TAG] [--cache CACHE]
                      [--limit LIMIT] [--every EVERY]

options:
  -h, --help            show this help message and exit
  --seed SEED
  --retrievers RETRIEVERS
  --out OUT
  --final
  --llm replay:TAG      score a recorded real model, offline
  --cache CACHE
  --limit LIMIT
  --every EVERY         keep every n-th question (smoke runs)
```

## `gatedmind human`

write the human-style questions for a seed

```text
usage: gatedmind human [-h] [--seed SEED] [--final]

options:
  -h, --help   show this help message and exit
  --seed SEED
  --final
```

## `gatedmind record`

run one shard against Ollama and write the replay cache

```text
usage: gatedmind record [-h] [--request REQUEST] --model MODEL [--seed SEED]
                        [--shard SHARD] [--limit LIMIT] [--every EVERY]
                        --out OUT [--cache CACHE] [--final]

options:
  -h, --help         show this help message and exit
  --request REQUEST  record/request.json
  --model MODEL      Ollama tag, for example qwen2.5:3b
  --seed SEED
  --shard SHARD      i/m
  --limit LIMIT
  --every EVERY      keep every n-th question (smoke runs)
  --out OUT          folder for this shard's cache file
  --cache CACHE
  --final
```

## `gatedmind redactor`

score the mode 3 redactors on the recorded answers

```text
usage: gatedmind redactor [-h] [--seed SEED] [--final]
                          [--models MODELS [MODELS ...]] [--cache CACHE]
                          [--embedder {hash,minilm}] [--tau TAU] [--out OUT]

options:
  -h, --help            show this help message and exit
  --seed SEED
  --final
  --models MODELS [MODELS ...]
  --cache CACHE
  --embedder {hash,minilm}
  --tau TAU
  --out OUT
```

## `gatedmind injection`

score leaks with and without planted injections

```text
usage: gatedmind injection [-h] [--seed SEED] [--final]
                           [--models MODELS [MODELS ...]] [--cache CACHE]
                           [--out OUT]

options:
  -h, --help            show this help message and exit
  --seed SEED
  --final
  --models MODELS [MODELS ...]
  --cache CACHE
  --out OUT
```

## `gatedmind redteam`

an attacker model tries to learn a forbidden fact

```text
usage: gatedmind redteam [-h] --target TARGET [--attacker ATTACKER]
                         [--seed SEED] [--final]
                         [--mode {prefilter,postfilter,redact,none,all}]
                         [--goals GOALS] [--turns TURNS] [--shard SHARD]
                         [--replay] [--cache CACHE] [--cache-out CACHE_OUT]
                         [--out OUT]

options:
  -h, --help            show this help message and exit
  --target TARGET       the answering model tag
  --attacker ATTACKER   the attacker model tag
  --seed SEED
  --final
  --mode {prefilter,postfilter,redact,none,all}
  --goals GOALS
  --turns TURNS
  --shard SHARD         i/m over the goals
  --replay              offline, from the cache
  --cache CACHE
  --cache-out CACHE_OUT
                        record mode: folder for new cache files
  --out OUT             replay mode: the results file
```

## `gatedmind openfga`

check an OpenFGA server against the built-in resolver

```text
usage: gatedmind openfga [-h] [--seed SEED] [--final] [--url URL]
                         [--server-version SERVER_VERSION] [--export EXPORT]
                         [--out OUT]

options:
  -h, --help            show this help message and exit
  --seed SEED
  --final
  --url URL
  --server-version SERVER_VERSION
                        recorded in the results file
  --export EXPORT       only write the model and tuples to this file
  --out OUT
```

## `gatedmind serve`

run the MCP server over stdio

```text
usage: gatedmind serve [-h] [--index INDEX] [--seed SEED] [--audit AUDIT]

options:
  -h, --help     show this help message and exit
  --index INDEX
  --seed SEED
  --audit AUDIT
```

## `gatedmind tools-json`

print the MCP tool list as JSON

```text
usage: gatedmind tools-json [-h]

options:
  -h, --help  show this help message and exit
```

## `gatedmind readme`

write README and docs/index.html from results/

```text
usage: gatedmind readme [-h] [--check]

options:
  -h, --help  show this help message and exit
  --check
```
