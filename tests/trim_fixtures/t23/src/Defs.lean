structure Pt where
  x : Nat
  y : Nat

def dead_sibling : Nat := 9

def target_helper (p : Pt) : Nat := p.x
