"""Signing a chain head. The statement and context of an application must never change."""

import pytest

pytest.importorskip("cryptography")
from coremesh import anchoring


def test_the_statement_an_application_signs_is_fixed():
    # signatures made before CoreMesh existed sign exactly these bytes
    assert anchoring.statement(3, "ab", "2026-01-01T00:00:00Z") == (
        '{"created_at":"2026-01-01T00:00:00Z","head_hash":"ab","riskmesh_audit_anchor":1,"seq":3}')
    assert anchoring.statement(3, "ab", "t", anchoring.ED25519, app="contractmesh") == (
        '{"contractmesh_audit_anchor":2,"created_at":"t","head_hash":"ab","seq":3,"signature_algorithm":"ed25519"}')
    assert anchoring.pq_context() == b"riskmesh audit anchor"


def test_an_ed25519_signature(tmp_path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.generate()
    pem = anchoring.public_pem(key)
    text = anchoring.statement(1, "h", "t", anchoring.ED25519)
    sig = anchoring.sign(key, text)
    assert anchoring.verify_signature(pem, text, sig, anchoring.ED25519)
    assert not anchoring.verify_signature(pem, text + " ", sig, anchoring.ED25519)
    assert anchoring.key_trusted(pem, [anchoring.key_fingerprint(pem).upper()])
    assert not anchoring.key_trusted(pem, [anchoring.key_id(pem)])


@pytest.mark.skipif(not anchoring.pq_available(), reason="ML-DSA needs cryptography 48 with OpenSSL 3.5")
def test_a_hybrid_signature_holds_only_in_its_own_application(tmp_path):
    path, _ = anchoring.generate_key(tmp_path / "key.pem")
    key = anchoring.load_private_key(str(path))
    pem = anchoring.public_pem(key)
    text = anchoring.statement(1, "h", "t", anchoring.HYBRID, app="assurancemesh")
    sig = anchoring.sign(key, text, anchoring.pq_context("assurancemesh"))
    assert anchoring.verify_signature(pem, text, sig, anchoring.HYBRID, anchoring.pq_context("assurancemesh"))
    assert not anchoring.verify_signature(pem, text, sig, anchoring.HYBRID, anchoring.pq_context("riskmesh"))
    ed_only = sig.split(".")[0]
    assert not anchoring.verify_signature(pem, text, ed_only, anchoring.HYBRID, anchoring.pq_context("assurancemesh"))


def test_an_unknown_algorithm_is_refused():
    from coremesh.errors import ValidationError
    with pytest.raises(ValidationError, match="Unknown signature algorithm"):
        anchoring.verify_signature("", "t", "s", "rsa")
