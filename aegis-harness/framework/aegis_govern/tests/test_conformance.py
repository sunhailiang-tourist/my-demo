from aegis_govern.core.conformance.eval import run_all


def test_conformance_he_all_green():
    results = run_all()
    assert all(r.ok for r in results), [f"{r.id}:{r.detail}" for r in results if not r.ok]
