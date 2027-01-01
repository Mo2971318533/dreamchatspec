from app.config import settings

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
LOGOUT_URL = "/api/auth/logout"


def register(client, username="stardream", password="abc12345", email="a@b.com"):
    return client.post(REGISTER_URL, json={"username": username, "password": password, "email": email})


def login(client, account="stardream", password="abc12345"):
    return client.post(LOGIN_URL, json={"account": account, "password": password})


# ---------- 注册 ----------


def test_register_success(client):
    r = register(client)
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 0
    assert body["message"] == "注册成功"
    assert body["data"] is None


def test_register_duplicate_username(client):
    assert register(client).json()["code"] == 0
    r = register(client, email="other@b.com")
    assert r.json()["code"] == 1001


def test_register_duplicate_email(client):
    assert register(client).json()["code"] == 0
    r = register(client, username="other")
    assert r.json()["code"] == 1002


def test_register_invalid_username(client):
    assert register(client, username="ab").json()["code"] == 1000
    assert register(client, username="a b c").json()["code"] == 1000


def test_register_invalid_password(client):
    assert register(client, password="12345").json()["code"] == 1000
    assert register(client, password="a" * 21).json()["code"] == 1000


def test_register_invalid_email(client):
    assert register(client, email="not-an-email").json()["code"] == 1000


# ---------- 大小写 / 去空格归一化 ----------


def test_register_normalizes_username(client):
    assert register(client, username="  StarDream  ").json()["code"] == 0
    r = register(client, username="stardream", email="x@b.com")
    assert r.json()["code"] == 1001


def test_register_normalizes_email(client):
    assert register(client, email="  A@B.com  ").json()["code"] == 0
    r = register(client, username="other", email="a@b.com")
    assert r.json()["code"] == 1002


# ---------- 登录 ----------


def test_login_success(client):
    register(client)
    body = login(client).json()
    assert body["code"] == 0
    assert body["data"]["token"]


def test_login_by_email(client):
    register(client)
    assert login(client, account="a@b.com").json()["code"] == 0


def test_login_case_insensitive(client):
    register(client)
    assert login(client, account="STARDREAM").json()["code"] == 0


def test_login_empty_account(client):
    assert login(client, account="").json()["code"] == 1000


def test_login_empty_password(client):
    assert login(client, password="").json()["code"] == 1000


def test_login_wrong_password(client):
    register(client)
    assert login(client, password="wrongpass").json()["code"] == 1003


# ---------- 防暴力破解 ----------


def test_login_locks_after_max_failures(client):
    register(client)
    for _ in range(settings.LOGIN_MAX_FAIL - 1):
        assert login(client, password="wrong").json()["code"] == 1003
    # 第 LOGIN_MAX_FAIL 次失败触发锁定
    assert login(client, password="wrong").json()["code"] == 1004
    # 锁定期内即使密码正确也拒绝
    assert login(client).json()["code"] == 1004


# ---------- 退出登录 ----------


def test_logout_invalidates_token(client):
    register(client)
    token = login(client).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post(LOGOUT_URL, headers=headers).json()["code"] == 0
    r = client.post(LOGOUT_URL, headers=headers)
    assert r.status_code == 401
