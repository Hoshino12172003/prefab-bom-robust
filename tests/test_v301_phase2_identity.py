"""Verify the full new identity chain against the preserved historical manifest."""
from prefab_v301.adapter import ROOT, digest
from prefab_v301.direct_preflight import semantic_hash
from prefab_v301.phase2_identity import CERTIFICATE, DOCS, NEW_PATH, OLD_PATH, build, json_bytes, read_json


def test_new_phase2_artifacts_are_reproducible_and_unauthorized():
    cert, manifest = build()
    assert (ROOT / DOCS / CERTIFICATE).read_bytes() == json_bytes(cert)
    assert (ROOT / NEW_PATH).read_bytes() == json_bytes(manifest)
    assert manifest["historical_manifest_sha256"] == digest((ROOT / OLD_PATH).read_bytes())
    assert manifest["source_identities"]["phase2_certificate_sha256"] == digest(json_bytes(cert))
    assert manifest["source_identities"]["formula_convention_sha256"] == digest(
        (ROOT / manifest["formula_convention_path"]).read_bytes())
    assert manifest["execution_authorized"] is manifest["direct_backend_ready"] is manifest["receipt_backend_ready"] is False
    assert manifest["observed"] == dict(gurobi_initializations=0, optimize_calls=0, requested_tasks_executed=0)
    assert len(manifest["calls"]) == 18
    assert all(g["execution_authorized"] is False for g in manifest["gates"].values())


def test_phase2_chain_uses_custom_formula_and_resolved_predecessor_hash():
    manifest = read_json(ROOT / NEW_PATH)
    old = read_json(ROOT / OLD_PATH)
    previous = {}
    new_hashes = set()
    for this, legacy in zip(manifest["calls"], old["calls"], strict=True):
        fid = this["fixture_id"]
        assert this["historical_call_id"] == legacy["call_id"]
        assert this["historical_call_sha256"] == legacy["call_sha256"]
        assert this["call_sha256"] != legacy["call_sha256"]
        prior = previous.get(fid)
        assert this["predecessor_call_sha256"] == (prior["call_sha256"] if prior else None)
        assert this["attainment_requires_prior_certificates"] == (prior["call_id"] if prior else None)
        assert this["stage"] == (1 if prior is None else prior["stage"] + 1)
        if prior:
            assert this["locks"] == {**prior["locks"], str(prior["stage"]): prior["expected_stage_optimum"]}
        assert this["source_identity"] == manifest["source_identities"]
        assert this["execution_authorized"] is False
        keys = ("fixture_id", "clock", "mathematical_input_sha256", "phase2_reference_sha256", "profile_sha256",
                "stage", "objective", "expected_stage_optimum", "locks", "source_identity", "predecessor_call_sha256")
        assert semantic_hash({k: this[k] for k in keys}) == this["call_sha256"]
        new_hashes.add(this["call_sha256"])
        previous[fid] = this
    assert len(new_hashes) == 18
    assert all(this["math_sha256"] == legacy["math_sha256"] and this["reference_sha256"] != legacy["reference_sha256"]
               for this, legacy in zip(manifest["fixtures"], old["fixtures"], strict=True))


def test_only_four_second_levels_change_against_historical_pdf():
    cert = read_json(ROOT / DOCS / CERTIFICATE)
    affected = {fid for fid, r in cert["references"].items() if r["changed_levels_vs_pdf"]}
    assert affected == {"B_T3_N2_K0", "B_T3_N2_K1", "B_BUY_RECOVERY_START", "B_BUY_BOUNDARY_RECEIPT"}
    for fid, r in cert["references"].items():
        assert r["changed_levels_vs_pdf"] == (["z2"] if fid in affected else [])
        assert not r["terminal_optima_change_vs_pdf"]
