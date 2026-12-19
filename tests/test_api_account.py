import pytest


# check that a new account starts with a zero balance
def test_new_account_balance_is_zero(client):
    # get the current balance without adding any money
    response = client.get("/account")

    assert response.status_code == 200
    assert response.get_json() == {"cash_balance": "0.00"}


# check that depositing money adds to the existing balance
def test_deposit_adds_to_the_balance(funded_client):
    # deposit $250.50 into the account that starts with $1,000
    response = funded_client.post(
        "/account/deposits",
        json={"amount": "250.50"},
    )

    # $1,000.00 + $250.50 = $1,250.50
    assert response.status_code == 200
    assert response.get_json() == {"cash_balance": "1250.50"}

    # check the balance is still correct when requested again
    balance = funded_client.get("/account")
    assert balance.status_code == 200
    assert balance.get_json() == {"cash_balance": "1250.50"}


# check that invalid deposits are refused without changing the balance
@pytest.mark.parametrize(
    "body",
    [
        {"amount": 250.5},
        {},
        {"amount": "0"},
        {"amount": "-5.00"},
        {"amount": "10.555"},
    ],
    ids=["number not text", "missing amount", "zero", "negative", "fraction of a cent"],
)
def test_invalid_deposit_is_refused_without_changing_balance(funded_client, body):
    # try the deposit with an invalid amount
    response = funded_client.post("/account/deposits", json=body)

    assert response.status_code == 400

    # check that the API identifies the invalid request and its field
    error = response.get_json()
    assert error["error"] == "Invalid request"
    assert error["problems"][0]["field"] == "amount"

    # check that the refused deposit did not change the balance
    balance = funded_client.get("/account")
    assert balance.status_code == 200
    assert balance.get_json() == {"cash_balance": "1000.00"}


# check that deposits at or above the database limit are refused
@pytest.mark.parametrize(
    "amount",
    ["1e30", "1000000000"],
    ids=["extremely large", "at the limit"],
)
def test_deposit_that_is_too_large_is_refused(funded_client, amount):
    response = funded_client.post(
        "/account/deposits",
        json={"amount": amount},
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Deposit amount is too large."}

    balance = funded_client.get("/account")
    assert balance.status_code == 200
    assert balance.get_json() == {"cash_balance": "1000.00"}
