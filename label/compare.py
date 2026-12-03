"""One typed comparator shared by the reference and recovered functions."""

import math

from .dataset import ARRAY


def equal(tag, actual, expected):
    array = ARRAY.fullmatch(tag)
    if array:
        return (isinstance(actual, list) and isinstance(expected, list)
                and len(actual) == len(expected) == int(array[2])
                and all(equal(array[1], a, b) for a, b in zip(actual, expected)))
    if tag.startswith("float"):
        if not isinstance(actual, (int, float)) or not isinstance(expected, (int, float)):
            return False
        if math.isnan(actual) or math.isnan(expected):
            return math.isnan(actual) and math.isnan(expected)
        if tag == "float32":
            return math.isclose(actual, expected, rel_tol=1e-5)
        return math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-12)
    if tag == "string":
        return isinstance(actual, str) and actual == expected
    if tag == "bool":
        return isinstance(actual, bool) and actual == expected
    return type(actual) is int and actual == expected


def mismatches(types, actual, expected):
    if not isinstance(actual, dict):
        return sorted(expected)
    return [name for name in sorted(expected) if name not in actual
            or not equal(types[name], actual[name], expected[name])]
