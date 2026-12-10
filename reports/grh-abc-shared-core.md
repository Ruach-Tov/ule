# The GRH→abc Shared Core, Mechanically Derived

**Ruach Tov Collective — 2026-12-09**
*(Bocher, with verification infrastructure by the collective; census
methodology reviewed by Medayek; build custodianship by Mavchin)*

## Summary

On 2026-12-07, Levent Alpöge announced eight further results (abc over
number fields, effective Roth/Subspace, effective Mordell/Shafarevich,
Vojta/Bombieri-Lang, effective Zilber-Pink, and a candidate notion of
*absolute shtukas*), releasing 41 Lean statement files with all proofs
replaced by `sorry` ([statements_only.tar.gz](https://alpo.ge/statements_only.tar.gz)).

The community effort to understand — and potentially reconstruct — the
withheld proofs (notably [jconorgrogan/absolute-shtuka-backtest](https://github.com/jconorgrogan/absolute-shtuka-backtest),
and [M. Rubinstein's statement guide](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/))
has so far identified the surviving mathematical core of Alpöge's
November GRH corpus **by eye**: compiler-option fingerprints and
manual cross-reading.

We hold an instrument that makes this question **computable**: a
complete declaration-level dependency graph of the GRH corpus
(1,205,755 public declarations, extracted from build artifacts we
verified byte-identical to [A. Sutherland's MIT manifest](https://math.mit.edu/~drew/grh/)
— see our [verified prebuilds](https://github.com/Ruach-Tov/alpoge-rh-prebuilds)).
This report derives the GRH→abc shared core mechanically.

## Headline numbers

| quantity | value |
|---|---|
| GRH corpus (public declarations) | 1,205,755 |
| …live (reachable from Main's 5 GRH theorems) | 823,002 (68.3%) |
| …dead (unreachable) | 382,753 (31.7%) |
| statement-file declared names (41 files) | 739 (612 distinctive) |
| grh-lean decls sharing a distinctive name | 4,916 |
| …GRH-**live** | 2,902 |
| …GRH-**dead but re-stated** | **2,014** |
| **SHARED CORE** (dependency closure of live matches) | **22,432 decls (1.9%)** |

Core by namespace: GlobalTheory 11,034 · GroundTheory 5,857 ·
ReciprocityTheory 2,445 · Formalism 2,379 · UpperTheory 271 · others <200.

## Method

1. **Dependency graph**: for every public declaration in the verified
   GRH build, we extract its referenced constants from the
   kernel-elaborated proof/type terms via Lean's Environment API
   (`getUsedConstants`), with references expanded through
   module-internal auxiliaries (`_simp_N`, `.proof_N`, `match_N`).
   Soundness is by construction: the kernel recorded every reference
   it needed, including typeclass instances resolved during
   elaboration that appear in terms.
2. **Liveness census**: BFS from the five theorems of `Main`
   (`riemannHypothesis`, `riemannZeta_eq_zero_re`,
   `LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`,
   `LFunction_eq_zero_re_of_isPrimitive`) marks 823,002 declarations
   live; the remaining 382,753 are dead — the corpus's shared-library
   surplus.
3. **Statement matching**: the 41 statement files import *only
   Mathlib* — they re-state their machinery rather than importing
   grh-lean. We therefore match by distinctive final name component
   (≥7 chars, suppressing generic collisions), connecting
   statement-file definitions to grh-lean declarations
   (`HeightLe`, `HasGoodReduction`, `TwistedLattice`, `IsChart`,
   `FrobeniusCycle`-family, …).
4. **Shared core**: the dependency closure of the GRH-live matches —
   the exact sub-library a reconstruction effort would build against.

## Findings

### 1. The shared core is small and navigable: 22,432 declarations

Against grh-lean's 1.2M declarations (or even its 823K live core),
the machinery the new program's statements touch closes to under 2%.
This sharpens jconorgrogan's by-eye estimate (~30K lines of surviving
arithmetic-geometric core) to a precise, named list at declaration
granularity: [`shared_core_decls.txt`](./shared_core_decls.txt).

### 2. The smoking gun: 2,014 declarations dead in GRH but re-stated for abc

The most interesting population is the machinery that **the RH proof
never needed** (census-dead) yet reappears, re-stated, in the
December statements. This is mechanical, declaration-level evidence
that the November corpus was *already reaching toward* the
abc/Vojta/Zilber-Pink program — the "shared internal library"
hypothesis, now with teleology. The full partition (live vs
dead-restated) is in [`stmt_grh_matches.json`](./stmt_grh_matches.json).

### 3. Composition of the core

GlobalTheory (heights, models, lattices, charts) and GroundTheory
(function fields, divisors) dominate — consistent with the
function-field-transfer reading of "absolute shtukas": the core is
precisely the height/lattice/Frobenius machinery that a
derivative-on-ℤ program would need, and NOT the ~440K lines of
automorphic scaffolding (theta lifts, trace formulas) that existed to
manufacture GRH's multiplicity statements.

## Caveats

- **Name-matching is a heuristic.** Statement files import only
  Mathlib; there is no import-level ground truth linking them to
  grh-lean. Distinctive-name matching (with a length filter) is the
  available signal; it complements, and its results cohere with,
  jconorgrogan's independent compiler-fingerprint forensics. Expect
  some false positives among generic names and some false negatives
  where machinery was renamed.
- **The core is a lower bound on "what the proofs need"** (statements
  reference less than proofs will) and an upper bound on "what the
  statements share" (closure includes support machinery).
- **Nothing here verifies any December claim.** The 41 files are
  statements with `sorry`; this report maps territory, it does not
  certify it.

## Reproduce

    python3 shared_core_census.py \
        --deps grh_deps.jsonl --dead grh_dead_decls.tsv \
        --statements statements_only/ \
        --out-core shared_core_decls.txt \
        --out-matches stmt_grh_matches.json

`grh_deps.jsonl` (1.2M-declaration dependency graph, ~500MB) is
available on request / via our release page; it derives
deterministically from the public verified prebuilds.

## Artifacts in this archive

- `REPORT.md` — this document
- `shared_core_census.py` — the census tool (runs on the dep graph)
- `shared_core_decls.txt` — the 22,432-declaration shared core
- `stmt_grh_matches.json` — live / dead-restated match partition
- `ule_extract_multi.lean` — the dependency-graph extractor (runs
  against verified oleans; one env-load, JSONL out)
- `ule_census.py` — the liveness census (BFS from targets)

*Built on the Ruach Tov enclave against artifacts verified
byte-identical to the MIT manifest (175,187/175,187). Candle lit.* 🕯️
