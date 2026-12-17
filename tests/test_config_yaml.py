"""Tests for strict configuration loading."""

import pytest

from morning_paper.config_yaml import (
    DuplicateKeyError,
    load_yaml,
)


def test_valid_yaml(tmp_path):
    path = tmp_path / "config.yml"

    path.write_text(
        "name: Example\nstatus: active\n",
        encoding="utf-8",
    )

    assert load_yaml(path) == {
        "name": "Example",
        "status": "active",
    }


def test_duplicate_top_level_key(tmp_path):
    path = tmp_path / "config.yml"

    path.write_text(
        "status: excluded\nstatus: active\n",
        encoding="utf-8",
    )

    with pytest.raises(DuplicateKeyError):
        load_yaml(path)


def test_duplicate_nested_key(tmp_path):
    path = tmp_path / "config.yml"

    path.write_text(
        "publication:\n"
        "  status: excluded\n"
        "  status: active\n",
        encoding="utf-8",
    )

    with pytest.raises(DuplicateKeyError):
        load_yaml(path)


def test_same_key_in_separate_records(tmp_path):
    path = tmp_path / "config.yml"

    path.write_text(
        "first:\n"
        "  status: active\n"
        "second:\n"
        "  status: inactive\n",
        encoding="utf-8",
    )

    result = load_yaml(path)

    assert result["first"]["status"] == "active"
    assert result["second"]["status"] == "inactive"


def test_error_identifies_duplicate_key(tmp_path):
    path = tmp_path / "config.yml"

    path.write_text(
        "status: excluded\nstatus: active\n",
        encoding="utf-8",
    )

    with pytest.raises(
        DuplicateKeyError,
        match="Duplicate YAML key 'status' at line 2",
    ):
        load_yaml(path)
