import socket
import unittest
from unittest.mock import Mock, patch

from app import create_app


class TestWarehouseApp(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.storage_mocks = []
        self.varasto_patch = patch("app.Varasto")
        self.varasto_constructor = self.varasto_patch.start()
        self.addCleanup(self.varasto_patch.stop)

        def create_mock_storage(volume):
            storage = Mock(saldo=0, tilavuus=volume)
            self.storage_mocks.append(storage)
            return storage

        self.varasto_constructor.side_effect = create_mock_storage

        self.socket_connect_patch = patch(
            "socket.socket.connect",
            side_effect=OSError("Network access disabled during tests"),
        )
        self.socket_connect_patch.start()
        self.addCleanup(self.socket_connect_patch.stop)
        self.connection_patch = patch(
            "socket.create_connection",
            side_effect=OSError("Network access disabled during tests"),
        )
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)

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
        self.assertIn(b"Saldo: 0 / 10.0", response.data)
        self.assertIn(b"Saldo: 0 / 25.0", response.data)

    def test_add_and_take_stock(self):
        self.create_warehouse("Juomat", "10")
        storage = self.storage_mocks[0]
        storage.ota_varastosta.return_value = 3.0

        self.client.post(
            "/warehouses/0/add", data={"amount": "8"}, follow_redirects=True
        )
        storage.lisaa_varastoon.assert_called_once_with(8.0)

        self.client.post(
            "/warehouses/0/take", data={"amount": "3"}, follow_redirects=True
        )
        storage.ota_varastosta.assert_called_once_with(3.0)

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
