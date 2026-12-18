# agent-memory-vault

[![test](https://github.com/volialabs/agent-memory-vault/actions/workflows/test.yml/badge.svg)](https://github.com/volialabs/agent-memory-vault/actions/workflows/test.yml)

A long-term memory for AI coding agents that is just a folder of markdown files.

## What it is

Each fact lives in its own file with a short frontmatter header. An `index.md` lists every
note in one line so an agent can read the whole catalogue at the start of a session without
reading every note. Notes point at each other with `[[wikilinks]]`. A small CLI, `memvault`,
adds notes, links them, searches them and checks the vault for rot.

```markdown
---
name: sourdough-starter
description: Feed 1:1:1 by weight twice a day; ready when it doubles in 4-6 h
type: howto
tags: [baking, bread]
updated: 2026-05-20
---

Keep the jar at 22-24C. Discard down to 50 g, then add 50 g flour and 50 g water.

Related: [[flour-types]], [[weekend-loaf-schedule]]
```

There is a ten-note example vault in [`examples/vault`](examples/vault) (bread, cooking and a
reading list).

## Why I built it

I work with coding agents every day across long-running projects, and every new session starts
from zero. Chat summaries lose the details that matter (which file, which flag, which decision
and why). I wanted memory that:

- I can read and fix by hand in any editor, and diff in git.
- An agent can load cheaply: the index first, single notes only when relevant.
- Tells me when it has gone wrong: links to notes that no longer exist, notes nobody links to,
  facts that have not been checked in months, two notes saying the same thing.

The one-fact-per-file rule is the part that made the biggest difference. Updating a fact means
editing one small file instead of hunting through a long running log, and an outdated note can
be deleted without touching anything else.

## How it works

```mermaid
flowchart LR
    subgraph vault["vault/ (plain files, in git)"]
        idx["index.md<br/>one line per note"]
        n1["note.md<br/>frontmatter + body"]
        n2["note.md"]
        n1 -- "[[wikilink]]" --> n2
    end
    cli["memvault CLI"] --> store
    store["store.py<br/>load / save / index"] --> vault
    store --> note["note.py<br/>parse + render frontmatter"]
    store --> links["links.py<br/>link graph"]
    links --> search["search.py<br/>BM25 + one-hop link boost"]
    links --> lint["lint.py<br/>broken, orphan, stale,<br/>duplicate, index drift"]
    agent["coding agent"] -- "reads index.md at start" --> idx
    agent -- "runs" --> cli
```

- `note.py` parses a deliberately small frontmatter subset: flat `key: value` pairs and
  `[a, b]` lists. It is not a YAML parser, and that is the point: the format stays simple
  enough that an agent never writes something the tool cannot read back.
- `links.py` builds the graph from `[[target]]`, `[[target|label]]` and `[[target#heading]]`.
- `search.py` scores notes with BM25. Name and description count double because they are what
  the index shows. Then every note gets a share (30% by default) of the best score among its
  linked neighbours. A search for "doubles" finds the starter note by text and also the bake
  schedule that links to it, which is usually what you wanted.
- `lint.py` reports, one line each: unparseable files, files whose name does not match their
  `name`, broken links, orphans, notes missing from the index, index entries with no note,
  notes older than `--max-age` days, and near-duplicates (3-word shingles, Jaccard >= 0.6).
- Writes are atomic (temp file + rename), so a crash mid-save never leaves half a note.

## Run it

Python 3.9+, no dependencies.

```sh
pip install -e .            # or run as: python -m memvault
memvault --vault examples/vault search starter
memvault --vault examples/vault lint --max-age 3650

memvault --vault ~/notes init
memvault --vault ~/notes add knife-angles -d "Whetstone at 15 degrees, finish on 6000" -t howto \
    --body "Ten strokes a side, then strop."
memvault --vault ~/notes link knife-angles cast-iron-care
memvault --vault ~/notes backlinks cast-iron-care
```

The search above prints the notes that match by text first, then the notes that only link to
them:

```text
  1.85  sourdough-starter
        Feed 1:1:1 by weight twice a day; ready when it doubles in 4-6 h
  1.54  flour-types
        Related: [[sourdough-starter]]
  1.40  weekend-loaf-schedule
        - Fri 21:00 build the levain from [[sourdough-starter]].
  0.33  pantry-staples  (via links)
        Dry goods and spices worth keeping stocked so dinner is never a shop run
  ...
```

`MEMVAULT_DIR` sets the default vault. `lint` exits 1 when it finds anything, so it can run in
CI or a pre-commit hook.

To use it with an agent, point its instructions file (for example `AGENTS.md`) at the vault:
read `index.md` at the start of each session, open a note only when its line looks relevant,
save one fact per note with `memvault add`, and update or delete a note when it turns out wrong.

## How it is tested

```sh
pip install -e ".[test]" && python3 -m pytest -q     # 34 tests, under a second
```

CI runs the same command on Python 3.9, 3.12 and 3.14.

| file | tests | what it checks |
|---|---|---|
| `tests/test_lint.py` | 7 | each kind of rot is reported (broken links, orphans, stale and undated notes, near-duplicates, index drift), and the example vault stays clean |
| `tests/test_store.py` | 6 | init, save without overwriting, loading a vault that has bad files, linking, the index grouped by type |
| `tests/test_search.py` | 6 | BM25 ranking and the one-hop link boost |
| `tests/test_note.py` | 5 | frontmatter survives a round trip, awkward values are quoted, bad notes give clear errors |
| `tests/test_links.py` | 3 | labels, headings and duplicate links, graph queries, self-links |
| `tests/test_cli.py` | 2 | the commands end to end, and errors as short messages |

## Limits

- Search is lexical. "bread" does not match "loaf" unless a note links the two. Embeddings would
  fix that at the cost of a dependency and an index to keep in sync; I have not needed it yet.
- Words inside a wikilink count as text, so `[[sourdough-starter]]` matches "starter".
- Everything is loaded into memory on each command and duplicate detection compares every
  pair. Fine for hundreds or a few thousand notes, not for much more.
- The vault is flat (no subfolders) and names must be unique, lowercase and dashed.
- Staleness is only the `updated` date. The tool cannot tell whether a fact is still true;
  it can only tell you which ones nobody has looked at in a while.

## License

MIT
