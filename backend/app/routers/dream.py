import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dependencies import get_current_user, get_db
from ..models import DreamRecord, User
from ..resp import fail, ok
from ..schemas import DreamRequest
from ..services.ai import AIError, generate_dream_report

router = APIRouter(prefix="/api", tags=["dream"])


@router.post("/dream")
def create_dream(
    req: DreamRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = req.dream_content.strip()

    if not text:
        return fail(1000, "请填写完整信息")
    if len(text) < 10:
        return fail(1000, "请至少输入 10 个字符")
    if len(text) > 500:
        return fail(1000, "梦境内容不能超过 500 个字符")
    if not req.recent_state:
        return fail(1000, "请至少选择一个近期状态")
    if not req.focus_points:
        return fail(1000, "请至少选择一个解梦关注点")
    if not req.dream_time or not req.gender or not req.age_range or not req.job.strip():
        return fail(1000, "请填写完整信息")

    try:
        result = generate_dream_report({
            "梦境内容": text,
            "做梦时间": req.dream_time,
            "性别": req.gender,
            "年龄": req.age_range,
            "职业": req.job.strip(),
            "近期状态": req.recent_state,
            "解梦关注点": req.focus_points,
        })
    except AIError:
        return fail(2001, "解读失败，请稍后重试")

    rec = DreamRecord(
        user_id=user.id,
        dream_content=text,
        dream_time=req.dream_time,
        gender=req.gender,
        age_range=req.age_range,
        job=req.job.strip(),
        recent_state=json.dumps(req.recent_state, ensure_ascii=False),
        focus_points=json.dumps(req.focus_points, ensure_ascii=False),
        result=json.dumps(result, ensure_ascii=False),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return ok({"record_id": rec.id, "result": result}, "解读成功")
