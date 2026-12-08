def live_fact : Nat := 42

def dead_recursive (n : Nat) : Nat :=
  if n = 0 then 1
  else n * dead_recursive (n - 1)
termination_by n
decreasing_by omega

def dead_with_where (n : Nat) : Nat :=
  helper n + helper (n + 1)
where
  helper (x : Nat) : Nat := x * 2

def live_user : Nat := live_fact + 1
