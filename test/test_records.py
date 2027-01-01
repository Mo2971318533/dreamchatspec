import pytest

RECORDS_URL = "/api/records"


@pytest.fixture()
def auth_headers(client):
    client.post("/api/auth/register", json={
        "username": "rec_user", "password": "pass123456", "email": "r@b.com"})
    token = client.post("/api/auth/login", json={
        "account": "rec_user", "password": "pass123456"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _seed_zodiac(client, headers, monkeypatch, birth_date="1995-11-01"):
    fake = {
        "personality": "测试性格",
        "fortune": {"事业": "事业好", "感情": "感情好"},
        "lucky_color": "深紫",
        "lucky_number": 9,
        "advice": ["a", "b", "c"],
    }
    monkeypatch.setattr("app.routers.zodiac.generate_zodiac_report", lambda sign, info: fake)
    r = client.post("/api/zodiac", headers=headers, json={
        "birth_date": birth_date, "focus_points": ["性格", "事业", "感情"]})
    assert r.json()["code"] == 0
    return r.json()["data"]["record_id"]


def _seed_dream(client, headers, monkeypatch, content="梦见自己在海边奔跑，海浪很大"):
    fake = {
        "core_meaning": "寓意",
        "interpretations": [{"angle": "事业", "content": "事业解读"}],
        "advice": ["a", "b", "c"],
        "verdict": "普通",
    }
    monkeypatch.setattr("app.routers.dream.generate_dream_report", lambda info: fake)
    r = client.post("/api/dream", headers=headers, json={
        "dream_content": content,
        "dream_time": "昨晚",
        "gender": "女",
        "age_range": "26-35",
        "job": "学生",
        "recent_state": ["压力大"],
        "focus_points": ["事业"],
    })
    assert r.json()["code"] == 0
    return r.json()["data"]["record_id"]


# ---------- 鉴权 ----------


def test_records_requires_auth(client):
    assert client.get(RECORDS_URL).status_code == 401
    assert client.delete(RECORDS_URL).status_code == 401


def test_records_empty_list(client, auth_headers):
    r = client.get(RECORDS_URL, headers=auth_headers)
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["total"] == 0
    assert body["data"]["items"] == []


# ---------- 列表、摘要、倒序 ----------


def test_records_list_summary_and_order(client, auth_headers, monkeypatch):
    _seed_zodiac(client, auth_headers, monkeypatch, "1995-11-01")
    _seed_dream(client, auth_headers, monkeypatch, "梦见自己在海边奔跑，海浪很大")

    r = client.get(RECORDS_URL, headers=auth_headers)
    data = r.json()["data"]
    assert data["total"] == 2
    items = data["items"]

    # 倒序：后造的解梦在前，先造的星座在后
    assert items[0]["type"] == "dream"
    assert items[0]["summary"] == "梦见自己在海边奔跑，海浪很大"
    assert items[1]["type"] == "zodiac"
    assert items[1]["summary"] == "天蝎座 · 1995-11-01"


def test_dream_summary_truncate_20(client, auth_headers, monkeypatch):
    content = "梦" * 30
    _seed_dream(client, auth_headers, monkeypatch, content)
    items = client.get(RECORDS_URL, headers=auth_headers).json()["data"]["items"]
    assert items[0]["summary"] == "梦" * 20 + "…"


def test_records_type_filter(client, auth_headers, monkeypatch):
    _seed_zodiac(client, auth_headers, monkeypatch)
    _seed_dream(client, auth_headers, monkeypatch)

    z = client.get(RECORDS_URL + "?type=zodiac", headers=auth_headers).json()["data"]
    assert z["total"] == 1
    assert z["items"][0]["type"] == "zodiac"

    d = client.get(RECORDS_URL + "?type=dream", headers=auth_headers).json()["data"]
    assert d["total"] == 1
    assert d["items"][0]["type"] == "dream"


def test_records_pagination(client, auth_headers, monkeypatch):
    for bd in ["1995-11-01", "1990-05-20", "1988-03-15"]:
        _seed_zodiac(client, auth_headers, monkeypatch, bd)

    p1 = client.get(RECORDS_URL + "?page=1&page_size=2", headers=auth_headers).json()["data"]
    assert p1["total"] == 3
    assert len(p1["items"]) == 2

    p2 = client.get(RECORDS_URL + "?page=2&page_size=2", headers=auth_headers).json()["data"]
    assert len(p2["items"]) == 1

    # 倒序：最后造的 1988 在最前
    assert "1988-03-15" in p1["items"][0]["summary"]
    assert "1995-11-01" in p2["items"][0]["summary"]


# ---------- 详情 ----------


def test_records_detail_zodiac(client, auth_headers, monkeypatch):
    rid = _seed_zodiac(client, auth_headers, monkeypatch)
    r = client.get(f"{RECORDS_URL}/{rid}?type=zodiac", headers=auth_headers)
    data = r.json()["data"]
    assert data["type"] == "zodiac"
    assert data["result"]["personality"] == "测试性格"
    assert data["result"]["fortune"]["事业"] == "事业好"


def test_records_detail_dream(client, auth_headers, monkeypatch):
    rid = _seed_dream(client, auth_headers, monkeypatch)
    r = client.get(f"{RECORDS_URL}/{rid}?type=dream", headers=auth_headers)
    data = r.json()["data"]
    assert data["type"] == "dream"
    assert data["result"]["core_meaning"] == "寓意"
    assert data["result"]["verdict"] == "普通"


def test_records_detail_not_found(client, auth_headers):
    r = client.get(f"{RECORDS_URL}/9999?type=zodiac", headers=auth_headers)
    assert r.json()["code"] == 1007


def test_records_detail_missing_type(client, auth_headers, monkeypatch):
    rid = _seed_zodiac(client, auth_headers, monkeypatch)
    r = client.get(f"{RECORDS_URL}/{rid}", headers=auth_headers)
    assert r.json()["code"] == 1000


# ---------- 数据隔离 ----------


def test_records_isolation(client, auth_headers, monkeypatch):
    rid = _seed_zodiac(client, auth_headers, monkeypatch)

    # 第二个用户
    client.post("/api/auth/register", json={
        "username": "rec_user2", "password": "pass123456", "email": "r2@b.com"})
    token2 = client.post("/api/auth/login", json={
        "account": "rec_user2", "password": "pass123456"}).json()["data"]["token"]
    h2 = {"Authorization": f"Bearer {token2}"}

    # 看不到他人记录
    assert client.get(f"{RECORDS_URL}/{rid}?type=zodiac", headers=h2).json()["code"] == 1007
    # 删不掉他人记录
    assert client.delete(f"{RECORDS_URL}/{rid}?type=zodiac", headers=h2).json()["code"] == 1007
    # 本人仍可访问
    assert client.get(f"{RECORDS_URL}/{rid}?type=zodiac", headers=auth_headers).json()["code"] == 0


# ---------- 删除与清空 ----------


def test_records_delete_one(client, auth_headers, monkeypatch):
    _seed_zodiac(client, auth_headers, monkeypatch)
    rid = _seed_dream(client, auth_headers, monkeypatch)

    r = client.delete(f"{RECORDS_URL}/{rid}?type=dream", headers=auth_headers)
    assert r.json()["code"] == 0

    data = client.get(RECORDS_URL, headers=auth_headers).json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["type"] == "zodiac"


def test_records_delete_not_found(client, auth_headers):
    r = client.delete(f"{RECORDS_URL}/9999?type=zodiac", headers=auth_headers)
    assert r.json()["code"] == 1007


def test_records_clear_all(client, auth_headers, monkeypatch):
    _seed_zodiac(client, auth_headers, monkeypatch)
    _seed_dream(client, auth_headers, monkeypatch)

    r = client.delete(RECORDS_URL, headers=auth_headers)
    assert r.json()["code"] == 0

    data = client.get(RECORDS_URL, headers=auth_headers).json()["data"]
    assert data["total"] == 0
    assert data["items"] == []
