/- This is a comment block containing fake declarations:
def dead_looking : Nat := 0
theorem also_fake : True := trivial
end SomeNamespace
-/

def live_real : Nat := 7

/-- This dead decl has a tricky docstring.
It contains `end Foo` and `namespace Bar` as text.
These are NOT structural delimiters. -/
def dead_tricky : Nat := 999

def live_also : Nat := live_real + 1
