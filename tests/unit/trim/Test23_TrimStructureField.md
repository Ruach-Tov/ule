# Test23_TrimStructureField

## Properties: T1, T4, D4

## Intent
A live structure has a census-dead FIELD. A dead top-level sibling decl exists
in the same module. Trim must cut the dead sibling but KEEP the entire
structure (including its dead field) because the field's span is NESTED
inside the structure command's span — it is not an independent removal unit.

## Why This Matters
This is the exact bug that broke v2.0 of the GRH trim: declRangeExt reports
spans for structure fields, and v2.0 cut a dead field out of a live structure,
truncating the definition mid-line. The containment filter (T4) prevents this.

## Input Layout

### src/Defs.lean
```lean
structure MyRecord where
  live_field : Nat        -- used by Main.target
  dead_field : String     -- never referenced by any target
  deriving Repr

def dead_helper : Nat := 42  -- not used by any target
```

### src/Main.lean
```lean
import Defs

def mkRecord : MyRecord := { live_field := 7, dead_field := "unused" }

theorem target : mkRecord.live_field = 7 := rfl
```

## Census
- **Live:** MyRecord (structure command), mkRecord, target
- **Dead (top-level, removable):** dead_helper
- **Dead (nested, NOT removable):** MyRecord.dead_field (span nested in MyRecord)

## Expected Trim
- dead_helper REMOVED from Defs.lean
- MyRecord structure INTACT (including dead_field)
- Main.lean UNCHANGED
- Build succeeds (T1a)
- target type identical (T1b)
- target axioms identical (T1c)

## Meta-Mutation
If trim removes dead_field from MyRecord, the structure definition is
corrupted and T1a is violated (build fails). If trim fails to remove
dead_helper, T3/C1 is violated (incomplete trim).
