"""Surgery-layer tests (T3-T6, scope balance, mutual blocks).

Runs ule_surgery.py plan+apply on the trim_fixtures and asserts the
expected.json contracts. Pure-python; no Lean needed (compile-level
validation happens in integration, not here).
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent
SURGERY = ROOT.parent / 'src' / 'ule_surgery.py'
FX = ROOT / 'trim_fixtures'


def run_fixture(name, tmp):
    fx = FX / name
    work = tmp / name
    shutil.copytree(fx / 'src', work / 'src')
    plan = work / 'plan.json'
    r = subprocess.run([sys.executable, str(SURGERY), 'plan',
                        '--src', str(work / 'src'),
                        '--dead', str(fx / 'census.tsv'),
                        '--spans', str(fx / 'spans.jsonl'),
                        '--fully-dead', str(fx / 'fully_dead.txt'),
                        '--out', str(plan)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    r = subprocess.run([sys.executable, str(SURGERY), 'apply',
                        '--src', str(work / 'src'),
                        '--plan', str(plan)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return work / 'src', json.load(open(fx / 'expected.json'))


def collect_text(src):
    txt = {}
    for p in src.rglob('*.lean'):
        txt[p.stem] = p.read_text()
    return txt


def check_expectations(src, exp):
    all_text = '\n'.join(collect_text(src).values())
    for frag in exp.get('must_survive_text', []):
        assert frag in all_text, f'MISSING expected text: {frag!r}'
    for frag in exp.get('must_not_survive', []):
        assert frag not in all_text, f'DEAD TEXT SURVIVED: {frag!r}'
    for m in exp.get('deleted_modules', []):
        assert not (src / f'{m}.lean').exists(), f'{m} not deleted'


def test_t23_containment(tmp_path):
    src, exp = run_fixture('t23', tmp_path)
    check_expectations(src, exp)


def test_t24_splice_chain(tmp_path):
    src, exp = run_fixture('t24', tmp_path)
    check_expectations(src, exp)
    s = (src / 'S.lean').read_text()
    assert 'import C' in s and 'import A' not in s and 'import B' not in s


def test_t25_header_safety(tmp_path):
    src, exp = run_fixture('t25', tmp_path)
    check_expectations(src, exp)


def test_t26_scope_balance(tmp_path):
    src, exp = run_fixture('t26', tmp_path)
    check_expectations(src, exp)


def test_t26b_delimiter_inside_span(tmp_path):
    src, exp = run_fixture('t26b', tmp_path)
    check_expectations(src, exp)
    d = (src / 'Defs.lean').read_text()
    assert d.count('namespace') == d.count('end '), 'scope unbalanced'


# ─── CST-engine contract tests (Test28-35: adversarial formatting) ──────
# These fixtures are DESIGNED to defeat line-based trimming — correct
# output is only reachable via syntax-node (byte-range) surgery. They run
# against ule_surgery.py's CST mode (--cst-table), which consumes the
# command-node table emitted by ule_cst.lean. Until the CST engine lands,
# these tests are EXPECTED RED (that's the TDD point).

import re as _re


def normalize(text):
    """Parse-equivalence normalization: collapse whitespace runs, drop
    blank lines — two sources that parse identically compare equal.
    Byte-honest: operates on raw text, no decode/encode round-trips."""
    lines = [ln.rstrip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln.strip()]
    return '\n'.join(_re.sub(r'\s+', ' ', ln) for ln in lines)


CST_FIXTURES = ['t28', 't29', 't30', 't31', 't32', 't33', 't34', 't35']


def run_cst_fixture(name, tmp):
    """Like run_fixture but expects the CST pipeline:
    1. ule_cst table for each src file (JSONL, written by ule_cst.lean —
       or by the test harness calling it),
    2. ule_surgery.py plan --cst-table TABLE ...,
    3. apply, then parse-equivalence check vs reference_defs."""
    fx = FX / name
    work = tmp / name
    shutil.copytree(fx / 'src', work / 'src')
    # elan needs a toolchain pin to resolve `lean` outside a project:
    (work / 'src' / 'lean-toolchain').write_text('leanprover/lean4:v4.33.1\n')
    table = work / 'cst_table.jsonl'
    # The CST extractor is invoked by the harness (needs Lean toolchain);
    # on machines without Lean, skip (integration runs on the enclave).
    import shutil as _sh
    lean_cmd = os.environ.get('ULE_LEAN_CMD')
    if lean_cmd is None and _sh.which('lean') is None:
        import pytest
        pytest.skip('lean toolchain not available for CST extraction')
    base = lean_cmd.split() if lean_cmd else ['lean']
    r = subprocess.run(base + ['--run',
                        str(ROOT.parent / 'src' / 'ule_cst.lean'),
                        str(work / 'src'), str(table)],
                       capture_output=True, text=True, cwd=str(work / 'src'))
    assert r.returncode == 0, f'ule_cst failed: {r.stderr}'
    plan = work / 'plan.json'
    r = subprocess.run([sys.executable, str(SURGERY), 'plan',
                        '--src', str(work / 'src'),
                        '--dead', str(fx / 'census.tsv'),
                        '--cst-table', str(table),
                        '--fully-dead', str(fx / 'fully_dead.txt'),
                        '--out', str(plan)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    r = subprocess.run([sys.executable, str(SURGERY), 'apply',
                        '--src', str(work / 'src'),
                        '--plan', str(plan)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    exp = json.load(open(fx / 'expected.json'))
    got = (work / 'src' / 'Defs.lean').read_bytes().decode('utf-8')
    want = exp['reference_defs']
    assert normalize(got) == normalize(want), (
        f'{name}: trimmed Defs.lean does not parse-match reference\n'
        f'--- got ---\n{got}\n--- want ---\n{want}')


def test_t28_multi_decl_one_line(tmp_path):
    run_cst_fixture('t28', tmp_path)


def test_t29_one_decl_many_lines(tmp_path):
    run_cst_fixture('t29', tmp_path)


def test_t30_dead_between_live_same_line(tmp_path):
    run_cst_fixture('t30', tmp_path)


def test_t31_comment_camouflage(tmp_path):
    run_cst_fixture('t31', tmp_path)


def test_t32_where_and_termination(tmp_path):
    run_cst_fixture('t32', tmp_path)


def test_t33_attributes_and_doc(tmp_path):
    run_cst_fixture('t33', tmp_path)


def test_t34_unicode_byte_offsets(tmp_path):
    run_cst_fixture('t34', tmp_path)


def test_t35_set_option_conservative(tmp_path):
    run_cst_fixture('t35', tmp_path)
