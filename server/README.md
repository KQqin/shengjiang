# 数智红途 · Python 后端

**FastAPI + uvicorn + WebSocket**，对齐 `frontend/README.md` 协议。

## 快速启动

```bash
cd server
pip install -r requirements.txt
python main.py
```

- 健康检查：http://localhost:3001/health
- 剧本数据：http://localhost:3001/shared/script-data.json
- WebSocket：ws://localhost:3001

开发者模式默认关闭（`DEV_MODE=0`）。本地调试时可设 `DEV_MODE=1` 启用教师端 `DEV_*` 虚拟玩家。

## 前端联调

```bash
# 终端 1
cd server && python main.py

# 终端 2
cd frontend && npm run dev
```

访问 http://localhost:5173 ，教师大屏会自动 `CREATE_ROOM`。

## 已实现协议

| 客户端 → 服务端 | 说明 |
|----------------|------|
| `CREATE_ROOM` | 教师创建房间 |
| `JOIN_ROOM` | 学生加入 |
| `REJOIN_ROOM` | 凭 `playerToken` 断线恢复 |
| `DRAW_ROLE` | 抽卡 |
| `NEXT_PHASE` / `PREV_PHASE` | 推进环节 |
| `CAST_VOTE` | 提交作答 `{ truth, culprit }` |
| `SHARE_CLUE` | 公开私人线索 |
| `AUTO_FILL_ROSTER` | 教师补位至 12 人（不影响真实玩家，补位自动抽卡并公开线索） |
| `DEV_*` | 开发工具（需 DEV_MODE=1） |
| `PING` | 心跳 |

| 服务端 → 客户端 | 说明 |
|----------------|------|
| `ROOM_CREATED` / `JOINED` / `ROOM_STATE` | 房间状态（含 `playerToken`、`connected`） |
| `ROLE_DRAWN` / `PLAYER_CONTENT` | 角色与解锁内容 |
| `ERROR` / `DEV_OK` / `PONG` | 辅助 |

## 目录

```
server/
├── main.py
├── config.py
├── api/websocket.py
└── services/
    ├── script_loader.py
    ├── player_content.py
    └── room_manager.py
```

## 环节（6+1）

| 序号 | 环节 | 学生端解锁 |
|------|------|------------|
| 0 | 入场抽卡 | 公开身份 |
| 1 | 读剧本 | 个人剧本、本场任务、全员简介 |
| 2 | 自我介绍 | （线下） |
| 3 | 一轮线索+公聊 | 私人线索① |
| 4 | 二轮线索 | 私人线索② + 公共线索 P1–P4 |
| 5 | 讨论投票 | 投票 |
| 6 | 揭晓 | 真相 |

重新生成剧本 JSON：`python tools/build_script_data.py`（读取工作区 doc 提取文本）

断线后**席位与角色保留**，凭 `playerToken` 重连：

```json
{ "type": "REJOIN_ROOM", "roomCode": "123456", "playerToken": "..." }
```

成功时仍返回 `JOINED`（`rejoined: true`），若已有角色会补发 `ROLE_DRAWN` + `PLAYER_CONTENT`。

`ROOM_STATE.players[]` 新增 `connected` 字段，教师端可区分在线/离线。

### 前端对接（最小改动）

**学生端 `script-role.vue`**

1. `JOINED` 后：`localStorage.setItem('szht_player_token', msg.playerToken)`，同时存 `roomCode`
2. `ws.on('connected')` 时：若有 token → `ws.send('REJOIN_ROOM', { roomCode, playerToken })`，否则保持原流程
3. `JOINED` 且 `msg.rejoined`：恢复 `joined`/`hasRole`/`drawVisible` 等 UI 状态
4. 可选：展示身份码供学生截图（`playerToken` 前 8 位）

**教师端 `script-host.vue`**

1. `ROOM_CREATED` 后存 `playerToken`
2. 刷新后 `connected` 时发 `REJOIN_ROOM` 而非 `CREATE_ROOM`（有 token 时）

## Agent 生成服务（主 Agent + 互动 Skill + 主题讲稿）

默认 `AGENT_MOCK=1`，无 API Key 也可跑通黄金样例闭环。

```bash
cd server
set AGENT_MOCK=1
python tools/agent_cli.py --all-skills
```

| 接口 | 说明 |
|------|------|
| `GET /api/agent/health` | Skill 列表与 LLM 配置 |
| `POST /api/agent/outline` | 课件构思草案 |
| `POST /api/agent/generate` | 按节点生成配置草案 |
| `POST /api/agent/regenerate` | 单节点重生成 |
| `POST /api/agent/confirm` | 确认写入 `shared/generated/` |
| `POST /api/agent/validate` | 仅 Schema 校验 |

真实模型时设置：`AGENT_MOCK=0`、`LLM_API_KEY`、可选 `LLM_BASE_URL` / `AGENT_MODEL_DRAFT`。

## 网页智能体

抓取先进入待检集合 `sizheng_pending`。质检通过的正文才写入正式集合 `sizheng`，课包检索只读正式集合。

```bash
cd server
py -3.12 -m pip install -r requirements.txt
py -3.12 tools/ensure_qdrant.py
py -3.12 tools/crawl_sizheng.py https://示例站点/
```

抓取和检索用 Python 3.12。这台机器默认的 3.14 没有中文嵌入模型的安装包。第一次抓取会下载该模型；若下载很慢，先在同一个终端执行 `$env:HF_ENDPOINT='https://hf-mirror.com'`。Qdrant 只监听 `127.0.0.1:6333`。

- `POST /api/web/ingest`：`{"url","max_pages","max_depth"}`，页数不超过 40，深度不超过 2
- `POST /api/web/run`：指令里带网址就抓取，否则按问题查库
- `GET /api/web/search?q=`：稠密向量和 BM25 各取一批，用 RRF 合并。库没启动时返回 503，不返回空列表

## 待办

- [x] `REJOIN_ROOM` + `playerToken` 断线恢复
- [x] Agent：主编排 + 四游戏 Skill + 主题讲稿 Skill（MOCK 可验收）
- [ ] 全组联调彩排
- [ ] 阿里云部署

### 课件生成模型

课件内容生成使用阿里云百炼的 OpenAI 兼容接口，默认模型为 `qwen4-max`。本地验收继续默认使用 `AGENT_MOCK=1`，不会请求外部模型。

真实模型优先写仓库根目录的 `.env`（已 gitignore），例如：

```
AGENT_MOCK=0
LLM_API_KEY=你的百炼 API Key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AGENT_MODEL_DRAFT=qwen4-max
AGENT_MODEL_FINAL=qwen4-max
LLM_TRUST_ENV=0
```

也可在当前终端临时设置同名环境变量后运行：

```powershell
python tools/agent_cli.py --topic "廉洁与公私边界"
```

`LLM_API_KEY` 和 `LLM_BASE_URL` 是新配置名。为兼容原有部署，也支持 `OPENAI_API_KEY`、`OPENAI_BASE_URL`。非 MOCK 请求使用 JSON Schema 结构化输出，并继续通过 Pydantic 做业务校验。
默认不读取本机系统代理，若运行环境确实需要代理，再设置 `LLM_TRUST_ENV=1`。
