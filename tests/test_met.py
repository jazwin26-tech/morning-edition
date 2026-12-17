from morning_paper.museums.met import adapt_artwork


def test_public_domain_artwork():
    raw = {
        "objectID": 123,
        "title": "Test Artwork",
        "isPublicDomain": True,
    }

    art = adapt_artwork(raw)

    assert art["provider"] == "met"
    assert art["objectID"] == 123
    assert art["rights"]["status"] == "public_domain"
    assert art["rights"]["eligible_for_publication"] is True


def test_unknown_rights():
    raw = {
        "objectID": 123,
        "isPublicDomain": False,
    }

    art = adapt_artwork(raw)

    assert art["rights"]["status"] == "unknown"
    assert art["rights"]["eligible_for_publication"] is False


def test_original_metadata_preserved():
    raw = {
        "objectID": 123,
        "isPublicDomain": True,
        "title": "Test Artwork",
        "artistDisplayName": "Test Artist",
        "medium": "Engraving",
    }

    before = dict(raw)

    art = adapt_artwork(raw)

    assert raw == before
    assert art["title"] == raw["title"]
    assert art["artistDisplayName"] == raw["artistDisplayName"]
    assert art["medium"] == raw["medium"]
