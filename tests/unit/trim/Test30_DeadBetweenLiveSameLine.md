# Test30_DeadBetweenLiveSameLine

## Properties: T1, T4

## Intent
Three declarations on one physical line: live-dead-live. Only byte-precise
cutting can remove the middle dead node without damaging either neighbor.

## Input Layout

### src/Defs.lean
```lean
def live_a : Nat := 1  def dead_b : Nat := 2  def live_c : Nat := 3

theorem sum_ac : live_a + live_c = 4 := rfl
```

### src/Main.lean
```lean
import Defs

theorem target : sum_ac = sum_ac := rfl
```

## Census
- **Live:** live_a, live_c, sum_ac, target
- **Dead:** dead_b

## Expected Trim
- `dead_b` bytes REMOVED from between `live_a` and `live_c`
- Output parses identically to:
  ```lean
  def live_a : Nat := 1  def live_c : Nat := 3

  theorem sum_ac : live_a + live_c = 4 := rfl
  ```
- Build succeeds (T1a)

## Meta-Mutation
Line-trim of the entire line kills live_a and live_c → T1a violated.
Keeping the entire line preserves dead_b → C1 violated.
Byte-offset error on either side corrupts live_a or live_c → T1a violated.
