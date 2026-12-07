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
