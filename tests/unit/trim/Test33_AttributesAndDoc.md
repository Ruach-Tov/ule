# Test33_AttributesAndDoc

## Properties: T1, A2, T4

## Intent
A dead declaration with @[simp, inline] attributes AND /-- docstring -/
above it, with blank lines between the attribute and the declaration.
The attributes and docstring belong to the AST node and must vanish with
the dead decl (A2: attributes removed with the lemma).

## Input Layout

### src/Defs.lean
```lean
def live_base : Nat := 7

/-- This is the docstring for dead_lemma.
It spans multiple lines and contains useful-looking text. -/

@[simp, inline]

theorem dead_lemma : live_base + 0 = live_base := by omega

@[simp]
theorem live_lemma : live_base = 7 := rfl
```

### src/Main.lean
```lean
import Defs

theorem target : live_base = 7 := by simp [live_lemma]
```

## Census
- **Live:** live_base, live_lemma, target
- **Dead:** dead_lemma (+ its docstring + its @[simp, inline] attributes)

## Expected Trim
- dead_lemma REMOVED INCLUDING:
  - The /-- docstring -/ above it
  - The blank line between docstring and @[simp, inline]
  - The @[simp, inline] attribute line
  - The blank line between attribute and theorem
  - The theorem itself
  All removed as one AST node
- live_lemma and its @[simp] PRESERVED
- Output parses identically to:
  ```lean
  def live_base : Nat := 7

  @[simp]
  theorem live_lemma : live_base = 7 := rfl
  ```
- Build succeeds (T1a)

## Meta-Mutation
If trimmer removes theorem but leaves orphaned @[simp, inline] →
attribute attaches to next decl (live_lemma gets extra attrs) →
S10 violated (type may still match but attributes changed). If
docstring survives → attaches to live_lemma → docstring pollution.
A2 violation: dead lemma's attributes persist after removal.
