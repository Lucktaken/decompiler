"""Every pipeline module must still import, so moved or renamed code fails here first."""

import importlib
import pkgutil

import pytest

PACKAGES = ("label", "features", "models", "reporting")
MODULES = sorted(f"{package}.{info.name}" for package in PACKAGES
                 for info in pkgutil.iter_modules(importlib.import_module(package).__path__))


def test_every_package_has_modules():
    for package in PACKAGES:
        assert any(name.startswith(package+".") for name in MODULES), package


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    importlib.import_module(name)
