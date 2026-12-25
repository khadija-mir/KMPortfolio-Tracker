import pytest

from kmportfolio_tracker.services import cash_service


def test_unknown_url_returns_json_404(client):
    response = client.get("/nope")

    assert response.status_code == 404
    # keep Flask's wording because the handout's http_error uses it too, even if I think it's awkward
    assert response.get_json() == {
        "error": (
            "The requested URL was not found on the server. "
            "If you entered the URL manually please check your spelling "
            "and try again."
        )
    }


def test_wrong_method_returns_json_405(client):
    response = client.delete("/account")

    assert response.status_code == 405
    assert response.get_json() == {
        "error": "The method is not allowed for the requested URL."
    }


def test_body_that_is_not_json_is_refused(client):
    response = client.post("/assets", data="not json")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"

    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}


def test_unexpected_error_returns_calm_500(client, monkeypatch, caplog):
    def broken():
        raise RuntimeError("secret detail")

    monkeypatch.setattr(cash_service, "get_balance", broken)

    response = client.get("/account")

    assert response.status_code == 500
    assert response.get_json() == {"error": "Something unexpected went wrong"}
    assert "secret detail" not in response.get_data(as_text=True)

    # the full traceback goes to the log instead, so the bug can be found
    assert "Unexpected error on GET /account" in caplog.text
    assert "RuntimeError: secret detail" in caplog.text


def test_refusal_is_logged_with_method_path_and_status(client, caplog):
    response = client.get("/portfolios/Income/summary")

    assert response.status_code == 404
    assert "Rejected GET /portfolios/Income/summary (404)" in caplog.text


@pytest.mark.parametrize(
    ("url", "body", "field"),
    [
        (
            "/account/deposits",
            {"amount": "10.00", "bonus": "5"},
            "bonus",
        ),
        (
            "/assets",
            {"ticker": "IBM", "name": "IBM", "price": "1"},
            "price",
        ),
        (
            "/portfolios",
            {"name": "Income", "strategy": "x", "owner": "me"},
            "owner",
        ),
    ],
    ids=["deposit", "asset", "portfolio"],
)
def test_extra_fields_are_refused_without_changing_data(
    funded_client, url, body, field
):
    # extra fields are refused on every endpoint, so unexpected fields can't slip through
    response = funded_client.post(url, json=body)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"
    assert response.get_json()["problems"][0]["field"] == field

    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}
    assert funded_client.get("/assets").get_json() == {
        "assets": [{"ticker": "AAPL", "name": "Apple Inc."}]
    }
    assert funded_client.get("/portfolios").get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }
