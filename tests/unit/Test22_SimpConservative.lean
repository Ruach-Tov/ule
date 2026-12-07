/-
  Test22_SimpConservative: @[simp] lemma that does NOT fire in any target.

  (Medayek review 2026-12-07, from the Test11 repair: the ORIGINAL Test11
  was accidentally this fixture — its simp_lemma never fired. This test
  makes that case deliberate and forces the tool to DECLARE its policy.)

  A1 has two readings:
    AGGRESSIVE: liveness = appears in some target's elaborated proof term.
      An attribute-tagged lemma that fires nowhere is DEAD.
    CONSERVATIVE: attribute-carriers are roots per se (future proofs might
      fire them).

  THIS TOOL DECLARES: AGGRESSIVE for single-file scope (see spec entry's
  policy_declaration). unfired_simp_lemma is expected DEAD.

  Live: target (proof term references only builtins)
  Dead: unfired_simp_lemma (tagged but never fired), helperFn (its subject)
-/

def helperFn (n : Nat) : Nat := n * 1

@[simp]
theorem unfired_simp_lemma : ∀ n : Nat, helperFn n = n := by
  intro n; simp [helperFn]

-- TARGET: proves something core simp handles alone — unfired_simp_lemma
-- never fires (42 = 42 needs no helperFn rewriting)
theorem target : 42 = 42 := by simp
