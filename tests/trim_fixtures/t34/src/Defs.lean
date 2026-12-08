def «weird name» : Nat := 1

def αβγ_live : Nat := «weird name» + 1

def δεζ_dead : Nat := 999

theorem target_uses_unicode : αβγ_live = 2 := rfl
