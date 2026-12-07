#!/usr/bin/env python3
"""ule_surgery.py — declaration-level trim surgery for Lean projects.

Public-tool version (Heath's directive 2026-12-07: ULE ships to users,
so surgery must be smooth, auditable, and property-guarded).

Properties enforced (tests/PROPERTIES.md):
  T3  cut closure        — only cut decls from the census dead set
  T4  containment        — nested spans (fields, sub-decls) are not units
  T5  splice integrity   — imports of deleted modules re-point through
                           dead chains to surviving ancestors (recursive)
  T6  header safety      — never modify the import/header block
  NEW scope balance      — cuts never unbalance section/namespace/end
                           (Test26) and never strand `open ... in` prefixes
  D4  mutual blocks      — a mutual...end block is a single unit: cut
                           only if ALL members dead, incl. delimiters
                           (Test27)

Pipeline:
  plan  — read census (dead decls TSV), spans JSONL, module list;
          emit surgery_plan.json (auditable, diffable) without touching
          any file.
  apply — execute a plan against a tree copy.

Usage:
  ule_surgery.py plan  --src SRC --dead DEAD.tsv --spans SPANS.jsonl \
                       --fully-dead MODULES.txt --out PLAN.json
  ule_surgery.py apply --src SRC --plan PLAN.json
"""
import argparse, json, os, re, sys
from collections import defaultdict

IMPORT_RE = re.compile(r'^import\s+([\w.\u00C0-\uFFFF]+)\s*$')
SCOPE_OPEN_RE = re.compile(r'^\s*(?:noncomputable\s+)?(section|namespace)\b\s*([\w.\u00C0-\uFFFF]*)')
SCOPE_CLOSE_RE = re.compile(r'^\s*end\b\s*([\w.\u00C0-\uFFFF]*)')
MUTUAL_RE = re.compile(r'^\s*mutual\b')
OPEN_IN_RE = re.compile(r'^\s*open\b.*\bin\s*$')


def read_lines(path):
    with open(path, errors='replace') as f:
        return f.readlines()


def header_end(lines):
    """Last line (1-idx) of the import/header block."""
    last = 0
    for i, line in enumerate(lines, 1):
        if IMPORT_RE.match(line):
            last = i
        elif line.strip() and not line.startswith(('--', '/-')):
            break
    return last


def scope_delta(line):
    """+1 opener / -1 closer / 0, for section|namespace vs end."""
    if SCOPE_OPEN_RE.match(line):
        return 1
    if SCOPE_CLOSE_RE.match(line):
        return -1
    return 0


def mutual_blocks(lines):
    """[(start,end)] 1-indexed inclusive spans of mutual...end blocks."""
    blocks = []
    depth = 0
    start = None
    for i, line in enumerate(lines, 1):
        if MUTUAL_RE.match(line):
            if depth == 0:
                start = i
            depth += 1
        elif depth > 0 and SCOPE_CLOSE_RE.match(line):
            depth -= 1
            if depth == 0:
                blocks.append((start, i))
                start = None
    return blocks


def compute_file_plan(mod, lines, dead_decls, spans):
    """Return (cut_line_set, notes) honoring T4/T6/scope/mutual rules."""
    notes = []
    hdr = header_end(lines)

    # T4 containment: drop spans nested within another decl's span
    dead_top = []
    for s, e, d in spans:
        if d not in dead_decls:
            continue
        nested = any((s2 <= s and e <= e2) and (s2, e2) != (s, e)
                     for s2, e2, d2 in spans if d2 != d)
        if nested:
            notes.append(f"T4-keep-nested:{d}")
        else:
            dead_top.append((s, e, d))

    muts = mutual_blocks(lines)
    kill = set()
    for s, e, d in dead_top:
        s = max(s, hdr + 1)                      # T6 header safety
        # mutual handling (D4/Test27): if span intersects a mutual block,
        # cut only if ALL project decls in that block are dead; then cut
        # the WHOLE block including delimiters.
        in_mut = next((m for m in muts if m[0] <= s <= m[1] or m[0] <= e <= m[1]), None)
        if in_mut:
            members = [(s2, e2, d2) for s2, e2, d2 in spans
                       if in_mut[0] <= s2 and e2 <= in_mut[1]]
            if all(d2 in dead_decls for _, _, d2 in members):
                for i in range(max(in_mut[0], hdr + 1), in_mut[1] + 1):
                    kill.add(i)
                notes.append(f"mutual-all-dead-cut:{in_mut}")
            else:
                notes.append(f"mutual-partial-keep:{d}")
            continue
        # scope balance (Test26): shrink the cut to exclude any line that
        # changes scope depth — delimiters survive even inside dead spans.
        for i in range(s, min(e, len(lines)) + 1):
            if scope_delta(lines[i - 1]) != 0:
                notes.append(f"scope-line-kept:{i}")
                continue
            kill.add(i)
        # `open ... in` immediately above the span binds the NEXT decl —
        # if we cut the decl, cut the dangling prefix too:
        j = s - 1
        if j >= 1 and j not in kill and OPEN_IN_RE.match(lines[j - 1] or ''):
            kill.add(j)
            notes.append(f"open-in-prefix-cut:{j}")
    return kill, notes


