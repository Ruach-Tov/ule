#!/usr/bin/env python3
"""shared_core_census.py — mechanically derive the GRH→abc shared core.

Ruach Tov Collective, 2026-12-09.

Inputs:
  1. grh_deps.jsonl        — declaration-level dependency graph of
     Alpöge's grh-lean corpus (one JSON object per public declaration:
     {"decl": name, "module": path, "deps": [names]}), extracted from
     the VERIFIED build artifacts (every olean byte-identical to
     Sutherland's MIT manifest) via Lean's Environment API
     (getUsedConstants over kernel-elaborated terms, expanded through
     module-internal auxiliaries).
  2. grh_dead_decls.tsv    — the "dead set": declarations unreachable
     from Main's five GRH theorems (BFS over grh_deps.jsonl).
  3. statements_only/      — Alpöge's 41 statement files (Dec 7 2026,
     alpo.ge/statements_only.tar.gz).

Method:
  A. Extract every declared name from the 41 statement files
     (def/theorem/structure/abbrev/class).
  B. Match grh-lean declarations by DISTINCTIVE final name component
     (length > 6, to suppress generic collisions like 'Complete').
     The statement files import only Mathlib — the connection to
     grh-lean is re-stated machinery, not imports — so name matching
     is the available signal (cf. jconorgrogan's compiler-fingerprint
     and definition-shape forensics, which this complements).
  C. Partition matches into GRH-live and GRH-dead (the dead-but-
     re-stated set is forensic evidence of program continuity).
  D. Output the SHARED CORE: the dependency closure (BFS) of the
     live matches — the exact sub-library of grh-lean that the new
     program's statements re-state and whose proofs presumably build
     upon.

Usage:
  python3 shared_core_census.py \
      --deps grh_deps.jsonl --dead grh_dead_decls.tsv \
      --statements statements_only/ --out-core shared_core_decls.txt \
      --out-matches stmt_grh_matches.json
"""
import argparse, json, re, sys
from collections import defaultdict, deque
from pathlib import Path

DECL_RE = re.compile(
    r"(?:def|theorem|structure|abbrev|class)\s+([A-Za-z_][A-Za-z0-9_.']*)")
MIN_DISTINCTIVE_LEN = 7


def statement_names(stmt_dir: Path) -> set:
    names = set()
    for f in sorted(stmt_dir.glob('*.lean')):
        for m in DECL_RE.finditer(f.read_text(errors='replace')):
            names.add(m.group(1))
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deps', required=True)
    ap.add_argument('--dead', required=True)
    ap.add_argument('--statements', required=True)
    ap.add_argument('--out-core', default='shared_core_decls.txt')
    ap.add_argument('--out-matches', default='stmt_grh_matches.json')
    args = ap.parse_args()

    stmt = statement_names(Path(args.statements))
    stmt_last = {n.split('.')[-1] for n in stmt}
    stmt_last = {n for n in stmt_last if len(n) >= MIN_DISTINCTIVE_LEN}
    print(f'statement declared names: {len(stmt)} '
          f'({len(stmt_last)} distinctive final components)')

    dead = set()
    with open(args.dead) as f:
        for line in f:
            _, d = line.rstrip('\n').split('\t')
            dead.add(d)

    deps = {}
    matches = defaultdict(list)
    with open(args.deps) as f:
        for line in f:
            r = json.loads(line)
            deps[r['decl']] = r['deps']
            last = r['decl'].split('.')[-1]
            if last in stmt_last:
                matches[last].append(r['decl'])

    all_matched = [d for v in matches.values() for d in v]
    live_m = [d for d in all_matched if d not in dead]
    dead_m = [d for d in all_matched if d in dead]
    print(f'shared-name grh decls: {len(all_matched)} '
          f'({len(live_m)} GRH-live, {len(dead_m)} GRH-dead/re-stated)')

    core = set(d for d in live_m if d in deps)
    q = deque(core)
    while q:
        n = q.popleft()
        for d in deps.get(n, []):
            if d not in core and d in deps:
                core.add(d)
                q.append(d)
    print(f'SHARED CORE (dependency closure of live matches): '
          f'{len(core):,} declarations = {100*len(core)/len(deps):.1f}% '
          f'of the {len(deps):,}-declaration universe')

    fams = defaultdict(int)
    for d in core:
        fams[d.split('.')[0]] += 1
    for k in sorted(fams, key=lambda k: -fams[k])[:10]:
        print(f'  {fams[k]:8,} {k}')

    Path(args.out_core).write_text('\n'.join(sorted(core)) + '\n')
    Path(args.out_matches).write_text(json.dumps(
        {'live': sorted(live_m), 'dead_restated': sorted(dead_m)},
        indent=1))
    print(f'core -> {args.out_core}; matches -> {args.out_matches}')


if __name__ == '__main__':
    sys.exit(main())
