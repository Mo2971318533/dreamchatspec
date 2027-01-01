# CLAUDE.md

> 星梦智能助手 —— 项目开发约定与上下文。开发前先阅读本文件与 `需求文档/`。

## 1. 项目概述

带登录/注册的星座分析与周公解梦 Web 应用，前后端分离。

- **产品名**：星梦智能助手
- **核心功能**：用户注册/登录、星座分析、周公解梦、历史记录（查看/删除/清空）、退出登录
- **需求来源**：`需求文档/`（项目总述、注册、登录、主页面、星座分析 PRD、周公解梦 PRD、历史记录、用户故事 `user-stories.md`）
- **原型来源**：`原型图/星梦智能助手-页面设计.html`（单文件，含内联 CSS/JS，深色星空主题）

## 2. 技术栈

| 层 | 技术 |
|----|------|
| 前端 | 原生 HTML + CSS + JavaScript（ES6），无框架，基于原型图开发 |
| 后端 | Python 3.11+ + FastAPI |
| 数据库 | SQLite（SQLAlchemy ORM） |
| AI | DeepSeek API（OpenAI 兼容 Chat 接口） |
| 依赖管理 | uv |

## 3. 目录结构

```
/backend/    后端代码（FastAPI 应用）
/frontend/   前端代码（从原型图复制并完善）
/需求文档/    需求文档、用户故事
/开发文档/    接口文档、数据库设计等
/原型图/      原型 HTML
/test/       测试代码（pytest）
```

### 后端建议结构

```
backend/
  app/
    main.py            # FastAPI 实例、路由注册、CORS
    config.py          # 配置（读取环境变量）
    database.py        # 数据库连接、Session
    models.py          # SQLAlchemy 模型
    schemas.py         # Pydantic 请求/响应模型
    dependencies.py    # 鉴权依赖（get_current_user）
    routers/
      auth.py          # 注册、登录
      zodiac.py        # 星座分析
      dream.py         # 周公解梦
      records.py       # 历史记录
    services/
      ai.py            # DeepSeek 调用封装
      auth.py          # 密码、token 逻辑
  pyproject.toml
  .env
```

### 前端建议结构

```
frontend/
  index.html
  css/  （从原型图内联样式拆分，保持主题 CSS 变量）
  js/   （从原型图内联脚本拆分，保留 hash 路由）
```

## 4. 接口规范

- 路由统一前缀 `/api`。
- 响应体统一为 `{code, message, data}`：
  - `code = 0` 表示成功；非 0 为业务错误码。
  - `message` 为提示文案；`data` 为业务数据（无数据时为 `null`）。
- HTTP 状态码：成功 200；未鉴权 401；参数校验失败 400；服务端错误 500。
- 错误码段约定（示例，完整清单见接口文档）：
  - `1001` 用户名已存在
  - `1002` 邮箱已被注册
  - `1003` 用户名或密码错误
  - `1004` 尝试次数过多（已锁定）
  - `1005` 未登录或 token 失效
  - `2001` AI 生成失败/超时

## 5. 认证与鉴权

- **token**：JWT（Bearer），有效期 7 天。登录成功返回 token，受保护接口通过 `Authorization: Bearer <token>` 鉴权。
- **密码**：bcrypt 加密存储，禁止明文。
- **账号规则**：用户名、邮箱统一转小写存储；用户名/邮箱去首尾空格，密码不去空格。
- **数据隔离**：所有 `record` 查询必须强制带当前登录用户 `user_id` 过滤，禁止跨用户访问。
- **防暴力破解**：登录失败计数独立于 user 表（`login_attempt`），按"账号字符串"计数，连续失败 5 次锁定 15 分钟。

## 6. 数据模型

| 表 | 关键字段 | 说明 |
|----|----------|------|
| `user` | id、username(小写唯一)、email(小写唯一)、password_hash、created_at | 用户 |
| `record` | id、user_id、type、input_content、result、created_at | 历史记录；type 取值「星座分析/周公解梦」 |
| `login_attempt` | account、fail_count、locked_until | 登录失败计数，独立存储 |

详细字段与约束见 `开发文档/` 数据库设计。

## 7. AI 调用约定

- 使用 DeepSeek Chat API（OpenAI 兼容格式），API key 走环境变量 `DEEPSEEK_API_KEY`。
- 响应超时预算 < 10 秒；失败或超时返回 `code=2001`，支持重试。
- 输出结构：
  - 星座分析：星座类型、性格特点、近期运势（事业/感情/健康/财运）、幸运色/幸运数字（数字 1–9）、建议提醒；文风温暖、有趣、专业。
  - 周公解梦：梦境核心寓意、按已选关注点的多角度解读、现实生活建议（3–5 条）、整体评价（好梦/普通/需要注意）；文风温暖、共情、智慧。

## 8. 代码风格

- **Python**：变量名/函数名 `snake_case`，类名 `PascalCase`；类型注解。
- **JavaScript**：ES6；变量名/函数名 `camelCase`；`const`/`let` 优先。
- **CSS**：BEM 命名（`block__element--modifier`）；复用原型图的主题 CSS 变量（`--bg`、`--surface`、`--cy`、`--vi`、`--txt` 等），保持深色星空风格统一。

## 9. 常用命令

```bash
# 后端：安装依赖
cd backend && uv sync

# 后端：启动开发服务
cd backend && uv run uvicorn app.main:app --reload

# 测试
cd backend && uv run pytest
```

## 10. 环境变量（backend/.env）

```
SECRET_KEY=          # JWT 签名密钥
DEEPSEEK_API_KEY=    # DeepSeek API 密钥
DATABASE_URL=sqlite:///./app.db
```

## 11. 开发注意事项

- 前端基于原型图开发：保留 hash 路由（`#/auth`、`#/home`、`#/zodiac`、`#/dream`）、主题风格与现有交互逻辑（鉴权跳转、登录后回跳、表单校验、生成中按钮置灰）。
- 前端通过 `fetch` 调用后端接口，携带 `Authorization` 头；后端配置 CORS 白名单。
- 所有涉及用户数据的查询/写入都必须校验当前用户身份，确保数据隔离。
- 星座推算：太阳星座按月日对照（对照表见 `需求文档/星座分析-PRD.md`），注意闰年 2 月 29 日。
- 需求文档经三轮审核已收口，开发中若发现需求歧义，先回看 `需求文档/` 对应条目。
