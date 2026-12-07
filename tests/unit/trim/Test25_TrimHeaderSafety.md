# Test25_TrimHeaderSafety

## Properties: T1, T6

## Intent
A dead declaration whose span abuts or immediately follows the header block
(import/open/namespace). Trim must cut the dead declaration WITHOUT disturbing
the header lines. The header is structurally necessary for module identity
even when the declarations it enables are dead.

## Why This Matters
v2.0 ate an `open` block when trimming a dead decl whose span started on the
line immediately after the header. The header guard (T6) prevents this.

## Input Layout

### src/Defs.lean
```lean
import Lean

open Lean Elab in    -- header: open block needed for live_meta below

/-- Dead declaration right after header --/
def dead_right_after_header : Nat := 42

/-- Live declaration using opened namespace --/
def live_meta : Lean.Name := `hello

/-- Another dead one for good measure --/
def also_dead : String := "remove me"
```

### src/Main.lean
```lean
import Defs

theorem target : Defs.live_meta = `hello := rfl
```

## Census
- **Live:** live_meta, target
- **Dead:** dead_right_after_header, also_dead

## Expected Trim
- dead_right_after_header REMOVED
- also_dead REMOVED
- `import Lean` line PRESERVED
- `open Lean Elab in` line PRESERVED
- live_meta PRESERVED
- Build succeeds (T1a)

## Meta-Mutation
If trim eats the `open Lean Elab in` line, live_meta fails to elaborate
(unresolved `Lean.Name`) → T1a violated. If trim eats the `import Lean`
line, the open block fails → T1a violated.
