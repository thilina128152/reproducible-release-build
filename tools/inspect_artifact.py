#!/usr/bin/env python3
"""Look inside kathavan-api release artefacts.

  python tools/inspect_artifact.py ARTEFACT
      List the gzip header, both hashes and every member with its tar header fields.

  python tools/inspect_artifact.py ARTEFACT --show MEMBER
      Print one member as text, e.g. --show BUILD-INFO.json (the release folder
      prefix is optional).

  python tools/inspect_artifact.py --diff ARTEFACT_A ARTEFACT_B
      Explain every difference between two artefacts.

  python tools/inspect_artifact.py ARTEFACT --against FILE.sha256
      Compare the files inside the artefact with a sha256sum-style list of the
      files found on a server (lines: "<sha256>  /path/on/server/file").

Standard library only. Exit code 0 = OK / identical, 1 = differences found, 2 = usage error.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artifact_diff import compare, fmt_time, read_artifact, strip_prefix  # noqa: E402


def list_artifact(art):
    g = art["gzip"]
    print(f"file        {art['path']}")
    print(f"size        {art['size']} bytes")
    print(f"sha256      {art['sha256']}")
    print(f"tar sha256  {art['tar_sha256']}   (uncompressed tar stream)")
    if g:
        print(f"gzip header mtime={g['mtime']} ({fmt_time(g['mtime'])}) filename={g['filename']!r} os={g['os']}")
    else:
        print("gzip header (not gzip-compressed)")
    print(f"members     {len(art['members'])}")
    print()
    print(f"{'mode':<9} {'uid/gid':<9} {'uname/gname':<16} {'mtime (UTC)':<23} {'size':>7}  {'sha256':<12}  name")
    for m in art["members"]:
        owner = f"{m['uname'] or '-'}/{m['gname'] or '-'}"
        pax = "  [pax: " + ",".join(sorted(m["pax"])) + "]" if m["pax"] else ""
        print(f"{m['mode']:<9} {str(m['uid']) + '/' + str(m['gid']):<9} {owner:<16} "
              f"{fmt_time(m['mtime']):<23} {m['size']:>7}  {m['sha256'][:12]}  {m['name']}{pax}")


def show_member(art, wanted):
    for m in art["members"]:
        if m["name"] == wanted or strip_prefix(m["name"]) == wanted:
            sys.stdout.write(m["content"].decode("utf-8", errors="replace"))
            if not m["content"].endswith(b"\n"):
                print()
            return 0
    print(f"no member called {wanted!r}", file=sys.stderr)
    return 1


def load_sha256_list(path):
    entries = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line.strip() or line.startswith("#"):
                continue
            digest, _, name = line.partition(" ")
            entries[name.lstrip(" *")] = digest.lower()
    return entries


def against(art, list_path):
    server = load_sha256_list(list_path)
    if not server:
        print("the hash list is empty", file=sys.stderr)
        return 2
    prefix = os.path.commonpath(list(server)).replace("\\", "/").rstrip("/") + "/"
    server = {k[len(prefix):] if k.startswith(prefix) else k: v for k, v in server.items()}
    inside = {strip_prefix(m["name"]): m["sha256"] for m in art["members"] if m["type"] == "file"}
    same = sorted(k for k in inside if k in server and server[k] == inside[k])
    changed = sorted(k for k in inside if k in server and server[k] != inside[k])
    only_art = sorted(k for k in inside if k not in server)
    only_srv = sorted(k for k in server if k not in inside)
    print(f"server list  {list_path}  ({len(server)} files under {prefix})")
    print(f"artefact     {art['path']}  ({len(inside)} files)")
    print(f"same hash            {len(same)}")
    print(f"different hash       {len(changed)}")
    for k in changed:
        print(f"    {k}")
    print(f"only in artefact     {len(only_art)}")
    for k in only_art:
        print(f"    {k}")
    print(f"only on server       {len(only_srv)}")
    for k in only_srv:
        print(f"    {k}")
    ok = not changed and not only_art and not only_srv
    print("RESULT: MATCH" if ok else "RESULT: NO MATCH")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("artefact", nargs="?")
    p.add_argument("--diff", nargs=2, metavar=("A", "B"))
    p.add_argument("--show", metavar="MEMBER")
    p.add_argument("--against", metavar="FILE.sha256")
    args = p.parse_args(argv)

    if args.diff:
        a, b = (read_artifact(x) for x in args.diff)
        print(f"A  {a['path']}\n   sha256 {a['sha256']}")
        print(f"B  {b['path']}\n   sha256 {b['sha256']}")
        lines = compare(a, b)
        if not lines:
            print("RESULT: IDENTICAL")
            return 0
        print("RESULT: DIFFERENT")
        for line in lines:
            print("  - " + line if not line.startswith("    ") else line)
        return 1
    if not args.artefact:
        p.print_usage()
        return 2
    if not os.path.isfile(args.artefact):
        print(f"not found: {args.artefact}", file=sys.stderr)
        return 2
    art = read_artifact(args.artefact)
    if args.show:
        return show_member(art, args.show)
    if args.against:
        return against(art, args.against)
    list_artifact(art)
    return 0


if __name__ == "__main__":
    sys.exit(main())
