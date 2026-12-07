#!/usr/bin/env python3
"""Declaration-level ULE census over a multi-module JSONL dep graph.

First application: the verified GRH corpus (2026-12-07).

Input:  JSONL from ule_extract_multi.lean ({decl, module, deps} per line)
Output: liveness census — live/dead counts overall, by family, by module;
        dead-decl list for the trim phase.

Roots: the TARGET declarations (Main's five theorems for GRH), plus
        A1-policy note: aggressive (no attribute roots) in v1.
"""
import json, sys, argparse
from collections import defaultdict, deque


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--target", action="append", default=[], required=False)
    ap.add_argument("--out-dead", help="write dead decl list here")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    deps = {}
    mod_of = {}
    with open(args.jsonl) as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            deps[r["decl"]] = r["deps"]
            mod_of[r["decl"]] = r.get("module", "?")

    # BFS from targets:
    live = set()
    q = deque(t for t in args.target if t in deps)
    missing = [t for t in args.target if t not in deps]
    for t in q:
        live.add(t)
    while q:
        n = q.popleft()
        for d in deps.get(n, []):
            if d not in live and d in deps:
                live.add(d)
                q.append(d)

    universe = set(deps)
    dead = universe - live

    def fam(m):
        return m.split(".")[0]

    fam_tot = defaultdict(int)
    fam_dead = defaultdict(int)
    for d in universe:
        fam_tot[fam(mod_of[d])] += 1
        if d in dead:
            fam_dead[fam(mod_of[d])] += 1

    if args.json:
        print(json.dumps(dict(
            universe=len(universe), live=len(live), dead=len(dead),
            missing_targets=missing,
            by_family={k: dict(total=fam_tot[k], dead=fam_dead[k])
                       for k in sorted(fam_tot)})))
    else:
        print(f"universe: {len(universe):,} public declarations")
        print(f"live:     {len(live):,} ({100*len(live)/len(universe):.1f}%)")
        print(f"dead:     {len(dead):,} ({100*len(dead)/len(universe):.1f}%)")
        if missing:
            print(f"MISSING TARGETS: {missing}")
        print("\nby family (dead/total):")
        for k in sorted(fam_tot, key=lambda k: -fam_dead[k]):
            print(f"  {fam_dead[k]:8,} / {fam_tot[k]:9,}  {k}")

    if args.out_dead:
        with open(args.out_dead, "w") as f:
            for d in sorted(dead):
                f.write(f"{mod_of[d]}\t{d}\n")
        print(f"\ndead list -> {args.out_dead}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
