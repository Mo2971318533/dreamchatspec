import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..dependencies import get_current_user, get_db
from ..models import LoginAttempt, User
from ..resp import fail, ok
from ..schemas import LoginRequest, RegisterRequest
from ..services.auth import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")


@router.post("/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    username = req.username.strip().lower()
    email = req.email.strip().lower()
    password = req.password  # 密码不去空格

    if not USERNAME_RE.match(username):
        return fail(1000, "用户名需为 3-20 个字符，只能包含字母、数字、下划线")
    if len(password) < 6 or len(password) > 20:
        return fail(1000, "密码长度需为 6-20 个字符")
    if not EMAIL_RE.match(email):
        return fail(1000, "邮箱格式不正确")

    if db.query(User).filter(User.username == username).first():
        return fail(1001, "用户名已存在")
    if db.query(User).filter(User.email == email).first():
        return fail(1002, "邮箱已被注册")

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    return ok(message="注册成功")


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    account = req.account.strip().lower()
    password = req.password  # 密码不去空格

    if not account:
        return fail(1000, "请输入用户名或邮箱")
    if not password:
        return fail(1000, "请输入密码")

    now = datetime.now()
    attempt = db.query(LoginAttempt).filter(LoginAttempt.account == account).first()

    if attempt and attempt.locked_until and attempt.locked_until > now:
        remain = int((attempt.locked_until - now).total_seconds() // 60) + 1
        return fail(1004, f"尝试次数过多，请 {remain} 分钟后重试")

    user = db.query(User).filter(
        (User.username == account) | (User.email == account)
    ).first()

    if user is None or not verify_password(password, user.password_hash):
        if attempt is None:
            attempt = LoginAttempt(account=account, fail_count=0)
            db.add(attempt)
        attempt.fail_count += 1
        attempt.updated_at = now
        if attempt.fail_count >= settings.LOGIN_MAX_FAIL:
            attempt.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
            attempt.fail_count = 0
        db.commit()

        if attempt.locked_until and attempt.locked_until > now:
            remain = int((attempt.locked_until - now).total_seconds() // 60) + 1
            return fail(1004, f"尝试次数过多，请 {remain} 分钟后重试")
        return fail(1003, "用户名或密码错误")

    # 登录成功，重置失败计数
    if attempt is not None:
        attempt.fail_count = 0
        attempt.locked_until = None
        attempt.updated_at = now
        db.commit()

    token = create_token(user.id, user.token_version)
    return ok({"token": token}, "登录成功")


@router.post("/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.commit()
    return ok(message="已退出登录")
