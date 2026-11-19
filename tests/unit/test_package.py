"""Placeholder so the CI test job has something to run until real tests land."""

import yti_mcp


def test_package_imports() -> None:
    assert yti_mcp.__version__
