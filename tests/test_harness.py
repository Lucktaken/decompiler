from types import SimpleNamespace

import pytest

from label.harness import (
    ARGUMENT_COUNT_ERROR,
    RETURN_PRESENCE_ERROR,
    AdapterError,
    adapt,
)
from models.interface_analysis import arity_category, source_references


@pytest.fixture
def record():
    return SimpleNamespace(
        args=["value"],
        data={"signature": ["int", "int"]},
        pairs=[{"input": {"value": 8}, "output": {"result": 9}}],
        spec={"returnvarname": ["result"]},
        types={"value": "int32", "result": "int32"},
    )


@pytest.mark.parametrize("signature", ["void", "int value, int extra", "int value, ..."])
def test_adapter_rejects_argument_count(record, signature):
    with pytest.raises(AdapterError, match=ARGUMENT_COUNT_ERROR):
        adapt(record, f"int recovered({signature}) {{ return 9; }}", "retdec")


def test_adapter_calls_with_the_expected_return(record):
    driver = adapt(record, "int recovered(int value) { return value + 1; }", "retdec")
    assert "return (int32_t)__si_recovered((int)(__si_arg0));" in driver


@pytest.mark.parametrize("ignore", [False, True])
def test_missing_required_return_remains_a_failure(record, ignore):
    with pytest.raises(AdapterError, match=RETURN_PRESENCE_ERROR):
        adapt(record, "void recovered(int value) { return; }", "retdec", ignore_extra_return=ignore)


def test_extra_return_can_be_ignored_only_by_the_relaxed_variant(record):
    record.spec["returnvarname"] = []
    record.data["signature"][0] = "void"
    record.pairs[0]["output"] = {}
    candidate = "int recovered(int value) { return value; }"
    with pytest.raises(AdapterError, match=RETURN_PRESENCE_ERROR):
        adapt(record, candidate, "retdec")
    driver = adapt(record, candidate, "retdec", ignore_extra_return=True)
    assert "static void __si_target(int32_t __si_arg0) { __si_recovered((int)(__si_arg0)); }" in driver


def test_argument_audit_counts_references_in_the_body():
    original = SimpleNamespace(
        args=["used", "unused"],
        name="original",
        source="int original(int used, int unused) { /* unused */ return used; }",
    )
    referenced = source_references(original)
    assert referenced == 1
    assert arity_category(2, 1, referenced) == "compatible_with_unreferenced_arguments"
    assert arity_category(2, 0, referenced) == "fewer_slots_than_source_references"
