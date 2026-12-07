# Test26_TrimNamespaceBalance

## Properties: T1, P5, T4

## Intent
A dead declaration sits inside a `namespace...end` block alongside a live
declaration. Trim must remove the dead decl WITHOUT unbalancing the
namespace delimiters. The `namespace` and `end` keywords must remain paired.

## Why This Matters
Span-based surgery can accidentally remove a line that contains `end` if a
dead decl's span overlaps with the closing delimiter, or leave an orphaned
`namespace` without its `end`.

## Input Layout

### src/Defs.lean
```lean
namespace MyNS

def live_in_ns : Nat := 7

def dead_in_ns : Nat := 999  -- not used by any target

theorem ns_fact : live_in_ns = 7 := rfl  -- used by target

end MyNS
```

### src/Main.lean
```lean
import Defs

theorem target : MyNS.ns_fact = MyNS.ns_fact := rfl
```

## Census
- **Live:** MyNS.live_in_ns, MyNS.ns_fact, target
- **Dead:** MyNS.dead_in_ns

## Expected Trim
- dead_in_ns REMOVED
- `namespace MyNS` and `end MyNS` PRESERVED (balanced)
- Build succeeds (T1a)

## Meta-Mutation
If trim removes `end MyNS` with the dead decl, the namespace is unbalanced
→ syntax error → T1a violated.
