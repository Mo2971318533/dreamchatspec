# 星梦智能助手 - API 设计文档

> 依据：`需求文档/` 全部文档 + `开发文档/数据库设计.md`
> 技术栈：FastAPI + SQLite，接口前缀 `/api`

## 1. 基础约定

### 1.1 基础信息
- Base URL：`http://localhost:8000`
- 前缀：所有接口路径以 `/api` 开头
- 数据格式：请求/响应体均为 `application/json`
- 字段命名：JSON 字段统一 **snake_case**（与数据库、Python 一致）

### 1.2 鉴权
除「注册」「登录」外，其余接口均需在请求头携带：

```
Authorization: Bearer <token>
```

`token` 由登录接口返回，有效期 7 天。

### 1.3 统一响应格式

所有接口返回 HTTP 200，通过 `code` 判断结果；仅鉴权失败返回 HTTP 401。

```json
{ "code": 0, "message": "成功", "data": { } }
```

| 字段 | 说明 |
|------|------|
| code | 0 成功；非 0 为错误码 |
| message | 提示文案 |
| data | 业务数据，无数据时为 `null` |

### 1.4 错误码

| code | 说明 | message |
|------|------|---------|
| 0 | 成功 | 各接口自定义 |
| 1000 | 参数错误（必填/格式/长度校验失败） | 具体提示 |
| 1001 | 用户名已存在 | 用户名已存在 |
| 1002 | 邮箱已被注册 | 邮箱已被注册 |
| 1003 | 用户名或密码错误 | 用户名或密码错误 |
| 1004 | 尝试次数过多（已锁定） | 尝试次数过多，请 X 分钟后重试 |
| 1005 | 未登录或 token 失效 | 请先登录 |
| 1007 | 记录不存在 | 记录不存在 |
| 2001 | AI 生成失败或超时 | 生成失败，请稍后重试 |

---

## 2. 认证接口

### 2.1 注册

`POST /api/auth/register`

**请求体**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| username | string | 是 | 3–20 字符，仅字母/数字/下划线 |
| password | string | 是 | 6–20 字符 |
| email | string | 是 | 标准邮箱格式 |

> 说明：确认密码由前端校验（两次一致），后端只接收 `password`。

```json
{ "username": "stardream", "password": "abc12345", "email": "a@b.com" }
```

**响应**

```json
{ "code": 0, "message": "注册成功", "data": null }
```

**错误场景**

| code | message |
|------|---------|
| 1000 | 用户名需为 3-20 个字符，只能包含字母、数字、下划线 |
| 1000 | 密码长度需为 6-20 个字符 |
| 1000 | 邮箱格式不正确 |
| 1001 | 用户名已存在 |
| 1002 | 邮箱已被注册 |

---

### 2.2 登录

`POST /api/auth/login`

**请求体**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| account | string | 是 | 用户名或邮箱 |
| password | string | 是 | 密码 |

```json
{ "account": "stardream", "password": "abc12345" }
```

**响应**

```json
{
  "code": 0,
  "message": "登录成功",
  "data": { "token": "eyJhbGciOiJIUzI1NiJ9..." }
}
```

**错误场景**

| code | message |
|------|---------|
| 1000 | 请输入用户名或邮箱 |
| 1000 | 请输入密码 |
| 1003 | 用户名或密码错误 |
| 1004 | 尝试次数过多，请 X 分钟后重试 |

> 说明：登录失败统一提示「用户名或密码错误」，不区分账号是否存在还是密码错误。同一账号字符串连续失败 5 次锁定 15 分钟。

---

### 2.3 退出登录

`POST /api/auth/logout`

**请求头**：`Authorization: Bearer <token>`

**响应**

```json
{ "code": 0, "message": "已退出登录", "data": null }
```

> 说明：后端将当前用户 `token_version + 1`，使旧 token 立即失效。

---

## 3. 功能接口

### 3.1 星座分析

`POST /api/zodiac`

**请求头**：`Authorization: Bearer <token>`

**请求体**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| birth_date | string | 是 | 出生日期 `YYYY-MM-DD`（1940–2010） |
| birth_time | string | 否 | 出生时间整点 `HH:00`（如 `08:00`） |
| birth_place | string | 否 | 出生地点（城市名） |
| gender | string | 否 | 男 / 女 |
| love_status | string | 否 | 单身 / 恋爱 / 已婚 |
| job | string | 否 | 职业 |
| focus_points | string[] | 是 | 测算关注点，取值 性格/事业/感情/健康/财运，至少 1 项 |

```json
{
  "birth_date": "1995-11-01",
  "birth_time": "08:00",
  "birth_place": "广东湛江",
  "gender": "男",
  "love_status": "单身",
  "job": "产品经理",
  "focus_points": ["性格", "事业", "财运"]
}
```

**响应**

```json
{
  "code": 0,
  "message": "生成成功",
  "data": {
    "record_id": 123,
    "zodiac_sign": "天蝎座",
    "result": {
      "personality": "性格特点分析文本",
      "fortune": { "事业": "...", "感情": "...", "健康": "...", "财运": "..." },
      "lucky_color": "深紫",
      "lucky_number": 9,
      "advice": ["建议1", "建议2", "建议3"]
    }
  }
}
```

**错误场景**

