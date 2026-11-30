import unittest

from src.app import create_app


class TestWarehouseApp(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def create_warehouse(self, name, volume):
        return self.client.post(
            "/warehouses", data={"name": name, "volume": volume}, follow_redirects=True
        )

    def test_create_and_list_multiple_warehouses(self):
        response = self.create_warehouse("Juomat", "10")
        self.assertIn(b"Juomat", response.data)

        response = self.create_warehouse("Ruoka", "25")
        self.assertIn(b"Ruoka", response.data)
        self.assertIn(b"Juomat", response.data)
        self.assertIn(b"Saldo: 0.0 / 10.0", response.data)
        self.assertIn(b"Saldo: 0.0 / 25.0", response.data)

    def test_add_and_take_stock(self):
        self.create_warehouse("Juomat", "10")

        response = self.client.post(
            "/warehouses/0/add", data={"amount": "8"}, follow_redirects=True
        )
        self.assertIn(b"Saldo: 8.0 / 10.0", response.data)

        response = self.client.post(
            "/warehouses/0/take", data={"amount": "3"}, follow_redirects=True
        )
        self.assertIn(b"Saldo: 5.0 / 10.0", response.data)

    def test_reject_invalid_warehouse_and_stock_values(self):
        response = self.client.post(
            "/warehouses", data={"name": " ", "volume": "10"}
        )
        self.assertEqual(response.status_code, 400)

        self.create_warehouse("Juomat", "10")
        response = self.client.post(
            "/warehouses/0/add", data={"amount": "-1"}
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
