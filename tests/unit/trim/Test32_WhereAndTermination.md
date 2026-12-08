# Test32_WhereAndTermination

## Properties: T1, T4, D4

## Intent
A dead declaration with `where` helper clauses and `termination_by`/
`decreasing_by` trailers. These trailers belong to the same command node
but line-span heuristics historically exclude them (suspected v3 bleed
source). The AST must cut the WHOLE node including all trailers.

## Input Layout

### src/Defs.lean
```lean
def live_fact : Nat := 42

def dead_recursive (n : Nat) : Nat :=
  if n = 0 then 1
  else n * dead_recursive (n - 1)
termination_by n
decreasing_by omega

def dead_with_where (n : Nat) : Nat :=
  helper n + helper (n + 1)
where
  helper (x : Nat) : Nat := x * 2

def live_user : Nat := live_fact + 1
```

### src/Main.lean
```lean
import Defs

theorem target : live_user = 43 := rfl
```

## Census
- **Live:** live_fact, live_user, target
- **Dead:** dead_recursive (+ termination_by + decreasing_by),
           dead_with_where (+ where helper)

## Expected Trim
- `dead_recursive` INCLUDING `termination_by n` and `decreasing_by omega`
  REMOVED as one AST node
- `dead_with_where` INCLUDING `where helper` clause REMOVED as one AST node
- Output parses identically to:
  ```lean
  def live_fact : Nat := 42

  def live_user : Nat := live_fact + 1
  ```
- Build succeeds (T1a)

## Meta-Mutation
If trimmer removes `dead_recursive` body but leaves orphaned `termination_by n`
→ syntax error → T1a violated. If `where helper` clause survives after
`dead_with_where` is cut → orphaned `where` → syntax error → T1a violated.
Classic line-span exclusion bug: declRangeExt may not include trailer lines
in the span, but the AST command node does.
