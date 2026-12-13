from __future__ import annotations

import argparse
import os
import sys
from typing import Optional, Sequence

from .links import LinkGraph
from .lint import lint
from .note import NOTE_TYPES, Note, NoteError
from .search import SearchIndex
from .store import Vault


def _vault(args: argparse.Namespace) -> Vault:
    return Vault(args.vault)


def cmd_init(args: argparse.Namespace) -> int:
    vault = Vault.init(args.vault)
    print(f"vault ready at {vault.root}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    body = args.body if args.body is not None else ("" if sys.stdin.isatty() else sys.stdin.read())
    note = Note(name=args.name, description=args.description, type=args.type, tags=args.tag or [], body=body)
    vault = _vault(args)
    path = vault.save(note, overwrite=args.force)
    vault.write_index()
    print(path)
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    hits = SearchIndex(_vault(args).notes().values()).search(" ".join(args.query), limit=args.limit)
    if not hits:
        print("no matches", file=sys.stderr)
        return 1
    for hit in hits:
        via = "  (via links)" if hit.text_score == 0 else ""
        print(f"{hit.score:6.2f}  {hit.name}{via}\n        {hit.snippet}")
    return 0


def cmd_link(args: argparse.Namespace) -> int:
    vault = _vault(args)
    if not vault.path_for(args.dst).exists():
        print(f"warning: {args.dst} does not exist yet; lint will report a broken link", file=sys.stderr)
    added = vault.link(args.src, args.dst)
    print(f"linked {args.src} -> {args.dst}" if added else "link already present")
    return 0


def cmd_backlinks(args: argparse.Namespace) -> int:
    graph = LinkGraph(_vault(args).notes().values())
    for name in graph.backlinks(args.name):
        print(name)
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    print(_vault(args).write_index())
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    issues = lint(_vault(args), max_age_days=args.max_age, dup_threshold=args.dup_threshold)
    for issue in issues:
        print(issue)
    print(f"{len(issues)} issue(s)", file=sys.stderr)
    return 1 if issues else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="memvault", description="File-based long-term memory for coding agents.")
    parser.add_argument(
        "--vault",
        default=os.environ.get("MEMVAULT_DIR", "."),
        help="vault directory (default: $MEMVAULT_DIR or the current directory)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create a vault with an empty index").set_defaults(func=cmd_init)

    add = sub.add_parser("add", help="add a note (body from --body or stdin)")
    add.add_argument("name")
    add.add_argument("-d", "--description", required=True)
    add.add_argument("-t", "--type", default="fact", choices=NOTE_TYPES)
    add.add_argument("--tag", action="append")
    add.add_argument("--body")
    add.add_argument("-f", "--force", action="store_true", help="replace an existing note")
    add.set_defaults(func=cmd_add)

    search = sub.add_parser("search", help="full-text search with link-graph boost")
    search.add_argument("query", nargs="+")
    search.add_argument("-n", "--limit", type=int, default=8)
    search.set_defaults(func=cmd_search)

    link = sub.add_parser("link", help="add [[dst]] to the Related line of src")
    link.add_argument("src")
    link.add_argument("dst")
    link.set_defaults(func=cmd_link)

    back = sub.add_parser("backlinks", help="notes that link to NAME")
    back.add_argument("name")
    back.set_defaults(func=cmd_backlinks)

    sub.add_parser("index", help="regenerate index.md").set_defaults(func=cmd_index)

    lnt = sub.add_parser("lint", help="broken links, orphans, stale notes, duplicates, index drift")
    lnt.add_argument("--max-age", type=int, default=180, metavar="DAYS")
    lnt.add_argument("--dup-threshold", type=float, default=0.6)
    lnt.set_defaults(func=cmd_lint)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (NoteError, FileExistsError, KeyError) as exc:
        message = f"no note named {exc.args[0]!r}" if isinstance(exc, KeyError) else str(exc)
        print(f"memvault: {message}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
