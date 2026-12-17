from unittest.mock import Mock, patch

from morning_paper.museums import cleveland


def test_cleveland_search():
    response = Mock()

    response.json.return_value = {
        "data": [
            {"id": 123},
            {"id": 456},
            {"title": "Missing identifier"},
        ]
    }

    with patch.object(
        cleveland.requests,
        "get",
        return_value=response,
    ) as request:

        results = cleveland.search_artworks(
            "reading",
            limit=3,
        )

    assert results == ["123", "456"]

    params = request.call_args.kwargs["params"]

    assert params["q"] == "reading"
    assert params["cc0"] == 1
    assert params["has_image"] == 1
    assert params["limit"] == 3


def test_cleveland_empty_search():
    response = Mock()
    response.json.return_value = {"data": []}

    with patch.object(
        cleveland.requests,
        "get",
        return_value=response,
    ):
        assert cleveland.search_artworks("test") == []


from morning_paper.museums import met


def test_met_search():
    response = Mock()

    response.json.return_value = {
        "total": 100,
        "objectIDs": [123, 456, 789],
    }

    with patch.object(
        met.requests,
        "get",
        return_value=response,
    ) as request:

        results = met.search_artworks(
            "reading",
            limit=2,
        )

    assert results == ["123", "456"]

    params = request.call_args.kwargs["params"]

    assert params["q"] == "reading"
    assert params["hasImages"] == "true"
    assert params["isPublicDomain"] == "true"
    assert params["offset"] == 0
    assert params["limit"] == 2


def test_met_empty_search():
    response = Mock()

    response.json.return_value = {
        "total": 0,
        "objectIDs": None,
    }

    with patch.object(
        met.requests,
        "get",
        return_value=response,
    ):
        assert met.search_artworks("test") == []


from morning_paper.museums import loc


def test_loc_search():
    response = Mock()

    response.json.return_value = {
        "results": [
            {
                "url": "https://www.loc.gov/item/123/",
                "access_restricted": False,
                "unrestricted": True,
            },
            {
                "url": "https://www.loc.gov/item/456/",
                "access_restricted": True,
            },
            {
                "id": "http://www.loc.gov/item/789/",
                "access_restricted": False,
            },
        ]
    }

    with patch.object(
        loc.requests,
        "get",
        return_value=response,
    ) as request:

        results = loc.search_artworks(
            "book illustration",
            limit=3,
        )

    assert results == ["123", "789"]

    params = request.call_args.kwargs["params"]

    assert params["q"] == "book illustration"
    assert params["fo"] == "json"
    assert params["c"] == 3


def test_loc_duplicate_identifiers():
    response = Mock()

    response.json.return_value = {
        "results": [
            {"url": "https://www.loc.gov/item/123/"},
            {"id": "http://www.loc.gov/item/123/"},
        ]
    }

    with patch.object(
        loc.requests,
        "get",
        return_value=response,
    ):
        assert loc.search_artworks("test") == ["123"]


def test_loc_invalid_identifiers():
    response = Mock()

    response.json.return_value = {
        "results": [
            {},
            {"url": "https://www.loc.gov/photos/"},
            {"url": "https://example.com/item/123/"},
            {"url": "https://www.loc.gov/item/456/",
             "unrestricted": False},
        ]
    }

    with patch.object(
        loc.requests,
        "get",
        return_value=response,
    ):
        assert loc.search_artworks("test") == []


def test_loc_empty_search():
    response = Mock()
    response.json.return_value = {"results": []}

    with patch.object(
        loc.requests,
        "get",
        return_value=response,
    ):
        assert loc.search_artworks("test") == []
