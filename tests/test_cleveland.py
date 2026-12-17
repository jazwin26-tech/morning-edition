import pytest

from morning_paper.museums import cleveland


@pytest.mark.parametrize(
    "license_status,expected_status,eligible",
    [
        ("CC0", "cc0", True),
        (None, "unknown", False),
        ("Copyrighted", "unknown", False),
    ],
)
def test_normalized_rights(
    license_status,
    expected_status,
    eligible,
):
    raw = {
        "id": 123,
        "title": "Test artwork",
        "share_license_status": license_status,
        "images": {
            "web": {
                "url": "https://example.com/art.jpg"
            }
        },
    }

    metadata = cleveland.adapt_artwork(raw)

    assert "rights" in metadata

    rights = metadata["rights"]

    assert rights["status"] == expected_status

    assert rights["eligible_for_publication"] is eligible

    assert rights["source"] == metadata["institution"]

    assert metadata["rights_license"] == license_status

    assert metadata["isPublicDomain"] is eligible
