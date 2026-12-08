def live_base : Nat := 7

/-- This is the docstring for dead_lemma.
It spans multiple lines and contains useful-looking text. -/

@[simp, inline]

theorem dead_lemma : live_base + 0 = live_base := by omega

@[simp]
theorem live_lemma : live_base = 7 := rfl
