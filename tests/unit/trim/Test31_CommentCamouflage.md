# Test31_CommentCamouflage

## Properties: T1, T3

## Intent
Block comments and docstrings containing realistic declaration syntax that
would fool text/line-based tools. A parser sees comments as non-code; a
line-scanner sees `def dead_looking : Nat := 0` and thinks it's a real decl.

Also: a dead decl whose docstring contains `end Foo` and `namespace Bar` —
line-tools might think these are structural delimiters.

## Input Layout

### src/Defs.lean
```lean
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
```

### src/Main.lean
```lean
import Defs

theorem target : live_also = 8 := rfl
```

## Census
- **Live:** live_real, live_also, target, the block comment (not a decl)
- **Dead:** dead_tricky (including its docstring)

## Expected Trim
- `dead_tricky` AND its docstring REMOVED as one AST node
- Block comment at top PRESERVED (it's not a declaration)
- Output parses identically to:
  ```lean
  /- This is a comment block containing fake declarations:
  def dead_looking : Nat := 0
  theorem also_fake : True := trivial
  end SomeNamespace
  -/

  def live_real : Nat := 7

  def live_also : Nat := live_real + 1
  ```
- Build succeeds (T1a)

## Meta-Mutation
If line-scanner finds `def dead_looking` inside the comment and tries to
classify it → incorrect census. If line-scanner sees `end SomeNamespace`
in the comment and treats it as a delimiter → structural corruption.
If dead_tricky's docstring containing `end Foo` causes the line-tool to
think a namespace ended → delimiter imbalance → T1a violated.
