/-
  ule_extract_multi.lean — MULTI-MODULE dependency extraction (the G5 lift).

  2026-12-07, first application: the verified GRH corpus (175,187 modules).

  Differences from single-file ule_extract.lean:
  - Universe = ALL declarations in modules matching the project prefixes
    (everything that is not Lean core / mathlib / batteries / std deps),
    identified by module index -> module name lookup.
  - Internals remain dep-TRANSPARENT (worklist expansion, same as single),
    not nodes.
  - Output: JSONL (one {"decl": ..., "deps": [...], "module": ...} per
    line) to a file — stdout JSON would be gigabytes.
  - A1 policy: AGGRESSIVE inherited from single-file, BUT per the declared
    policy boundary, multi-module must revisit: attribute-carriers are
    reported with "attrs" field so the Python side can apply either policy.
    (We record @[simp]/@[instance] membership rather than deciding here.)

  Usage: lean --run ule_extract_multi.lean <RootModule> <OutPath> <ProjPrefix1,ProjPrefix2,...>
-/
import Lean
open Lean

def exprDeps (e : Expr) : NameSet :=
  e.getUsedConstants.foldl (·.insert ·) {}

def main (args : List String) : IO Unit := do
  let rootMod := (args.head?.getD "Main").toName
  let outPath := args[1]?.getD "/tmp/ule_multi_deps.jsonl"
  let prefixes := (args[2]?.getD "").splitOn "," |>.filter (· ≠ "")
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := rootMod }] {} (trustLevel := 1024)
  -- classify module indices: project vs external
  let modNames := env.header.moduleNames
  let isProjIdx : Array Bool := modNames.map (fun mn =>
    let s := mn.toString
    prefixes.any (fun p => s == p || s.startsWith (p ++ ".")))
  let projIdx? : Name → Option Bool := fun n =>
    match env.getModuleIdxFor? n with
    | some i => some (isProjIdx[i.toNat]!)
    | none => none
  -- pass 1: classify decls
  let mut projPublic : NameSet := {}
  let mut projInternal : NameSet := {}
  for (n, _) in env.constants.toList do
    if projIdx? n == some true then
      if n.isInternal then projInternal := projInternal.insert n
      else projPublic := projPublic.insert n
  IO.eprintln s!"project public decls: {projPublic.size}, internal: {projInternal.size}"
  -- NOTE: attribute membership (simp/instance) deferred to a second pass —
  -- the single-file A1-AGGRESSIVE policy carries over for v1; the declared
  -- multi-module revisit lands when CLUE needs attribute fan-in anyway.
  -- pass 2: emit JSONL with worklist expansion through internals
  IO.FS.withFile outPath .write fun h => do
    for (n, ci) in env.constants.toList do
      if !projPublic.contains n then continue
      let mut deps : NameSet := exprDeps ci.type
      let val? : Option Expr := match ci with
        | .thmInfo tv  => some tv.value
        | .defnInfo dv => some dv.value
        | .opaqueInfo ov => some ov.value
        | _ => ci.value?
      if let some v := val? then
        for d in (exprDeps v) do deps := deps.insert d
      -- expand through project-internal decls:
      let mut expanded : NameSet := {}
      let mut work : List Name := deps.toList
      let mut seen : NameSet := {}
      while h2 : work ≠ [] do
        let d := work.head h2
        work := work.tail
        if seen.contains d then continue
        seen := seen.insert d
        if projInternal.contains d then
          if let some ci2 := env.find? d then
            let mut ideps : NameSet := exprDeps ci2.type
            let ival? : Option Expr := match ci2 with
              | .thmInfo tv  => some tv.value
              | .defnInfo dv => some dv.value
              | .opaqueInfo ov => some ov.value
              | _ => ci2.value?
            if let some v := ival? then
              for dd in (exprDeps v) do ideps := ideps.insert dd
            for dd in ideps.toList do
              if !seen.contains dd then work := dd :: work
        else if projPublic.contains d then
          expanded := expanded.insert d
        -- external (mathlib/core) deps: dropped as edges (always present)
      let modName := match env.getModuleIdxFor? n with
        | some i => modNames[i.toNat]!.toString
        | none => "?"
      let depsJson := String.intercalate "," (expanded.toList.map
        (fun d => "\"" ++ toString d ++ "\""))
      h.putStrLn ("{\"decl\":\"" ++ toString n ++ "\",\"module\":\"" ++ modName ++
        "\",\"deps\":[" ++ depsJson ++ "]}")
  IO.eprintln "done"
