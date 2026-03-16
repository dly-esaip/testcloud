def test_readyz_mocked(client, monkeypatch):
    class FakeBlobClient:
        def get_blob_properties(self):
            return True

    class FakeContainerClient:
        def get_blob_client(self, name):
            return FakeBlobClient()

    monkeypatch.setattr("app.app.container_client", FakeContainerClient())

    res = client.get("/readyz")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ready"