def build_splice_tables(orig_src, fully_dead):
    orig_imports = {}

    def get_imports(m):
        if m in orig_imports:
            return orig_imports[m]
        p = os.path.join(orig_src, m.replace('.', '/') + '.lean')
        imps = []
        if os.path.exists(p):
            for line in read_lines(p):
                mm = IMPORT_RE.match(line)
                if mm:
                    imps.append(mm.group(1))
                elif line.strip() and not line.startswith(('--', '/-')):
                    break
        orig_imports[m] = imps
        return imps

    memo = {}

    def resolve(m, visiting=None):
        if m in memo:
            return memo[m]
        visiting = visiting or set()
        if m in visiting:
            return []
        visiting.add(m)
        out = []
        for d in get_imports(m):
            if d in fully_dead:
                out.extend(resolve(d, visiting))
            else:
                out.append(d)
        seen = set()
        res = [x for x in out if not (x in seen or seen.add(x))]
        memo[m] = res
        return res

    return resolve


def cmd_plan(args):
    dead = set()
    with open(args.dead) as f:
        for line in f:
            mod, decl = line.rstrip('\n').split('\t')
            dead.add(decl)
    fully_dead = set(open(args.fully_dead).read().split())
    fully_dead.discard('')

    spans_by_mod = defaultdict(list)
    with open(args.spans) as f:
        for line in f:
            r = json.loads(line)
            spans_by_mod[r['module']].append(
                (r['startLine'], r['endLine'], r['decl']))

    resolve = build_splice_tables(args.src, fully_dead)
    plan = {"delete_modules": sorted(fully_dead),
            "edits": {}, "stats": defaultdict(int)}

    for root, _, files in os.walk(args.src):
        for fn in files:
            if not fn.endswith('.lean'):
                continue
            p = os.path.join(root, fn)
            mod = os.path.relpath(p, args.src)[:-5].replace('/', '.')
            if mod in fully_dead:
                continue
            lines = read_lines(p)
            kill, notes = compute_file_plan(
                mod, lines, dead, spans_by_mod.get(mod, []))
            splices = {}
            for i, line in enumerate(lines, 1):
                mm = IMPORT_RE.match(line)
                if mm and mm.group(1) in fully_dead:
                    splices[i] = resolve(mm.group(1))
            if kill or splices:
                plan["edits"][mod] = {
                    "cut_lines": sorted(kill),
                    "splice_imports": splices,
                    "notes": notes[:50]}
                plan["stats"]["files_edited"] += 1
                plan["stats"]["lines_cut"] += len(kill)
                plan["stats"]["imports_spliced"] += len(splices)
    plan["stats"] = dict(plan["stats"])
    with open(args.out, 'w') as f:
        json.dump(plan, f, indent=1)
    print(json.dumps(plan["stats"]))
    print(f"plan -> {args.out}")


def cmd_apply(args):
    plan = json.load(open(args.plan))
    n_del = 0
    for m in plan["delete_modules"]:
        p = os.path.join(args.src, m.replace('.', '/') + '.lean')
        if os.path.exists(p):
            os.unlink(p)
            n_del += 1
    n_edit = 0
    for mod, ed in plan["edits"].items():
        p = os.path.join(args.src, mod.replace('.', '/') + '.lean')
        if not os.path.exists(p):
            continue
        lines = read_lines(p)
        kill = set(ed["cut_lines"])
        splices = {int(k): v for k, v in ed["splice_imports"].items()}
        out = []
        seen_imports = set()
        for i, line in enumerate(lines, 1):
            if i in splices:
                for imp in splices[i]:
                    if imp not in seen_imports:
                        seen_imports.add(imp)
                        out.append(f'import {imp}\n')
                continue
            if i in kill:
                continue
            mm = IMPORT_RE.match(line)
            if mm:
                if mm.group(1) in seen_imports:
                    continue
                seen_imports.add(mm.group(1))
            out.append(line)
        open(p, 'w').write(''.join(out))
        n_edit += 1
    print(f"applied: {n_del} modules deleted, {n_edit} files edited")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p1 = sub.add_parser('plan')
    p1.add_argument('--src', required=True)
    p1.add_argument('--dead', required=True)
    p1.add_argument('--spans', required=True)
    p1.add_argument('--fully-dead', required=True)
    p1.add_argument('--out', default='surgery_plan.json')
    p1.set_defaults(fn=cmd_plan)
    p2 = sub.add_parser('apply')
    p2.add_argument('--src', required=True)
    p2.add_argument('--plan', required=True)
    p2.set_defaults(fn=cmd_apply)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == '__main__':
    sys.exit(main())
