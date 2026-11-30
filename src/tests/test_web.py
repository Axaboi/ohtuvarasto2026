from unittest.mock import patch

from index import create_app


def make_client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def post_form(client, path, data):
    return client.post(path, data=data, headers={"Origin": "http://localhost"})


def test_home_page_lists_created_warehouses():
    client = make_client()
    post_form(client, "/warehouses", {"name": "Main", "volume": "25"})
    post_form(client, "/warehouses", {"name": "Spare", "volume": "12"})

    response = client.get("/")

    assert response.status_code == 200
    assert b"Main" in response.data
    assert b"Spare" in response.data
    assert b"Volume: 25 | Balance: 0" in response.data


def test_add_and_take_stock_updates_balance():
    client = make_client()
    post_form(client, "/warehouses", {"name": "Main", "volume": "10"})

    post_form(client, "/warehouses/1/add", {"amount": "8"})
    post_form(client, "/warehouses/1/take", {"amount": "3"})

    response = client.get("/")
    assert b"Volume: 10 | Balance: 5" in response.data


def test_invalid_warehouse_is_not_created():
    client = make_client()

    response = post_form(client, "/warehouses", {"name": "", "volume": "0"})

    page = client.get("/")
    assert b"No warehouses yet." in page.data
    assert b"Enter a warehouse name and a volume greater than zero." in client.get(
        response.headers["Location"]
    ).data


def test_create_route_uses_mocked_inventory_constructor():
    client = make_client()

    with patch("index.Varasto") as inventory_factory:
        response = post_form(client, "/warehouses", {"name": "Mocked", "volume": "20"})

    assert response.status_code == 302
    inventory_factory.assert_called_once_with(20.0)


def test_state_changing_request_from_another_origin_is_rejected():
    client = make_client()

    response = client.post(
        "/warehouses",
        data={"name": "Cross-origin", "volume": "20"},
        headers={"Origin": "https://attacker.example"},
    )

    assert response.status_code == 400


def test_app_runs_without_flask_secret_key(monkeypatch):
    monkeypatch.delenv("FLASK_SECRET_KEY", raising=False)
    app = create_app()

    assert app.config.get("SECRET_KEY") is None
    assert app.test_client().get("/").status_code == 200