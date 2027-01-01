import json
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dependencies import get_current_user, get_db
from ..models import ConstellationRecord, User
from ..resp import fail, ok
from ..schemas import ZodiacRequest
from ..services.ai import AIError, generate_zodiac_report
from ..services.zodiac import sun_sign

router = APIRouter(prefix="/api", tags=["zodiac"])


@router.post("/zodiac")
def create_zodiac(
    req: ZodiacRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        dt = datetime.strptime(req.birth_date, "%Y-%m-%d")
    except ValueError:
        return fail(1000, "请选择出生日期")

    if dt.year < 1940 or dt.year > 2010:
        return fail(1000, "出生年份需在 1940–2010 之间")
    if not req.focus_points:
        return fail(1000, "请至少选择一个测算关注点")

    sign = sun_sign(dt.month, dt.day)

    try:
        result = generate_zodiac_report(sign, {
            "太阳星座": sign,
            "出生日期": req.birth_date,
            "出生时间": req.birth_time or "",
            "出生地点": req.birth_place or "",
            "性别": req.gender or "",
            "情感状态": req.love_status or "",
            "职业": req.job or "",
            "测算关注点": req.focus_points,
        })
    except AIError:
        return fail(2001, "生成失败，请稍后重试")

    rec = ConstellationRecord(
        user_id=user.id,
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        birth_place=req.birth_place,
        gender=req.gender,
        love_status=req.love_status,
        job=req.job,
        focus_points=json.dumps(req.focus_points, ensure_ascii=False),
        zodiac_sign=sign,
        result=json.dumps(result, ensure_ascii=False),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return ok({"record_id": rec.id, "zodiac_sign": sign, "result": result}, "生成成功")
