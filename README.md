# Review Agent

基于 LangGraph 的预测市场规则审校工作流，用于识别规则设计中的常识性风险，并给出是否需要人工复核的建议。

## 概述

Review Agent 关注“规则文本本身”是否存在常识性问题，不负责修改市场结算结果。

当前流程包含 5 个节点：

```text
START
  -> professor_generator
  -> professor_a
  -> professor_b
  -> professor_c
  -> review_gate
END
```

### 节点职责

- `professor_generator`：识别领域并生成 A/B/C 的专业常识画像
- `professor_a`：领域专家初审，给出 `A_ok` 与理由
- `professor_b`：方法论复审，给出 `B_ok` 与理由
- `professor_c`：最终仲裁，输出 `final_has_commonsense_error`、`error_summary`、`report`
- `review_gate`：风险门控，输出 `review_risk_score` 与 `needs_human_review`

## 核心特性

- 多专家协同审校（A/B/C + Gate）
- 结构化输出，便于系统集成
- 默认开启节点级日志（每节点打印 START/END/STATE_AFTER）
- 支持从 `data/02_loaded_log.json` 提取 `market_generation` 结果作为输入

## 安装

### 前置条件

- Python 3.9+
- pip 或 uv

### 安装依赖

```bash
pip install -r requirements.txt
```

> 如需运行 `tests/test_workflow.py`，请确保安装 `python-dotenv`。

## 环境变量

```bash
cp .env.example .env
```

`.env.example` 内容：

```env
# OpenAI credentials
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1

# Default model for OpenAI responses API
OPENAI_MODEL=gpt-4.1-mini
```

## 使用方式

### 1) 直接调用工作流

```python
from datetime import datetime
from src.graph import run

input_data = {
    "final_spec_json": {
        "title": "Proposal XYZ passes DAO governance vote",
        "rules": [
            "Resolves Yes if ...",
            "Resolves No if ...",
        ],
    },
    "title": "Proposal XYZ passes DAO governance vote",
    "rules": [
        "Resolves Yes if ...",
        "Resolves No if ...",
    ],
    "EndDate": "2026-06-30T23:59:59+00:00",
    "tags": ["Crypto", "DAO", "Governance"],
    "current_time": datetime.now().isoformat(),
}

result = run(input_data)
print(result["final_has_commonsense_error"])
print(result["review_risk_score"])
print(result["needs_human_review"])
```

### 2) 从 loaded log 提取输入并运行

仅提取 `market_generation` 结果并转换为 `run()` 输入：

```bash
python3 src/preprocess_loaded_log.py \
  --log-path data/02_loaded_log.json \
  --case-index 0 \
  --step-name market_generation \
  --output data/market_generation_input.json
```

提取后直接执行工作流：

```bash
python3 src/preprocess_loaded_log.py \
  --log-path data/02_loaded_log.json \
  --run-workflow \
  --output data/market_generation_input.json \
  --output-result data/market_generation_review_result.json
```

## 节点日志（默认开启）

每个节点输出：

- `[RUN <id>] [NODE <name>] START`
- `[RUN <id>] [NODE <name>] END duration_ms=... output_keys=[...]`
- `[RUN <id>] [NODE <name>] STATE_AFTER`（执行后全量 state JSON）

工作流结束输出：

- `[RUN <id>] WORKFLOW DONE duration_ms=...`
- 或失败时 `[RUN <id>] WORKFLOW FAILED duration_ms=...`

### 日志开关优先级

1. `run(input_data, enable_node_logs=...)`
2. 环境变量 `AUDIT_NODE_LOG_ENABLED`
3. 默认开启

环境变量可选值：

- 开启：`1`, `true`, `yes`, `on`
- 关闭：`0`, `false`, `no`, `off`

## 输入字段（主要）

| 字段 | 类型 | 说明 |
|---|---|---|
| `final_spec_json` | object | 建议主输入，至少包含 `title`、`rules` |
| `title` | string | 标题（兼容冗余） |
| `rules` | string or list[string] | 规则文本 |
| `EndDate` | string | 截止时间（可选） |
| `time_mappings` | object | 时间映射（可选） |
| `tags` | list or object | 标签（可选） |
| `current_time` | string | 当前时间（建议传入） |
| `llm_model` | string | 覆盖默认模型（可选） |

## 输出字段（主要）

| 字段 | 类型 | 说明 |
|---|---|---|
| `domain` | string | 识别领域 |
| `domain_confidence` | float | 领域置信度（0-1） |
| `A_ok` / `B_ok` | bool | A/B 审核结论 |
| `final_has_commonsense_error` | bool | 是否存在 HARD 常识错误 |
| `error_summary` | string | 错误摘要 |
| `patch_suggestions` | list[string] | 修订建议 |
| `citations` | list[string] | 引用片段 |
| `report` | string | 人类可读报告 |
| `review_risk_score` | float | 人工复核风险分（0-1） |
| `needs_human_review` | bool | 是否需要人工介入 |
| `human_review_reason` | string | 人工介入原因说明 |
| `human_review_triggers` | list[string] | 触发信号列表 |
| `human_review_threshold` | float | 当前阈值（默认 0.7） |

## 输出示例

```json
{
  "domain": "Military actions US-Iran",
  "domain_confidence": 0.92,
  "A_ok": true,
  "A_reason": ["..."],
  "B_ok": true,
  "B_reason": ["..."],
  "final_has_commonsense_error": false,
  "error_summary": "No commonsense errors detected.",
  "patch_suggestions": [],
  "citations": ["rules[1]"],
  "report": "**Overview**\\n...",
  "review_risk_score": 0.0,
  "needs_human_review": false,
  "human_review_reason": "Both experts agree ...",
  "human_review_triggers": ["other"],
  "human_review_threshold": 0.7
}
```

## 测试

运行全部测试：

```bash
python3 -m pytest -q
```

运行示例脚本：

```bash
python3 tests/test_workflow.py
```

## 目录结构

```text
review-agent/
├── data/
├── src/
│   ├── graph.py
│   ├── state.py
│   ├── preprocess_loaded_log.py
│   ├── context/
│   │   ├── professor_generator_domain.md
│   │   ├── professor_generator_profiles.md
│   │   ├── professor_generator_profiles_expand.md
│   │   ├── professor_a.md
│   │   ├── professor_b.md
│   │   ├── professor_c.md
│   │   └── review_gate.md
│   └── node/
│       ├── professor_generator.py
│       ├── professor_a.py
│       ├── professor_b.py
│       ├── professor_c.py
│       ├── review_gate.py
│       ├── node_logger.py
│       └── utils.py
├── tests/
│   ├── test_workflow.py
│   ├── test_review_gate.py
│   └── test_node_logging.py
├── requirements.txt
└── README.md
```

## 常见问题

### 1) 报错 `OPENAI_API_KEY is not set`

请确认 `.env` 已配置，并在当前 shell 会话中加载（例如 `source .env`）。

### 2) 输出日志太多

你可以关闭节点日志：

- `run(..., enable_node_logs=False)`
- 或设置 `AUDIT_NODE_LOG_ENABLED=0`

## License

MIT
