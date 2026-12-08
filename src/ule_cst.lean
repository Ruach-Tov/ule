/-
  ule_cst.lean — authoritative command-node table via the PARSER (v4).

  The three build laws led here: v3 proved declRangeExt line-spans lie
  (bleed into adjacent live code). The parser's syntax nodes ARE the
  boundaries — startByte/endByte of each COMMAND node, with the decl
  names it introduces. Surgery cuts a node iff ALL its names are dead.
  section/namespace/end/open/set_option are commands with NO decl names
  → never classified dead → scope/field/mutual/option bugs impossible
  by construction.

  PARSE-ONLY: no elaboration, no imports resolved — ~ms per file.

  Name resolution: we track the namespace stack syntactically
  (namespace Foo ... end Foo) and emit FULLY QUALIFIED names matching
  the census (which uses kernel names). `variable`/`universe`/section
  anonymity need no handling (no names). Attributes/docstrings are part
  of the declaration node (leading trivia handled via node start).

  Usage:
    lean --run ule_cst.lean <SrcDirOrFile> <OutJsonl>
  Emits one JSON line per command node:
    {"file": rel, "idx": n, "startByte": b0, "endByte": b1,
     "kind": "...", "names": ["Full.Name", ...]}
-/
import Lean
open Lean Parser Elab

/-- Collect declaration names introduced by a command syntax node.
    Handles: def/theorem/abbrev/instance(named)/structure/inductive/
    class/opaque/axiom + mutual blocks (recurse). Names are RAW (as
    written); caller qualifies with the namespace stack. -/
partial def declNamesOf (stx : Syntax) : Array Name := Id.run do
  let mut out := #[]
  -- declId is the canonical "name site" node kind:
  let rec walk (s : Syntax) (acc : Array Name) : Array Name := Id.run do
    let mut a := acc
    match s with
    | Syntax.node _ k args =>
        if k == ``Lean.Parser.Command.declId then
          -- declId := ident (.«...»)?
          if let Syntax.ident _ _ n _ := args[0]! then
            a := a.push n
        for arg in args do
          a := walk arg a
        return a
    | _ => return a
  out := walk stx out
  return out

def kindOf (stx : Syntax) : String :=
  match stx with
  | .node _ k _ => toString k
  | _ => "?"

/-- namespace tracking: returns (pushedNames, popCount) for a command. -/
def scopeDelta (stx : Syntax) : (Array Name × Nat) :=
  let k := kindOf stx
  if k == "Lean.Parser.Command.namespace" then
    match stx with
    | Syntax.node _ _ args =>
        match args[1]? with
        | some (Syntax.ident _ _ n _) => (#[n], 0)
        | _ => (#[], 0)
    | _ => (#[], 0)
  else if k == "Lean.Parser.Command.end" then
    -- end Foo.Bar pops componentsCount; bare end pops 1
    match stx with
    | Syntax.node _ _ args =>
        match args[1]? with
        | some (Syntax.ident _ _ n _) => (#[], n.components.length)
        | _ => (#[], 1)
    | _ => (#[], 1)
  else (#[], 0)

def qualify (nsStack : Array Name) (n : Name) : Name :=
  nsStack.foldr (fun ns acc => ns ++ acc) n

partial def processFile (path : System.FilePath) (rel : String)
    (h : IO.FS.Handle) : IO Unit := do
  let input ← IO.FS.readFile path
  let ictx := mkInputContext input rel
  -- Environment = the file's OWN imports (parsed from its header) + Init.
  -- Parser extensions (if-then-else, termination_by, custom notation)
  -- live in env extensions; an empty/err env truncates declaration
  -- nodes silently (Test32 caught this). The corpus is pre-built, so
  -- every import resolves to a verified olean via LEAN_PATH.
  let (headerStx0, _, _) ← parseHeader ictx
  let imps := headerToImports headerStx0
  let toLoad := if imps.isEmpty then #[{ module := `Init : Import }]
                else imps
  -- Imports may be unbuilt (fixture trees) — fall back to Init alone;
  -- builtin syntax (if/match/termination_by) still parses, and project
  -- NOTATION gaps only matter for corpus runs where oleans DO exist.
  let env ← try
    importModules toLoad {} (trustLevel := 1024)
  catch _ =>
    importModules #[{ module := `Init : Import }] {} (trustLevel := 1024)
  let pmctx : ParserModuleContext :=
    { env := env, options := {} }
  let mut mps : ModuleParserState := {}
  let mut messages : MessageLog := {}
  let mut idx : Nat := 0
  let mut nsStack : Array Name := #[]
  -- skip the header (imports) — parseHeader first:
  let (headerStx, headerState, msgs) ← parseHeader ictx
  mps := headerState
  messages := msgs
  -- emit header as a node (never cut):
  let hEnd := headerStx.raw.getTrailingTailPos?.getD ⟨0⟩
  h.putStrLn ((Json.mkObj [
    ("file", Json.str rel), ("idx", Json.num (0 : Nat)),
    ("startByte", Json.num 0),
    ("endByte", Json.num (hEnd.byteIdx)),
    ("kind", Json.str "header"), ("names", Json.arr #[])]).compress)
  idx := 1
  repeat
    if ictx.atEnd mps.pos then break
    let (stx, mps', msgs') := parseCommand ictx pmctx mps messages
    mps := mps'
    messages := msgs'
    let b0 := (stx.getPos?.getD mps.pos).byteIdx
    let b1 := (stx.getTrailingTailPos?.getD mps.pos).byteIdx
    let (pushed, popped) := scopeDelta stx
    let raw := declNamesOf stx
    let names := raw.map (qualify nsStack)
    h.putStrLn ((Json.mkObj [
      ("file", Json.str rel), ("idx", Json.num (idx : Nat)),
      ("startByte", Json.num b0), ("endByte", Json.num b1),
      ("kind", Json.str (kindOf stx)),
      ("names", Json.arr (names.map (fun n => Json.str (toString n))))]).compress)
    for p in pushed do nsStack := nsStack.push p
    for _ in [0:popped] do
      if !nsStack.isEmpty then nsStack := nsStack.pop
    idx := idx + 1
    if stx.isOfKind ``Lean.Parser.Command.eoi then break
  -- surface parse diagnostics (truncated nodes hide here):
  for msg in messages.toList do
    IO.eprintln s!"PARSE-MSG {rel}: {← msg.data.toString}"

partial def collectLean (root : System.FilePath) : IO (Array System.FilePath) := do
  if (← root.isDir) then
    let mut out := #[]
    for e in (← root.readDir) do
      out := out ++ (← collectLean e.path)
    return out
  else if root.extension == some "lean" then
    return #[root]
  else
    return #[]

unsafe def main (args : List String) : IO Unit := do
  -- Canonical frontend-tool incantation: imported modules' initializers
  -- (which register parser extensions — if/then/else, termination_by,
  -- notation) do NOT run under importModules without this. Test32's
  -- truncated nodes ('unexpected token if; expected term') were the
  -- symptom.
  Lean.enableInitializersExecution
  let src := args.head?.getD "src"
  let out := args[1]?.getD "/tmp/cst_table.jsonl"
  let root : System.FilePath := src
  let files ← collectLean root
  IO.FS.withFile out .write fun h => do
    for f in files do
      let rel := (f.toString.drop (src.length + 1)).toString
      processFile f rel h
  IO.eprintln s!"cst table: {files.size} files -> {out}"
