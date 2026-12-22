import pytest

from coremesh.authorization import Roles, new_token, token_hash

ROLES = Roles("viewer", "editor", "admin")


def test_a_role_may_do_what_the_lower_ones_may():
    assert ROLES.decide("admin", "editor") and ROLES.decide("editor", "editor")
    no = ROLES.decide("viewer", "editor")
    assert not no and no.reason == "refused: needs editor, the caller is viewer"


def test_anything_unmarked_or_unknown_is_refused():
    def unmarked():
        pass

    @ROLES.needs("viewer")
    def marked():
        pass
    assert Roles.required(unmarked) is None and Roles.required(marked) == "viewer"
    assert not ROLES.decide("admin", Roles.required(unmarked))
    assert not ROLES.decide(None, "viewer") and not ROLES.decide("owner", "viewer")
    with pytest.raises(ValueError):
        ROLES.needs("superuser")
    with pytest.raises(ValueError):
        Roles("a", "a")


def test_projects_do_not_share_roles():
    """Each application, and each project in it, decides on its own roles: CoreMesh only compares."""
    other = Roles("risk.read", "risk.assess", "risk.accept")
    assert other.decide("risk.accept", "risk.read") and not other.decide("risk.read", "risk.accept")
    with pytest.raises(ValueError):
        other.decide("admin", "viewer")


def test_tokens_are_random_and_kept_as_hashes():
    a, b = new_token("cm_"), new_token("cm_")
    assert a != b and a.startswith("cm_") and len(a) > 40
    assert token_hash(a) != a and len(token_hash(a)) == 64 and token_hash(a) == token_hash(a)
