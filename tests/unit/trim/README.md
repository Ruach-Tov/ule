# ULE Surgery Layer Test Fixtures

Multi-file fixtures for trim operations. Each test is a mini lake project
layout (lakefile.lean + src/ tree) because the surgery layer operates on
module trees, not single files.

## Fixture Layout Convention

```
Test23_TrimStructureField/
  lakefile.lean          -- minimal lake project config
  src/
    Main.lean            -- target theorem(s)
    Defs.lean            -- structure with dead field + dead sibling
  expected/
    src/
      Main.lean          -- unchanged
      Defs.lean          -- dead sibling removed, structure intact
  spec.json              -- targets, expected dead/live, properties
```

## Properties Tested

- T1 (T1a/T1b/T1c): Trim build-preserving
- T2: Trim idempotence
- T3: Cut closure (no dangling references)
- T4: Containment (nested spans not independently cut)
- T5: Splice integrity (import chain re-pointing)
- T6: Header safety (header lines never modified)
- D4: Source-command ownership (extended to surgery)
- A2: Attribute removal with dead lemma

## Design: TDD-First

Fixtures and expected outcomes are written BEFORE the surgery implementation
is consolidated. The implementation makes them green.

— Medayek 🕯️
