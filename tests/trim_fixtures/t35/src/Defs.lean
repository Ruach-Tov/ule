set_option maxRecDepth 1000

def dead_deep_recursion : Nat := sorry

set_option pp.all true

def live_helper : Nat := 42

set_option maxHeartbeats 400000

def dead_other : Nat := 0

theorem live_fact : live_helper = 42 := rfl
