def test_events(client, monkeypatch):
    monkeypatch.setattr("app.app.get_data", lambda _: [{"id": 1}])
    res = client.get("/api/events")
    assert res.status_code == 200
    assert "items" in res.get_json()

def test_news(client, monkeypatch):
    monkeypatch.setattr("app.app.get_data", lambda _: [{"title": "Hello"}])
    res = client.get("/api/news")
    assert res.status_code == 200

def test_faq(client, monkeypatch):
    monkeypatch.setattr("app.app.get_data", lambda _: [{"q": "?", "a": "!"}])
    res = client.get("/api/faq")
    assert res.status_code == 200
