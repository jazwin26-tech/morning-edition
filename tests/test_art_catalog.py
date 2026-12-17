import json

import pytest

from morning_paper import art_catalog


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    collection = tmp_path / "acquisitions"
    collection.mkdir()

    registry = tmp_path / "registry.json"

    monkeypatch.setattr(art_catalog, "ROOT", tmp_path)
    monkeypatch.setattr(art_catalog, "COLLECTION", collection)
    monkeypatch.setattr(art_catalog, "REGISTRY", registry)

    folder = collection / "met_123"
    folder.mkdir()

    metadata = {
        "title": "Test artwork",
        "personal_collection": True,
        "personal_selected_at": "2026-12-15T00:00:00+00:00",
        "personal_rating": None,
        "acquisition_method": "manual",
        "rights": {
            "status": "public_domain",
            "review_status": "not_required",
        },
    }

    path = folder / "metadata.json"
    path.write_text(json.dumps(metadata))
    (folder / "original.jpg").write_bytes(b"test image")

    return registry, path


def test_new_record_metadata(catalog):
    registry, path = catalog

    art_catalog.synchronize_catalog()

    record = json.loads(registry.read_text())[0]

    assert record["personal_collection"] is True
    assert record["personal_selected_at"]
    assert record["personal_rating"] is None
    assert record["acquisition_method"] == "manual"


def test_existing_record_refresh(catalog):
    registry, path = catalog

    registry.write_text(json.dumps([{
        "id": "met_123",
        "times_featured": 3,
        "last_featured": "2026-12-14",
    }]))

    art_catalog.synchronize_catalog()

    record = json.loads(registry.read_text())[0]

    assert record["personal_collection"] is True
    assert record["acquisition_method"] == "manual"
    assert record["times_featured"] == 3
    assert record["last_featured"] == "2026-12-14"


def test_membership_change(catalog):
    registry, path = catalog

    art_catalog.synchronize_catalog()

    metadata = json.loads(path.read_text())
    metadata["personal_collection"] = False
    metadata["personal_selected_at"] = None
    path.write_text(json.dumps(metadata))

    art_catalog.synchronize_catalog()

    record = json.loads(registry.read_text())[0]

    assert record["personal_collection"] is False
    assert record["personal_selected_at"] is None


def test_ineligible_record_excluded(catalog):
    registry, path = catalog

    art_catalog.synchronize_catalog()

    metadata = json.loads(path.read_text())
    metadata["rights"]["status"] = "restricted"
    path.write_text(json.dumps(metadata))

    art_catalog.synchronize_catalog()

    assert json.loads(registry.read_text()) == []
    assert path.exists()
    assert (path.parent / "original.jpg").exists()
