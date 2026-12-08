# Test34_UnicodeAndFrenchQuotes

## Properties: T1, T4

## Intent
Declarations using Unicode identifiers and French-quote «names».
Byte-offset surgery must handle multi-byte UTF-8 characters correctly —
a byte-offset error on a 3-byte character shifts ALL subsequent cuts.

## Input Layout

### src/Defs.lean
```lean
def «weird name» : Nat := 1

def αβγ_live : Nat := «weird name» + 1

def δεζ_dead : Nat := 999

theorem target_uses_unicode : αβγ_live = 2 := rfl
```

### src/Main.lean
```lean
import Defs

theorem target : target_uses_unicode = target_uses_unicode := rfl
```

## Census
- **Live:** «weird name», αβγ_live, target_uses_unicode, target
- **Dead:** δεζ_dead

## Expected Trim
- δεζ_dead REMOVED (note: δεζ is 6 bytes in UTF-8, not 3)
- «weird name» PRESERVED (French quotes are multi-byte)
- αβγ_live PRESERVED
- Build succeeds (T1a)

## Meta-Mutation
If byte-offset calculation assumes ASCII (1 byte per char), the cut
start/end positions are wrong → corrupts adjacent live decls → T1a violated.
If French-quote delimiters « » (2 bytes each in UTF-8) confuse the parser's
byte tracking → wrong node boundaries → silent corruption.
