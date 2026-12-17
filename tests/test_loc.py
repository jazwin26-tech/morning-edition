import pytest

from morning_paper.museums.loc import adapt_artwork


@pytest.fixture
def loc_record():
    return {
        "unrestricted": True,
        "item": {
            "title": "Test Stereograph",
            "control_number": "",
            "url": "https://www.loc.gov/item/123456/",
            "creators": None,
            "contributor_names": ["Test Publisher"],
            "date": "1901-01-01",
            "medium": ["Photographic stereograph"],
            "rights_advisory":
                "No known restrictions on publication.",
            "rights_information":
                "No known restrictions on publication.",
            "access_restricted": False,
            "display_offsite": True,
        },
        "resources": [
            {
                "files": [[
                    {
                        "mimetype": "image/tiff",
                        "url": "https://example.com/master.tif",
                        "width": 4000,
                        "height": 2000,
                    },
                    {
                        "mimetype": "image/jpeg",
                        "url": "https://example.com/small.jpg",
                        "width": 150,
                        "height": 80,
                    },
                    {
                        "mimetype": "image/jpeg",
                        "url": "https://example.com/large.jpg",
                        "width": 1024,
                        "height": 545,
                    },
                ]]
            }
        ],
    }


def test_identifier_fallback(loc_record):
    art = adapt_artwork(loc_record)

    assert art["objectID"] == "123456"
    assert art["provider"] == "loc"


def test_contributor_fallback(loc_record):
    art = adapt_artwork(loc_record)

    assert art["artistDisplayName"] == "Test Publisher"


def test_image_selection(loc_record):
    art = adapt_artwork(loc_record)

    assert art["primaryImage"] == (
        "https://example.com/large.jpg"
    )
    assert art["image_width"] == 1024
    assert art["image_mimetype"] == "image/jpeg"


def test_manual_rights_review(loc_record):
    rights = adapt_artwork(loc_record)["rights"]

    assert rights["status"] == "no_known_restrictions"
    assert rights["review_status"] == "pending"
    assert rights["eligible_for_publication"] is False


def test_restricted_access(loc_record):
    loc_record["item"]["access_restricted"] = True

    rights = adapt_artwork(loc_record)["rights"]

    assert rights["status"] == "restricted"
    assert rights["eligible_for_publication"] is False


def test_missing_rights(loc_record):
    loc_record["item"].pop("rights_advisory")
    loc_record["item"].pop("rights_information")

    rights = adapt_artwork(loc_record)["rights"]

    assert rights["status"] == "unknown"
    assert rights["eligible_for_publication"] is False


def test_conflicting_rights(loc_record):
    loc_record["item"]["rights_information"] = (
        "Publication restricted."
    )

    rights = adapt_artwork(loc_record)["rights"]

    assert rights["status"] == "unknown"
    assert rights["eligible_for_publication"] is False


def test_missing_images(loc_record):
    loc_record["resources"] = []

    art = adapt_artwork(loc_record)

    assert art["primaryImage"] == ""
