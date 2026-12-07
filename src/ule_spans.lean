/-
  ule_spans.lean — source spans for declarations in a module (v2 trim).

  For each PUBLIC decl defined in the target module, emit its declaration
  range (start/end line) from Lean's declRangeExt. Output JSONL:
    {"decl": name, "startLine": n, "endLine": m}
  Lines are 1-indexed, end-inclusive (the FULL command's range — includes
  attributes/docstrings per declRangeExt semantics... NOTE: declRangeExt's
  range covers the declaration syntax; leading @[attr] lines are part of
  the same command node and included in the range).

  Usage: LEAN_PATH=... lean --run ule_spans.lean <ModuleName> <OutPath>
-/
import Lean
open Lean

def main (args : List String) : IO Unit := do
  -- MULTI-MODULE mode (v2 trim, 2026-12-07): one env load, spans for ALL
  -- project modules. args: <RootModule> <OutPath> <Prefix1,Prefix2,...>
  let rootMod := (args.head?.getD "Main").toName
  let outPath := args[1]?.getD "/tmp/spans.jsonl"
  let prefixes := (args[2]?.getD "").splitOn "," |>.filter (· ≠ "")
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := rootMod }] {} (trustLevel := 1024)
  let modNames := env.header.moduleNames
  let isProjIdx : Array Bool := modNames.map (fun mn =>
    let s := mn.toString
    prefixes.any (fun p => s == p || s.startsWith (p ++ ".")))
  IO.FS.withFile outPath .write fun h => do
    for (n, _) in env.constants.toList do
      let keep := match env.getModuleIdxFor? n with
        | some i => isProjIdx[i.toNat]!
        | none => false
      if !keep then continue
      if n.isInternal then continue
      let modName := match env.getModuleIdxFor? n with
        | some i => modNames[i.toNat]!.toString
        | none => "?"
      match declRangeExt.find? env n with
      | some ranges =>
          let r := ranges.range
          h.putStrLn ("{\"decl\":\"" ++ toString n ++
            "\",\"module\":\"" ++ modName ++
            "\",\"startLine\":" ++ toString r.pos.line ++
            ",\"endLine\":" ++ toString r.endPos.line ++ "}")
      | none => pure ()
  IO.eprintln "spans done"
