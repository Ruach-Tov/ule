# Test29_OneDeclManyLines_NoIndent

## Properties: T1, T4

## Intent
A dead declaration whose body spans many lines with column-0 continuation
(match arms at col 0), blank lines mid-body, and strings containing
realistic-looking decl syntax ('theorem fake : ...'). Line-heuristics
mis-detect boundaries; AST knows the node extent from parse tree.

## Input Layout

### src/Defs.lean
```lean
def live_helper : Nat := 42

def dead_monster (n : Nat) : String :=
match n with
| 0 =>
"theorem fake : True := trivial"

| 1 =>
"def another_fake := 99"

| _ =>
"end SomeNamespace"

def live_user : Nat := live_helper + 1
```

### src/Main.lean
```lean
import Defs

theorem target : live_user = 43 := rfl
```

## Census
- **Live:** live_helper, live_user, target
- **Dead:** dead_monster

## Expected Trim
- `dead_monster` and ALL its match arms (including col-0 arms, blank lines,
  string literals) REMOVED as one AST node
- `live_helper` and `live_user` INTACT
- Output parses identically to:
  ```lean
  def live_helper : Nat := 42

  def live_user : Nat := live_helper + 1
  ```
- Build succeeds (T1a)

## Meta-Mutation
If line-heuristic treats `| 0 =>` at col 0 as a new command boundary,
it splits the dead decl → partial removal → syntax error → T1a violated.
If the string `"theorem fake : True := trivial"` at col 0 tricks a
line-scanner into thinking it found a live theorem, dead_monster is
incorrectly kept → C1 violated.
