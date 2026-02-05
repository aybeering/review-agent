# Review Agent

基于 LangGraph 的预测市场规则常识性错误审校工作流。

## 概述

Review Agent 是一个自动化审校系统，用于检测二元预测市场**规则设计**中的常识性逻辑错误。它采用多专家链条架构（A/B/C），通过领域专家、方法论评估和仲裁总结三个角色协同工作，输出警告和修订建议。

**核心原则**：只关注规则设计本身是否存在逻辑问题，不关注市场时效性（如截止日期已过）。

## 特性

- **动态领域检测**：自动识别规则所属领域（金融、体育、政治、加密货币等）
- **多专家协同**：三位专家角色分工明确，交叉验证
- **保守判定**：遵循"宁可漏报，不可误报"原则，减少误报
- **仅警告模式**：输出常识性错误警告，不影响结算结果
- **人类可读报告**：生成结构化的审校报告

## 架构

```
START → professor_generator → professor_a → professor_b → professor_c → END
```

### 节点说明

| 节点 | 职责 |
|------|------|
| `professor_generator` | 判断领域，生成三位专家的专业常识指导 |
| `professor_a` | 领域专家，判断规则是否存在专业领域中的常识性错误 |
| `professor_b` | 方法论评估，评估专家A的判断是否逻辑严谨、证据充分 |
| `professor_c` | 仲裁总结，根据A/B结果进行最终归因，输出警告与建议 |

## 审核规则

### 错误分类标准

| 类型 | 定义 | 处理方式 |
|------|------|----------|
| **HARD 错误** | 清晰的不可能性、内部矛盾、定义不匹配，导致规则无法执行 | 标记 `final_has_commonsense_error: true` |
| **SOFT 问题** | 模糊性、缺失细节、改进机会 | 标记 `final_has_commonsense_error: false`，在 `patch_suggestions` 中给出建议 |

### 检查维度

1. **逻辑不可能性**：规则是否存在内部矛盾？事件是否在物理或逻辑上不可能？
2. **定义不匹配**：规则测量的概念是否与标题一致？
3. **时间边界冲突**：截止日期是否在事件可能被知晓之前/之后？（仅当规则设计本身有问题时）
4. **领域不变量违反**：规则是否违反该领域的基本事实？

### 不属于 HARD 错误的情况

- 市场截止日期已过（时效性问题，不是规则设计问题）
- 规则存在模糊性但可以合理解释
- 缺失某些细节但不影响规则执行
- 周末/节假日相关问题（除非规则明确要求在该日期执行特定操作）

## 安装

### 前置条件

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) (推荐) 或 pip

### 安装步骤

```bash
# 克隆项目
git clone <repository-url>
cd review-agent

# 创建虚拟环境（使用 uv）
uv venv
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt
```

### 配置环境变量

复制环境变量示例文件并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API 配置：

```env
# OpenAI credentials
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1

# Default model for OpenAI responses API
OPENAI_MODEL=gpt-4.1-mini
```

## 使用

### 基本用法

```python
from src.graph import run
from datetime import datetime

input_data = {
    "final_spec_json": {
        "title": "市场标题",
        "rules": "市场规则描述...",
    },
    "title": "市场标题",
    "rules": "市场规则描述...",
    "EndDate": "2026-03-01T00:00:00+08:00",
    "tags": ["Finance", "Commodities"],
    "current_time": datetime.now().isoformat(),
}

result = run(input_data)
print(result["report"])
```

### 运行测试脚本

```bash
source .venv/bin/activate
python tests/test_workflow.py
```

### 输出示例

```json
{
  "domain": "Finance/Economy",
  "domain_confidence": 1.0,
  "A_ok": true,
  "A_reason": ["..."],
  "B_ok": true,
  "B_reason": ["..."],
  "final_has_commonsense_error": false,
  "error_summary": "No commonsense errors detected.",
  "patch_suggestions": ["..."],
  "report": "**Overview**\n..."
}
```

## 项目结构

```
review-agent/
├── .env.example          # 环境变量示例
├── .env                  # 环境变量配置（不提交）
├── requirements.txt      # Python 依赖
├── src/
│   ├── __init__.py
│   ├── graph.py          # LangGraph 工作流定义
│   ├── state.py          # 状态类型定义
│   ├── context/          # Prompt 模板
│   │   ├── professor_a.md
│   │   ├── professor_b.md
│   │   ├── professor_c.md
│   │   ├── professor_generator_domain.md
│   │   └── professor_generator_profiles.md
│   └── node/             # 工作流节点
│       ├── __init__.py
│       ├── professor_a.py
│       ├── professor_b.py
│       ├── professor_c.py
│       ├── professor_generator.py
│       └── utils.py
├── tests/                # 测试脚本
│   └── test_workflow.py
├── scripts/              # 批量处理脚本
│   └── batch_review_polymarket.py
└── reports/              # 审核报告输出目录
```

## 输入/输出字段

### 输入字段

| 字段 | 类型 | 必需 | 描述 |
|------|------|------|------|
| `final_spec_json` | Object | 是 | 包含 title 和 rules 的 JSON |
| `title` | String | 是 | 市场标题 |
| `rules` | String | 是 | 市场规则描述 |
| `EndDate` | String | 否 | 截止时间 (ISO 8601) |
| `tags` | List[String] | 否 | 标签列表 |
| `current_time` | String | 否 | 当前时间 |

### 输出字段

| 字段 | 类型 | 描述 |
|------|------|------|
| `domain` | String | 检测到的领域 |
| `domain_confidence` | Float | 领域置信度 (0-1) |
| `expert_commonsense` | Object | 生成的专家专业常识指导 |
| `A_ok` | Boolean | 专家A判断结果 (true=无错误) |
| `A_reason` | List[String] | 专家A理由 |
| `B_ok` | Boolean | 专家B判断结果 (true=同意A的推理) |
| `B_reason` | List[String] | 专家B理由 |
| `final_has_commonsense_error` | Boolean | 最终是否存在常识性错误 |
| `error_summary` | String | 错误摘要描述 |
| `patch_suggestions` | List[String] | 修订建议 |
| `citations` | List[String] | 引用的规则片段 |
| `report` | String | 人类可读的完整报告 |

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
