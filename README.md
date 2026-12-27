<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/img/banner-light.png" />
    <img alt="xuanji-write" src="docs/img/banner-dark.png" width="100%" />
  </picture>
</p>

[![License](https://img.shields.io/badge/License-GPL%20v3-5B9BF8.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-5B9BF8.svg)](https://www.python.org/)
[![CI](https://github.com/MRXOAD/xuanji-write/actions/workflows/ci.yml/badge.svg)](https://github.com/MRXOAD/xuanji-write/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/MRXOAD/xuanji-write?label=Release)](https://github.com/MRXOAD/xuanji-write/releases)

**玄玑写作**帮你续写中文长篇小说，也帮你回查已经写过的章节。你可以按人物找原文，接入模型后还可以按章纲起草、核对人物设定和追踪伏笔。

## 先用自己的电脑查一次人物

林栀第一次在哪一章被提到？王婶上次被提到之后，又写了几章？点图里的数字，就能看到这一章首次提及她的摘录、文件名和行号。

![都市悬疑示例的角色提及图，七名角色在三章中的提及次数和原文摘录](docs/img/cast-map.png)

有 Python 3.10 或更高版本即可。下载仓库后，这一步可以断网运行，无需安装依赖或提供 API 密钥。

```bash
git clone https://github.com/MRXOAD/xuanji-write.git
cd xuanji-write
python3 webnovel-writer/scripts/cast_map.py --project-root examples/demo-都市悬疑
```

双击当前目录下的 `cast-map.html`，输入人名筛选。示例含 3 章、7 个名字。试着找“林栀”，点击第 3 章的数字，再对照[示例书稿](examples/demo-都市悬疑)。

### 换成自己的书稿

把章节放在书稿的 `正文/` 下，支持 `第0001章.md` 或 `第1卷/第001章-标题.md`。默认从 `设定集/角色语料白名单.md` 逐行读取姓名，也可以直接指定名单。

```bash
python3 webnovel-writer/scripts/cast_map.py --project-root ~/my-novel --names "林栀,王婶" --output cast-map-my-novel.html
```

- 按姓名原文计数，标题、对话和回忆都算。别名分别统计，提及次数不能判断人物是否在场。
- “已隔”只计算最近提及后已收录的章节。发现重复章号时会列出文件，方便你核对。
- **报告含书稿摘录**，请在本地保管。脚本不会覆盖已有文件，再次生成时请用 `--output` 换一个文件名。

## 用模型续写示例

在仓库根目录执行，先确认 `~/my-novel` 这个目录还不存在。示例已有前三章正文和细纲。

```bash
python3 -m pip install -r requirements.txt
cp -R examples/demo-都市悬疑 ~/my-novel
```

按下方的[模型配置](#配-llm)填写书稿目录里的 `.env`，在 `~/my-novel/大纲/` 补好第 4 章细纲。仍从仓库根目录检查配置，再决定是否调用模型生成正文。模型服务可能收费。

```bash
python3 webnovel-writer/scripts/webnovel.py --project-root ~/my-novel llm env-check
python3 webnovel-writer/scripts/webnovel.py --project-root ~/my-novel llm draft --chapter 4
```

也可以用 Docker 启动 FastAPI 和 Streamlit。

```bash
cp .env.docker.example .env  # 填 DEEPSEEK_API_KEY
mkdir -p books && cp -r examples/demo-都市悬疑 books/default
docker-compose up
```

## 实测数

| 指标 | 数 |
|---|---|
| 单章生成 | 28 秒 (deepseek-chat) |
| 单章成本 | $0.003 - $0.01 |
| 全本审查 | 0.3 秒/章 × 7 类正则 |
| 一次 batch 69 章失败 | 2 章(都是 API 断流,重跑成功) |
| 单元测试 | [GitHub Actions](https://github.com/MRXOAD/xuanji-write/actions/workflows/ci.yml) 验证 Python 3.10 / 3.12 |

## 11 层一致性堵漏

写 800 章的难点不是写得快,是不让它忘。每一层独立生效,挂掉一层不影响其他:

1. **Story System 主合约**(`设定集/故事合约.md`) — 全书宪法,核心冲突 / 主角弧 / 反派弧 / 节奏 / 写作纪律,优先级高于单章细节
2. **角色锚点**(`设定集/角色约束.md`) — 每行一条角色定义,自动注入 system prompt
3. **大纲驱动** — 每章必须有 `大纲/第NNN章-XXX.md`,缺则从 `*阶段支架.md` 表格自动生成降级版
4. **长程上下文混合** — 近 2 章 + 卷头章 + 跨段锚点 + quest 主线 + 未回收伏笔的源章
5. **卷头 transition 注入** — 写卷头章时叠加上一卷尾章摘要 + 新卷阶段支架,防止情绪 / 节奏断链
6. **角色对白样本** — 从已写章节抽该角色的对白模式,挑 4 条注入(每 30 章自动刷新)
7. **章末 audit 正则** — 7 类:修仙词 / 主角名串稿 / 元信息漏字 / 死活状态 / 字数异常 / 自造姓氏 / 姐姐错名
8. **audit 失败自动 retry** — 错误清单注入 user prompt 重写一次
9. **伏笔自动追踪** — 用监控小 LLM 提"引入悬念 + 兑现旧悬念",超 20 章未推进的回写到下章
10. **L2 / L3 自动检查** — `chapter%10` 跑章级 fact-check,`chapter%80` 跑 20 章段级 review,异常落 `审查报告/`
11. **RAG 反向检索** — 大纲跟历史章节相似度 ≥ 0.7 视为"已写过",反向注入"避免桥段复读"

写章前自带 4 项预检(大纲存在 / 角色匹配 / 卷号一致 / API 配置),不过预检自动跑可用 `--no-preflight` 关。详见 [`docs/long-term-consistency.md`](docs/long-term-consistency.md)。

## 配 LLM

`.env` 写正文最小配置:

```bash
LLM_BASE_URL=https://api.deepseek.com
LLM_CHAT_MODEL=deepseek-chat
LLM_REASONING_MODEL=deepseek-reasoner
DEEPSEEK_API_KEY=sk-xxx
```

**写作 / 监控分两套 API**(可选,省 6 倍以上成本)。监控指伏笔抽取 / L2 章级 / L3 段级,跑频率高,挂便宜小模型即可:

```bash
# 写作 deepseek-chat($0.27/M),监控 qwen-turbo($0.04/M)
MONITORING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MONITORING_CHAT_MODEL=qwen-turbo-latest
MONITORING_API_KEY=sk-xxx
```

不配 `MONITORING_*` 自动 fallback 到 writing API。支持网关回退、ModelScope embedding、Jina rerank,详见 [`docs/codex-llm.md`](docs/codex-llm.md)。

## 实时面板

![写作进度面板](docs/img/dashboard-react-full.png)

两套面板,任选:

**Streamlit "vibe" 进度面板**(8866 端口,5 秒刷新):
- 顶部 4 个 KPI:章号 / 字数 / 卷号 / 进度条
- 章节字数折线 + LLM 调用统计(p50/p95 latency / token / cost)
- 全本质量热力图 20×N(绿 PASS / 黄 WARN / 红 FAIL)
- 未回收伏笔散点图(纵轴 = 距今多少章未推进)
- 章末钩子分布 + L2/L3 检查报告分类

**React + FastAPI dashboard**(8000 端口,30+ 端点 + SSE 实时):
- 数据总览 / 设定词典 / 关系图谱(force-graph 3D)/ 章节一览 / 文档浏览 / 追读力

```bash
streamlit run webnovel-writer/dashboard_vibe.py -- --project-root <BOOK>
python -m webnovel-writer.dashboard.server --project-root <BOOK> --port 8000
```

## CLI 速查

```bash
# 写作
webnovel.py llm draft --chapter 1                            # 单章,自带预检 + audit retry
webnovel.py llm batch-draft --from-chapter 1 --to-chapter 20 --parallel 3 --skip-on-error

# 检查 / 维护
python scripts/preflight.py --project-root <BOOK> --chapter 232
python scripts/draft_audit.py --project-root <BOOK> --chapter 250
python scripts/check_pipeline.py --project-root <BOOK> --chapter 240    # 自动选 L1/L2/L3
python scripts/llm_stats.py --project-root <BOOK> --by-task             # token + cost
python scripts/extract_character_voice.py --project-root <BOOK>         # 手动刷新对白样本
python scripts/foreshadowing_tracker.py --project-root <BOOK> --list-open --max-age 30

# state 修
python scripts/update_state.py --project-root <BOOK> --set-genre "民俗悬疑"
python scripts/update_state.py --project-root <BOOK> --audit-volumes    # 卷号自校准

# RAG 索引
python scripts/data_modules/rag_adapter.py --project-root <BOOK> rebuild-all
```

环境变量(都可在 `.env` 配):

| 变量 | 默认 | 说明 |
|---|---|---|
| `WEBNOVEL_AUTO_CHECK` | `L2` | `L2` / `L3` / `off`,控制写完一章后自动跑哪一档 |
| `WEBNOVEL_FORESHADOWING_AUTO` | `1` | `0` 关闭伏笔自动追踪 |
| `WEBNOVEL_VOICE_AUTO` | `1` | `0` 关闭对白样本自动刷新 |
| `WEBNOVEL_VOICE_INTERVAL` | `30` | 对白样本刷新间隔(章) |

## examples

- [`examples/demo-玄幻短篇/`](examples/demo-玄幻短篇/) 修仙模板,沈砚之 / 青鸾宗,3 章细纲 + 故事合约
- [`examples/demo-都市悬疑/`](examples/demo-都市悬疑/) 现代连环案,陈晓白 / 网约车,**带 3 章实跑正文 + 故事合约**

## 跟同类项目比

| | xuanji-write | webnovel-writer 上游 v6.0 | AI_NovelGenerator | autonovel |
|---|---|---|---|---|
| 章末规则审查 + 失败 retry | ✓ | ✗ | 部分 | ✗ |
| 多 LLM 路由 fallback | ✓ | ✗ | ✗ | ✗ |
| **写作 / 监控分两套 API** | ✓ | ✗ | ✗ | ✗ |
| 全本质量热力图 | ✓ | ✗ | ✗ | ✗ |
| token / cost 自动统计 | ✓ | ✗ | ✗ | ✗ |
| 角色对白样本注入 + 自动刷新 | ✓ | ✗ | character_state | ✗ |
| 伏笔自动追踪 | ✓ | ✗ | ✗ | propagation debt |
| 长程上下文混合(5 类来源 + 卷头 transition) | ✓ | ✓ | ✗ | ✓ |
| Story System 主合约 | ✓ | ✓ | ✗ | 五层共演化 |
| **RAG 反向检索防桥段复读** | ✓ | ✗ | ✗ | ✗ |
| L2 / L3 自动分级检查 | ✓ | 部分 | ✗ | ✗ |
| Docker compose 一键起 | ✓ | ✗ | ✗ | ✗ |
| 多 agent 协作 | ✗ | ✗ | ✗ | ✓ |

## 文档

- [`docs/long-term-consistency.md`](docs/long-term-consistency.md) — 11 层一致性方案
- [`docs/architecture.md`](docs/architecture.md) — 架构与模块
- [`docs/commands.md`](docs/commands.md) — 命令详解
- [`docs/codex-llm.md`](docs/codex-llm.md) — Codex 集成 + LLM 配置(网关 / 监控分流)
- [`docs/rag-and-config.md`](docs/rag-and-config.md) — RAG 索引
- [`docs/genres.md`](docs/genres.md) — 题材模板
- [`docs/operations.md`](docs/operations.md) — 运维和恢复
- [`docs/workspace.md`](docs/workspace.md) — 工作区布局

## 致谢

Fork 自 [`lingfengQAQ/webnovel-writer`](https://github.com/lingfengQAQ/webnovel-writer),保留 GPL v3。Story System 概念借鉴上游 v6.0,章末规则审查思路借鉴 autonovel 的 propagation debt,dashboard 视觉对标 wandb / linear / vercel。

## License

GPL v3,继承自上游。详见 [LICENSE](LICENSE)。
