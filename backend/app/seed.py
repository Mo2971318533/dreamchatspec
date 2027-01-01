from .database import Base, SessionLocal, engine
from .models import User
from .services.auth import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        username = "admin"
        if db.query(User).filter(User.username == username).first():
            print(f"用户 {username} 已存在，跳过")
            return
        user = User(
            username=username,
            email="admin@stardream.com",
            password_hash=hash_password("123456"),
        )
        db.add(user)
        db.commit()
        print(f"已创建测试用户：{username} / 123456")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
