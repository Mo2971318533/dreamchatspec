import json

import httpx

from ..config import settings


class AIError(Exception):
    """AI 调用或解析失败。"""


def _chat(messages: list[dict], json_mode: bool = True) -> str:
    """调用 DeepSeek Chat，返回 assistant 文本。失败抛 AIError。"""
    payload = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": messages,
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        resp = httpx.post(
            f"{settings.DEEPSEEK_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}"},
            json=payload,
            timeout=settings.AI_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise AIError(str(exc)) from exc


def _parse_json(content: str) -> dict:
    """从 AI 返回文本中提取 JSON 对象，容忍 markdown 代码块包裹。"""
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise AIError(f"invalid json from AI: {content[:200]}") from exc
    if not isinstance(data, dict):
        raise AIError("AI 返回的不是 JSON 对象")
    return data


FORTUNE_DIMS = ("事业", "感情", "健康", "财运")


def generate_zodiac_report(sign: str, info: dict) -> dict:
    """生成星座分析报告（结构化 dict），运势仅输出已选维度。"""
    focus = info.get("测算关注点", [])
    fortune_dims = [f for f in focus if f in FORTUNE_DIMS]
    need_personality = "性格" in focus

    parts = []
    if need_personality:
        parts.append('"personality":"性格特点分析文本"')
    if fortune_dims:
        fields = ", ".join(f'"{d}":"..."' for d in fortune_dims)
        parts.append(f'"fortune":{{{fields}}}')
    parts.append('"lucky_color":"幸运色"')
    parts.append('"lucky_number":1到9的整数')
    parts.append('"advice":["建议1","建议2","建议3"]')

    system = (
        "你是一位温暖、有趣、专业的星座分析师。"
        "只输出一个 JSON 对象，不要输出任何解释文字或 markdown 代码块。"
        f"JSON 结构必须严格如下：{{{', '.join(parts)}}}。"
        "运势部分只输出用户已选择的维度，未选择的维度一律不要出现。"
    )
    user = json.dumps(info, ensure_ascii=False)
    content = _chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    result = _parse_json(content)

    # 后处理兜底：裁掉 AI 可能多生成的未选中维度
    if not need_personality:
        result.pop("personality", None)
    if isinstance(result.get("fortune"), dict):
        result["fortune"] = {k: v for k, v in result["fortune"].items() if k in fortune_dims}
    return result


DREAM_ANGLES = ("事业", "感情", "健康")
VERDICTS = ("好梦", "普通", "需要注意")


def generate_dream_report(info: dict) -> dict:
    """生成周公解梦解读（结构化 dict），角度仅输出已选关注点。"""
    focus = info.get("解梦关注点", [])
    angles = [f for f in focus if f in DREAM_ANGLES]

    system = (
        "你是一位温暖、共情、智慧的梦境解读者。"
        "只输出一个 JSON 对象，不要输出任何解释文字或 markdown 代码块。"
        "JSON 结构必须严格如下："
        '{"core_meaning":"梦境核心寓意文本",'
        '"interpretations":[{"angle":"关注点","content":"该角度解读"}],'
        '"advice":["建议1","建议2","建议3"],'
        '"verdict":"好梦/普通/需要注意 三者之一"}'
        f"interpretations 数组只包含用户已选的关注点（{'、'.join(angles)}），未选中的角度一律不要出现。"
    )
    user = json.dumps(info, ensure_ascii=False)
    content = _chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    result = _parse_json(content)

    # 后处理兜底：裁掉未选中的角度；verdict 不在三档内则回退为「普通」
    if isinstance(result.get("interpretations"), list):
        result["interpretations"] = [
            it for it in result["interpretations"]
            if isinstance(it, dict) and it.get("angle") in angles
        ]
    if result.get("verdict") not in VERDICTS:
        result["verdict"] = "普通"
    return result
