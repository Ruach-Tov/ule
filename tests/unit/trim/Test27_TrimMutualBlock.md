# Test27_TrimMutualBlock

## Properties: T1, T4, D4

## Intent
A `mutual...end` block contains two mutually recursive definitions. Both are
dead. The entire mutual block must be removed as a UNIT (D4: source-command
ownership). The trim must not attempt to remove one definition while keeping
the other — that would break the mutual recursion contract.

Also tests the case where a mutual block is PARTIALLY live (one def used by
target, the other not). The entire block must be KEPT because D4 says the
unit of removal is the whole source command.

## Input Layout

### src/Defs.lean
```lean
-- Fully dead mutual block
mutual
  def dead_even : Nat → Bool
    | 0 => true
    | n + 1 => dead_odd n
  def dead_odd : Nat → Bool
    | 0 => false
    | n + 1 => dead_even n
end

-- Partially live mutual block (live_isEven used by target)
mutual
  def live_isEven : Nat → Bool
    | 0 => true
    | n + 1 => live_isOdd n
  def live_isOdd : Nat → Bool
    | 0 => false
    | n + 1 => live_isEven n
end
```

### src/Main.lean
```lean
import Defs

theorem target : live_isEven 4 = true := rfl
```

## Census
- **Live (entire mutual block):** live_isEven, live_isOdd (D4: whole block)
- **Dead (entire mutual block):** dead_even, dead_odd (D4: whole block)

## Expected Trim
- Entire dead mutual block (dead_even + dead_odd) REMOVED as unit
- Entire live mutual block PRESERVED (including live_isOdd, even though
  it's not directly used by target — D4 keeps the whole command)
- Build succeeds (T1a)

## Meta-Mutation
If trim removes dead_even but keeps dead_odd, dead_odd references
dead_even → build fails → T1a violated. If trim removes live_isOdd
from the live block, live_isEven references live_isOdd → build fails.
