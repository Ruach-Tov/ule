# Test35_SetOptionBetweenDecls

## Properties: T1, D4

## Intent
`set_option` commands between declarations. Who owns them? A `set_option`
is a command node — it affects subsequent elaboration. If it appears between
a dead decl and a live decl, it must be KEPT (it may affect the live decl's
elaboration). If it appears between two dead decls, it MAY be removable —
but only if no surviving decl is in its scope.

This tests the ownership question: set_option is a command, not a declaration,
but it affects the compilation environment.

## Input Layout

### src/Defs.lean
```lean
set_option maxRecDepth 1000

def dead_deep_recursion : Nat := sorry

set_option pp.all true

def live_helper : Nat := 42

set_option maxHeartbeats 400000

def dead_other : Nat := 0

theorem live_fact : live_helper = 42 := rfl
```

### src/Main.lean
```lean
import Defs

theorem target : live_fact = live_fact := rfl
```

## Census
- **Live:** live_helper, live_fact, target
- **Dead:** dead_deep_recursion, dead_other
- **Ambiguous:** set_option commands (depends on scope analysis)

## Expected Trim (conservative — keep all set_option)
- dead_deep_recursion REMOVED
- dead_other REMOVED
- ALL set_option lines PRESERVED (conservative: they may affect live decls)
- Build succeeds (T1a)

## Alternative Expected Trim (aggressive — scope-aware)
- `set_option maxRecDepth 1000` REMOVABLE if no surviving decl needs it
- `set_option pp.all true` KEPT (live_helper follows)
- `set_option maxHeartbeats 400000` REMOVABLE if only dead_other follows
  before next live decl

## Meta-Mutation
If set_option between dead and live decls is removed, and the live decl
needed that option → elaboration failure → T1a violated. Conservative
policy avoids this; aggressive policy requires scope analysis.

## Design Decision
This fixture EXPOSES the design question: should set_option be treated as
(a) always-kept scaffolding, (b) owned by the next decl, or (c) scope-analyzed?
The test expects CONSERVATIVE (keep all) unless the tool declares otherwise.
