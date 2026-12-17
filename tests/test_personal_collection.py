import json

import pytest

from morning_paper import personal_collection


@pytest.fixture
def artwork(tmp_path, monkeypatch):
    monkeypatch.setattr(
        personal_collection,
        "COLLECTION",
        tmp_path,
    )

    folder = tmp_path / "met_123"
    folder.mkdir()

    metadata = {
        "title": "Test artwork",
        "personal_collection": False,
        "personal_selected_at": None,
        "personal_rating": None,
        "acquisition_method": "automatic_discovery",
        "rights": {
            "status": "public_domain",
            "review_status": "not_required",
        },
    }

    (folder / "metadata.json").write_text(
        json.dumps(metadata)
    )

    (folder / "original.jpg").write_bytes(
        b"test image"
    )

    return folder


def test_add_membership(artwork):
    result = personal_collection.set_membership(
        "met_123", selected=True
    )

    assert result["personal_collection"] is True
    assert result["personal_selected_at"]
    assert result["personal_rating"] is None

    saved = json.loads(
        (artwork / "metadata.json").read_text()
    )

    assert saved == result


def test_repeated_selection(artwork):
    first = personal_collection.set_membership(
        "met_123", selected=True
    )

    second = personal_collection.set_membership(
        "met_123", selected=True
    )

    assert (
        first["personal_selected_at"]
        == second["personal_selected_at"]
    )


def test_remove_membership(artwork):
    personal_collection.set_membership(
        "met_123", selected=True
    )

    result = personal_collection.set_membership(
        "met_123", selected=False
    )

    assert result["personal_collection"] is False
    assert result["personal_selected_at"] is None
    assert (artwork / "original.jpg").exists()
    assert result["acquisition_method"] == (
        "automatic_discovery"
    )


def test_unknown_artwork(artwork):
    with pytest.raises(FileNotFoundError):
        personal_collection.set_membership(
            "met_999", selected=True
        )


def test_ineligible_artwork(artwork):
    path = artwork / "metadata.json"
    metadata = json.loads(path.read_text())

    metadata["rights"]["status"] = "restricted"

    path.write_text(json.dumps(metadata))

    with pytest.raises(ValueError):
        personal_collection.set_membership(
            "met_123", selected=True
        )


def test_invalid_membership(artwork):
    with pytest.raises(ValueError):
        personal_collection.set_membership(
            "met_123", selected="yes"
        )
