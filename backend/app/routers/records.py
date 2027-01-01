import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..dependencies import get_current_user, get_db
from ..models import ConstellationRecord, DreamRecord, User
from ..resp import fail, fmt, ok

router = APIRouter(prefix="/api/records", tags=["records"])


def _dream_summary(content: str) -> str:
    return content[:20] + ("…" if len(content) > 20 else "")


@router.get("")
def list_records(
    type: str = Query(default=None),
    page: int = Query(default=1),
    page_size: int = Query(default=20),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    page = max(1, page)
    page_size = min(max(1, page_size), 100)

    items = []
    if type in (None, "", "zodiac"):
        zrecs = db.query(ConstellationRecord).filter(
            ConstellationRecord.user_id == user.id
        ).all()
        for r in zrecs:
            items.append({
                "id": r.id,
                "type": "zodiac",
                "summary": f"{r.zodiac_sign} · {r.birth_date}",
                "created_at": fmt(r.created_at),
                "_sort": r.created_at,
            })
    if type in (None, "", "dream"):
        drecs = db.query(DreamRecord).filter(
            DreamRecord.user_id == user.id
        ).all()
        for r in drecs:
            items.append({
                "id": r.id,
                "type": "dream",
                "summary": _dream_summary(r.dream_content),
                "created_at": fmt(r.created_at),
                "_sort": r.created_at,
            })

    items.sort(key=lambda x: x["_sort"], reverse=True)
    for it in items:
        it.pop("_sort", None)

    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size

    return ok({
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items[start:end],
    })


@router.get("/{record_id}")
def get_record(
    record_id: int,
    type: str = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if type == "zodiac":
        r = db.query(ConstellationRecord).filter(
            ConstellationRecord.id == record_id,
            ConstellationRecord.user_id == user.id,
        ).first()
        if r is None:
            return fail(1007, "记录不存在")
        return ok({
            "id": r.id,
            "type": "zodiac",
            "summary": f"{r.zodiac_sign} · {r.birth_date}",
            "result": json.loads(r.result),
            "created_at": fmt(r.created_at),
        })

    if type == "dream":
        r = db.query(DreamRecord).filter(
            DreamRecord.id == record_id,
            DreamRecord.user_id == user.id,
        ).first()
        if r is None:
            return fail(1007, "记录不存在")
        return ok({
            "id": r.id,
            "type": "dream",
            "summary": _dream_summary(r.dream_content),
            "result": json.loads(r.result),
            "created_at": fmt(r.created_at),
        })

    return fail(1000, "缺少记录类型")


@router.delete("/{record_id}")
def delete_record(
    record_id: int,
    type: str = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if type == "zodiac":
        r = db.query(ConstellationRecord).filter(
            ConstellationRecord.id == record_id,
            ConstellationRecord.user_id == user.id,
        ).first()
    elif type == "dream":
        r = db.query(DreamRecord).filter(
            DreamRecord.id == record_id,
            DreamRecord.user_id == user.id,
        ).first()
    else:
        return fail(1000, "缺少记录类型")

    if r is None:
        return fail(1007, "记录不存在")

    db.delete(r)
    db.commit()
    return ok(message="删除成功")


@router.delete("")
def clear_records(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(ConstellationRecord).filter(
        ConstellationRecord.user_id == user.id
    ).delete()
    db.query(DreamRecord).filter(
        DreamRecord.user_id == user.id
    ).delete()
    db.commit()
    return ok(message="已清空")
