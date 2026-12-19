from kmportfolio_tracker.services import cash_service


# check that an unknown URL returns a JSON 404 response
def test_unknown_url_returns_json_404(client):
    response = client.get("/nope")

    assert response.status_code == 404
    # flask's default wording, same as the handout's http_error
    # kept as is, despite personally finding it awkward
    assert response.get_json() == {
        "error": (
            "The requested URL was not found on the server. "
            "If you entered the URL manually please check your spelling "
            "and try again."
        )
    }


# check that using the wrong HTTP method returns a JSON 405 response
def test_wrong_method_returns_json_405(client):
    response = client.delete("/account")

    assert response.status_code == 405
    assert response.get_json() == {
        "error": "The method is not allowed for the requested URL."
    }


# check that a request with a body that is not JSON is refused
def test_body_that_is_not_json_is_refused(client):
    response = client.post("/assets", data="not json")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"

    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}


# check that an unexpected error returns a general message without exposing details
def test_unexpected_error_returns_calm_500(client, monkeypatch, caplog):
    def broken():
        raise RuntimeError("secret detail")

    monkeypatch.setattr(cash_service, "get_balance", broken)

    response = client.get("/account")

    assert response.status_code == 500
    assert response.get_json() == {
        "error": "Something unexpected went wrong"
    }
    assert "secret detail" not in response.get_data(as_text=True)

    #the full traceback goes to the log instead, so the bug can be found
    assert "Unexpected error on GET /account" in caplog.text
    assert "RuntimeError: secret detail" in caplog.text


# check that refused requests are logged with their method, path, and status
def test_refusal_is_logged_with_method_path_and_status(client, caplog):
    response = client.get("/portfolios/Income/summary")

    assert response.status_code == 404
    assert "Rejected GET /portfolios/Income/summary (404)" in caplog.text