| code | message |
|------|---------|
| 1000 | 请选择出生日期 |
| 1000 | 出生年份需在 1940–2010 之间 |
| 1000 | 请至少选择一个测算关注点 |
| 2001 | 生成失败，请稍后重试 |

> 说明：后端根据 `birth_date` 的月日推算太阳星座，并调用 AI 生成报告；报告落库（`constellation_records`）并返回。

---

### 3.2 周公解梦

`POST /api/dream`

**请求头**：`Authorization: Bearer <token>`

**请求体**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| dream_content | string | 是 | 梦境内容，10–500 字符 |
| dream_time | string | 是 | 今天 / 昨晚 / 三天前 / 一周内 / 一个月内 / 更早 |
| gender | string | 是 | 男 / 女 |
| age_range | string | 是 | 18-25 / 26-35 / 36-45 / 46-54 / 55+ |
| job | string | 是 | 职业 |
| recent_state | string[] | 是 | 近期状态，取值 压力大/开心/焦虑/疲惫/平静，至少 1 项 |
| focus_points | string[] | 是 | 解梦关注点，取值 事业/感情/健康，至少 1 项 |

```json
{
  "dream_content": "梦见自己在海边奔跑",
  "dream_time": "昨晚",
  "gender": "女",
  "age_range": "26-35",
  "job": "学生",
  "recent_state": ["压力大", "焦虑"],
  "focus_points": ["事业", "健康"]
}
```

**响应**

```json
{
  "code": 0,
  "message": "解读成功",
  "data": {
    "record_id": 456,
    "result": {
      "core_meaning": "梦境核心寓意文本",
      "interpretations": [
        { "angle": "事业", "content": "事业角度解读文本" },
        { "angle": "健康", "content": "健康角度解读文本" }
      ],
      "advice": ["建议1", "建议2", "建议3"],
      "verdict": "好梦"
    }
  }
}
```

**错误场景**

| code | message |
|------|---------|
| 1000 | 请填写完整信息 |
| 1000 | 请至少输入 10 个字符 |
| 1000 | 梦境内容不能超过 500 个字符 |
| 1000 | 请至少选择一个近期状态 |
| 1000 | 请至少选择一个解梦关注点 |
| 2001 | 解读失败，请稍后重试 |

> 说明：多角度解读按用户已选的 `focus_points` 输出对应角度；报告落库（`dream_records`）并返回。

---

## 4. 历史记录接口

### 4.1 历史记录列表

`GET /api/records`

**请求头**：`Authorization: Bearer <token>`

**Query 参数**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 否 | `zodiac`（星座）/ `dream`（解梦）；不传或空为全部 |
| page | int | 否 | 页码，从 1 开始，默认 1 |
| page_size | int | 否 | 每页条数，默认 20，最大 100 |

**响应**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "total": 100,
    "page": 1,
    "page_size": 20,
    "items": [
      {
        "id": 123,
        "type": "zodiac",
        "summary": "天蝎座 · 1995-11-01",
        "created_at": "2026-12-29 10:30:00"
      },
      {
        "id": 456,
        "type": "dream",
        "summary": "梦见自己在海边奔跑…",
        "created_at": "2026-12-28 22:10:00"
      }
    ]
  }
}
```

> 说明：`items` 按 `created_at` 倒序；`summary` 为输入内容摘要（星座=星座名·日期，解梦=梦境前 20 字符）。

---

### 4.2 历史记录详情

`GET /api/records/{record_id}`

**请求头**：`Authorization: Bearer <token>`

**响应**

```json
{
  "code": 0,
  "message": "成功",
  "data": {
    "id": 123,
    "type": "zodiac",
    "summary": "天蝎座 · 1995-11-01",
    "result": {
      "personality": "...",
      "fortune": { "事业": "...", "感情": "...", "健康": "...", "财运": "..." },
      "lucky_color": "深紫",
      "lucky_number": 9,
      "advice": ["..."]
    },
    "created_at": "2026-12-29 10:30:00"
  }
}
```

**错误场景**

| code | message |
|------|---------|
| 1007 | 记录不存在 |

> 说明：只能访问当前登录用户本人的记录。

---

### 4.3 删除单条历史记录

`DELETE /api/records/{record_id}`

**请求头**：`Authorization: Bearer <token>`

**响应**

```json
{ "code": 0, "message": "删除成功", "data": null }
```

**错误场景**

| code | message |
|------|---------|
| 1007 | 记录不存在 |

---

### 4.4 清空全部历史记录

`DELETE /api/records`

**请求头**：`Authorization: Bearer <token>`

**响应**

```json
{ "code": 0, "message": "已清空", "data": null }
```

> 说明：清空当前登录用户本人的全部历史记录（星座 + 解梦），不可恢复。

---

## 5. 接口总览

| 方法 | 路径 | 说明 | 鉴权 |
|------|------|------|------|
| POST | `/api/auth/register` | 注册 | 否 |
| POST | `/api/auth/login` | 登录 | 否 |
| POST | `/api/auth/logout` | 退出登录 | 是 |
| POST | `/api/zodiac` | 星座分析 | 是 |
| POST | `/api/dream` | 周公解梦 | 是 |
| GET | `/api/records` | 历史记录列表 | 是 |
| GET | `/api/records/{record_id}` | 历史记录详情 | 是 |
| DELETE | `/api/records/{record_id}` | 删除单条记录 | 是 |
| DELETE | `/api/records` | 清空全部记录 | 是 |
