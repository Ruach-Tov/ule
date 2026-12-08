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
