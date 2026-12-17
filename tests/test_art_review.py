import pytest

from morning_paper.art_review import acquisition_eligible


@pytest.mark.parametrize(
    "collection_status,rights_review,expected",
    [
        ("accepted", "approved", True),
        ("accepted", "pending", False),
        ("pending", "approved", False),
        ("pending", "pending", False),
        ("declined", "approved", False),
        ("declined", "pending", False),
    ],
)
def test_acquisition_eligibility(
    collection_status,
    rights_review,
    expected,
):
    record = {
        "collection_status": collection_status,
        "metadata": {
            "rights": {
                "status": "no_known_restrictions",
                "review_status": rights_review,
            }
        },
    }

    assert acquisition_eligible(record) is expected


def test_subsequent_rights_review(tmp_path, monkeypatch):
    from morning_paper import art_review

    monkeypatch.setattr(
        art_review, "QUEUE", tmp_path
    )

    metadata = {
        "provider": "test",
        "objectID": "002",
        "title": "Test Artwork",
        "rights": {
            "status": "no_known_restrictions",
            "review_status": "pending",
        },
    }

    art_review.enqueue_artwork({}, metadata)

    first = art_review.review_artwork(
        "test_002",
        collection_status="accepted",
        rights_review="pending",
        reviewed_by="Test Reviewer",
        notes="Additional rights research required.",
    )

    assert not art_review.acquisition_eligible(first)

    second = art_review.review_artwork(
        "test_002",
        collection_status="accepted",
        rights_review="approved",
        reviewed_by="Test Reviewer",
        notes="Rights research completed.",
    )

    assert art_review.acquisition_eligible(second)

    history = second["review_history"]

    assert len(history) == 1
    assert history[0]["rights"]["review_status"] == "pending"
    assert history[0]["review_notes"] == (
        "Additional rights research required."
    )

    saved = art_review.get_review("test_002")

    assert saved == second
