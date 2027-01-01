import json

import pytest

DREAM_URL = "/api/dream"


@pytest.fixture()
def auth_headers(client):
    client.post("/api/auth/register", json={
        "username": "dream_user", "password": "pass123456", "email": "d@b.com"})
    token = client.post("/api/auth/login", json={
        "account": "dream_user", "password": "pass123456"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def _payload(**overrides):
    data = {
        "dream_content": "梦见自己在海边奔跑，海浪很大却并不害怕",
        "dream_time": "昨晚",
        "gender": "女",
        "age_range": "26-35",
        "job": "学生",
        "recent_state": ["压力大", "焦虑"],
        "focus_points": ["事业", "健康"],
    }
    data.update(overrides)
    return data


# ---------- 鉴权 ----------


def test_dream_requires_auth(client):
    r = client.post(DREAM_URL, json=_payload())
    assert r.status_code == 401


# ---------- 校验 ----------


def test_dream_empty_content(client, auth_headers):
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload(dream_content=""))
    assert r.json()["code"] == 1000


def test_dream_content_too_short(client, auth_headers):
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload(dream_content="太短"))
    assert r.json()["code"] == 1000


def test_dream_content_too_long(client, auth_headers):
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload(dream_content="梦" * 501))
    assert r.json()["code"] == 1000


def test_dream_empty_recent_state(client, auth_headers):
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload(recent_state=[]))
    assert r.json()["code"] == 1000


def test_dream_empty_focus(client, auth_headers):
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload(focus_points=[]))
    assert r.json()["code"] == 1000


def test_dream_missing_required_field(client, auth_headers):
    assert client.post(DREAM_URL, headers=auth_headers, json=_payload(dream_time="")).json()["code"] == 1000
    assert client.post(DREAM_URL, headers=auth_headers, json=_payload(gender="")).json()["code"] == 1000
    assert client.post(DREAM_URL, headers=auth_headers, json=_payload(age_range="")).json()["code"] == 1000
    assert client.post(DREAM_URL, headers=auth_headers, json=_payload(job="")).json()["code"] == 1000


# ---------- 成功与失败（mock AI，不真实外呼） ----------


def test_dream_success(client, auth_headers, monkeypatch):
    fake_result = {
        "core_meaning": "测试寓意",
        "interpretations": [
            {"angle": "事业", "content": "事业解读"},
            {"angle": "健康", "content": "健康解读"},
        ],
        "advice": ["a", "b", "c"],
        "verdict": "普通",
    }
    monkeypatch.setattr(
        "app.routers.dream.generate_dream_report",
        lambda info: fake_result,
    )
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload())
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["record_id"]
    assert body["data"]["result"] == fake_result


def test_dream_ai_failure(client, auth_headers, monkeypatch):
    from app.services.ai import AIError

    def boom(info):
        raise AIError("boom")

    monkeypatch.setattr("app.routers.dream.generate_dream_report", boom)
    r = client.post(DREAM_URL, headers=auth_headers, json=_payload())
    assert r.json()["code"] == 2001


# ---------- 裁剪逻辑 ----------


def test_dream_report_only_selected_angles(monkeypatch):
    from app.services import ai

    def fake_chat(messages, json_mode=True):
        return json.dumps({
            "core_meaning": "寓意",
            "interpretations": [
                {"angle": "事业", "content": "事业解读"},
                {"angle": "感情", "content": "感情解读"},
                {"angle": "健康", "content": "健康解读"},
            ],
            "advice": ["a", "b", "c"],
            "verdict": "好梦",
        }, ensure_ascii=False)

    monkeypatch.setattr(ai, "_chat", fake_chat)
    result = ai.generate_dream_report({"解梦关注点": ["事业", "健康"]})

    angles = [it["angle"] for it in result["interpretations"]]
    assert angles == ["事业", "健康"]
    assert result["verdict"] == "好梦"
