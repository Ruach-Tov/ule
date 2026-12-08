# Test28_MultiDeclOneLine

## Properties: T1, T4

## Intent
Two declarations on ONE physical line. Line-based trimming cannot remove
the dead decl without killing the live one on the same line. Only byte-precise
(AST-node) cutting can extract exactly the dead node's range.

## Input Layout

### src/Defs.lean
```lean
def dead_x : Nat := 1  def live_y : Nat := 2

theorem about_y : live_y = 2 := rfl
```

### src/Main.lean
```lean
import Defs

theorem target : about_y = about_y := rfl
```

## Census
- **Live:** live_y, about_y, target
- **Dead:** dead_x

## Expected Trim
- `dead_x` bytes REMOVED; `live_y` and `about_y` intact on same/adjacent lines
- Output must PARSE identically to:
  ```lean
  def live_y : Nat := 2

  theorem about_y : live_y = 2 := rfl
  ```
- Build succeeds (T1a)

## Meta-Mutation
If line-based trim removes the entire first line, live_y is killed → T1a violated.
If line-based trim keeps the entire line, dead_x survives → C1 violated.
Only byte-precise cutting passes both.
