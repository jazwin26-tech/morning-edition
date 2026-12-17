import io
from unittest.mock import Mock, patch

import pytest
from PIL import Image

from morning_paper import acquisition, art_review


@pytest.fixture
def isolated_collection(tmp_path, monkeypatch):
    monkeypatch.setattr(
        art_review, "QUEUE", tmp_path / "reviews"
    )

    monkeypatch.setattr(
        acquisition, "COLLECTION", tmp_path / "collection"
    )

    return tmp_path / "collection"


def sample_metadata(status="no_known_restrictions"):
    return {
        "provider": "test",
        "objectID": "001",
        "title": "Test Artwork",
        "institution": "Test Museum",
        "primaryImage": "https://example.com/art.jpg",
        "rights": {
            "status": status,
            "statement": "Test rights statement",
            "review_status": "approved",
        },
    }


@pytest.mark.parametrize(
    "collection_status",
    ["declined", "pending"],
)
def test_collection_decision_blocks_download(
    isolated_collection,
    collection_status,
):
    metadata = sample_metadata()

    art_review.enqueue_artwork({}, metadata)

    if collection_status == "declined":
        art_review.review_artwork(
            "test_001",
            collection_status="declined",
            rights_review="approved",
            reviewed_by="Test Reviewer",
            notes="Synthetic test.",
        )

    with patch.object(
        acquisition.requests, "get"
    ) as download:

        with pytest.raises(
            ValueError,
            match="collection or rights review",
        ):
            acquisition.acquire_artwork(
                "test", {}, metadata
            )

        download.assert_not_called()

    assert not isolated_collection.exists()


def test_manual_review_required(
    isolated_collection,
):
    metadata = sample_metadata()

    with patch.object(
        acquisition.requests, "get"
    ) as download:

        with pytest.raises(
            ValueError,
            match="Persistent manual review required",
        ):
            acquisition.acquire_artwork(
                "test", {}, metadata
            )

        download.assert_not_called()

    assert not isolated_collection.exists()


def test_public_domain_acquisition(
    isolated_collection,
):
    metadata = sample_metadata("public_domain")

    buffer = io.BytesIO()

    Image.new(
        "RGB", (20, 20), "white"
    ).save(buffer, format="JPEG")

    response = Mock()
    response.content = buffer.getvalue()

    with patch.object(
        acquisition.requests,
        "get",
        return_value=response,
    ) as download:

        folder = acquisition.acquire_artwork(
            "test", {}, metadata
        )

        download.assert_called_once()

    assert (folder / "original.jpg").exists()
    assert (folder / "metadata.json").exists()
    assert (folder / "source_metadata.json").exists()


def approved_artwork():
    metadata = sample_metadata()

    art_review.enqueue_artwork({}, metadata)

    art_review.review_artwork(
        "test_001",
        collection_status="accepted",
        rights_review="approved",
        reviewed_by="Test Reviewer",
        notes="Synthetic approval test.",
    )

    return metadata


def test_approved_manual_acquisition(
    isolated_collection,
):
    metadata = approved_artwork()

    buffer = io.BytesIO()

    Image.new(
        "RGB", (20, 20), "white"
    ).save(buffer, format="JPEG")

    response = Mock()
    response.content = buffer.getvalue()

    with patch.object(
        acquisition.requests,
        "get",
        return_value=response,
    ) as download:

        folder = acquisition.acquire_artwork(
            "test", {}, metadata
        )

        download.assert_called_once()

    assert (folder / "original.jpg").exists()


@pytest.mark.parametrize(
    "changed_field,expected_error",
    [
        ("rights", "Artwork rights changed"),
        ("image", "Artwork image changed"),
    ],
)
def test_changed_metadata_blocks_acquisition(
    isolated_collection,
    changed_field,
    expected_error,
):
    metadata = approved_artwork()

    if changed_field == "rights":
        metadata["rights"]["statement"] = (
            "Updated institutional rights statement"
        )

    elif changed_field == "image":
        metadata["primaryImage"] = (
            "https://example.com/different.jpg"
        )

    with patch.object(
        acquisition.requests, "get"
    ) as download:

        with pytest.raises(
            ValueError,
            match=expected_error,
        ):
            acquisition.acquire_artwork(
                "test", {}, metadata
            )

        download.assert_not_called()

    assert not isolated_collection.exists()
