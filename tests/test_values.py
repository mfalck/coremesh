import datetime as dt

import pytest

from coremesh.errors import ValidationError
from coremesh.values import date_of, one_of, ref


def test_values_are_checked_with_a_message_that_says_what():
    assert one_of("A", ("A", "B"), "x") == "A"
    with pytest.raises(ValidationError, match="The state must be one of A, B"):
        one_of("C", ("A", "B"), "The state")
    assert date_of("2026-12-21", "d") == dt.date(2026, 12, 21) and date_of("", "d") is None
    with pytest.raises(ValidationError, match="must be a date"):
        date_of("21/12/2026", "The deadline")


def test_a_reference_keeps_only_its_four_keys_and_its_application():
    r = ref({"app": "riskmesh", "type": "risk", "id": "r-1", "label": "Outage", "extra": "dropped"}, app="riskmesh")
    assert r == {"app": "riskmesh", "type": "risk", "id": "r-1", "label": "Outage"}
    with pytest.raises(ValidationError, match="must be in assurancemesh"):
        ref(r, "The control", app="assurancemesh")
    with pytest.raises(ValidationError, match="type and an id"):
        ref({"app": "riskmesh", "type": "risk", "id": " "})
    with pytest.raises(ValidationError, match="app must be one of"):
        ref({"app": "elsewhere", "type": "x", "id": "1"})
    with pytest.raises(ValidationError, match="type must be one of"):
        ref(r, types=("control",))
