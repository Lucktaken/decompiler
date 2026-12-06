import pytest

from label.compare import equal, mismatches


@pytest.mark.parametrize(("tag", "actual", "expected", "same"), [
    ("float32", 1 + 5e-6, 1.0, True),
    ("float32", 1 + 2e-5, 1.0, False),
    ("float32", 1e-14, 0.0, False),
    ("float64", 1 + 5e-10, 1.0, True),
    ("float64", 1 + 2e-9, 1.0, False),
    ("float64", 1e-12, 0.0, True),
    ("float64", 1.01e-12, 0.0, False),
    ("float64", float("nan"), float("nan"), True),
    ("float64", float("nan"), 0.0, False),
])
def test_float_comparison(tag, actual, expected, same):
    assert equal(tag, actual, expected) is same


def test_array_comparison_checks_shape_type_and_elements():
    assert equal("array(float64#2)", [2.0, 1e-12], [2.0 + 1e-10, 0.0])
    assert not equal("array(int32#2)", [1], [1])
    assert not equal("array(int32#2)", (1, 2), [1, 2])
    assert not equal("array(int32#2)", [1, True], [1, 1])


def test_liveout_mismatches_use_exact_strings_and_list_missing_values():
    types = {"text": "string", "output": "int32", "flag": "bool"}
    expected = {"text": "value\n", "output": 7, "flag": True}
    assert mismatches(types, expected, expected) == []
    assert mismatches(types, {"text": "value", "flag": 1}, expected) == ["flag", "output", "text"]
    assert not equal("string", 7, "7")
