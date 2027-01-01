import json

import pytest

from app.services.zodiac import sun_sign

ZODIAC_URL = "/api/zodiac"


@pytest.fixture()
def auth_headers(client):
    client.post("/api/auth/register", json={
        "username": "zodiac_user", "password": "pass123456", "email": "z@b.com"})
    token = client.post("/api/auth/login", json={
        "account": "zodiac_user", "password": "pass123456"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _payload(**overrides):
    data = {
        "birth_date": "1995-11-01",
        "birth_time": "08:00",
        "birth_place": "广东湛江",
        "gender": "男",
        "love_status": "单身",
        "job": "产品经理",
        "focus_points": ["性格", "事业", "财运"],
    }
    data.update(overrides)
    return data


# ---------- 星座推算边界 ----------


def test_sun_sign_boundaries():
    cases = [
        ((3, 21), "白羊座"), ((4, 19), "白羊座"), ((4, 20), "金牛座"),
        ((2, 19), "双鱼座"), ((2, 18), "水瓶座"), ((1, 20), "水瓶座"),
        ((1, 19), "摩羯座"), ((12, 22), "摩羯座"), ((12, 21), "射手座"),
        ((10, 24), "天蝎座"), ((11, 22), "天蝎座"), ((11, 23), "射手座"),
        ((2, 29), "双鱼座"),
        ((7, 23), "狮子座"), ((8, 23), "处女座"),
    ]
    for (m, d), expected in cases:
        assert sun_sign(m, d) == expected, f"{m}/{d} 应为 {expected}"


# ---------- 鉴权与校验 ----------


def test_zodiac_requires_auth(client):
    r = client.post(ZODIAC_URL, json=_payload())
    assert r.status_code == 401


def test_zodiac_invalid_birth_date(client, auth_headers):
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload(birth_date="1995/11/01"))
    assert r.json()["code"] == 1000


def test_zodiac_year_out_of_range(client, auth_headers):
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload(birth_date="1939-01-01"))
    assert r.json()["code"] == 1000
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload(birth_date="2011-01-01"))
    assert r.json()["code"] == 1000


def test_zodiac_empty_focus(client, auth_headers):
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload(focus_points=[]))
    assert r.json()["code"] == 1000


# ---------- 成功与失败流程（mock AI，不真实外呼） ----------


def test_zodiac_success(client, auth_headers, monkeypatch):
    fake_result = {
        "personality": "测试性格",
        "fortune": {"事业": "a", "感情": "b", "健康": "c", "财运": "d"},
        "lucky_color": "深紫",
        "lucky_number": 9,
        "advice": ["x", "y", "z"],
    }
    monkeypatch.setattr(
        "app.routers.zodiac.generate_zodiac_report",
        lambda sign, info: fake_result,
    )
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload())
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["zodiac_sign"] == "天蝎座"
    assert body["data"]["result"] == fake_result
    assert body["data"]["record_id"]


def test_zodiac_ai_failure(client, auth_headers, monkeypatch):
    from app.services.ai import AIError

    def boom(sign, info):
        raise AIError("boom")

    monkeypatch.setattr("app.routers.zodiac.generate_zodiac_report", boom)
    r = client.post(ZODIAC_URL, headers=auth_headers, json=_payload())
    assert r.json()["code"] == 2001


def test_zodiac_report_only_selected_dims(monkeypatch):
    """AI 即使多返回了未选维度，也应被裁剪掉。"""
    from app.services import ai

    def fake_chat(messages, json_mode=True):
        return json.dumps({
            "personality": "性格",
            "fortune": {"事业": "a", "感情": "b", "健康": "c", "财运": "d"},
            "lucky_color": "红",
            "lucky_number": 5,
            "advice": ["x", "y", "z"],
        }, ensure_ascii=False)

    monkeypatch.setattr(ai, "_chat", fake_chat)
    result = ai.generate_zodiac_report("天蝎座", {"测算关注点": ["性格", "感情", "财运"]})

    assert "personality" in result
    assert set(result["fortune"].keys()) == {"感情", "财运"}
    assert "事业" not in result["fortune"]
    assert "健康" not in result["fortune"]
