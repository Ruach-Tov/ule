# Test24_TrimSpliceChain

## Properties: T1, T5

## Intent
Three modules in an import chain: A→B→C (C imports B imports A). Modules A
and B are fully dead (no declarations used by any target). A survivor module S
imports A but uses nothing from it. Module C is live via another import path.
Post-trim: A and B are deleted. S's import of A must be recursively spliced
to point at the nearest surviving module (or removed entirely if nothing in
the chain is needed). Build succeeds.

## Why This Matters
This is the exact bug that broke v2.0's second failure: 1-level import
splicing re-pointed survivors at B (also deleted). The fix requires RECURSIVE
splice with memoization (T5).

## Input Layout

### src/ModA.lean
```lean
-- Fully dead module
def helperA : Nat := 1
theorem lemmaA : helperA = 1 := rfl
```

### src/ModB.lean
```lean
import ModA
-- Fully dead module — depends on dead A
def helperB : Nat := ModA.helperA + 1
```

### src/ModC.lean
```lean
-- Live module — reached via Main, NOT through A→B chain
def liveUtil : Nat := 99
```

### src/Survivor.lean
```lean
import ModA    -- imports dead module A (uses nothing from it)
import ModC    -- imports live module C

def usesC : Nat := ModC.liveUtil
```

### src/Main.lean
```lean
import Survivor
import ModC

theorem target : Survivor.usesC = 99 := rfl
```

## Census
- **Live:** ModC (liveUtil), Survivor (usesC), Main (target)
- **Dead (entire modules):** ModA, ModB

## Expected Trim
- ModA.lean DELETED
- ModB.lean DELETED
- Survivor.lean: `import ModA` line REMOVED (or spliced to nothing)
- ModC.lean UNCHANGED
- Main.lean UNCHANGED
- Build succeeds (T1a)
- target type identical (T1b)

## Meta-Mutation
If splice only goes 1 level (re-points Survivor at ModB instead of removing),
ModB is also deleted → build fails → T1a violated. If splice is correct but
non-memoized, O(2^N) on deep chains → performance regression.
