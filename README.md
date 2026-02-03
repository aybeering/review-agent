# Review Agent

基于 LangGraph 的预测市场规则常识性错误审校工作流。

## 📋 概述

Review Agent 是一个自动化审校系统，用于检测二元预测市场规则中的常识性错误。它采用多专家链条架构（A/B/C），通过领域专家、方法论评估和仲裁总结三个角色协同工作，输出警告和修订建议，但不改变 PASS/FAIL 结果。

## ✨ 特性

- 🎯 **动态领域检测**：自动识别规则所属领域（金融、体育、政治等）
- 👥 **多专家协同**：三位专家角色分工明确，交叉验证
- 📋 **规则分类**：将规则归入五类核心要素
- ⚠️ **仅警告模式**：输出常识性错误警告，不影响结算结果
- 📝 **人类可读报告**：生成结构化的审校报告

## 🏗️ 架构

```
START → professor_generator → rule_classifier → professor_A → professor_B → professor_C → END
```

### 节点说明

| 节点 | 职责 |
|------|------|
| `professor_generator` | 判断领域，生成三位专家的背景与职责 |
| `rule_classifier` | 将规则归入五类：对象锚点、事件判据、时间边界、证据边界、冲突/失败关闭 |
| `professor_a` | 领域专家，判断规则是否存在专业领域中的常识性错误 |
| `professor_b` | 方法论评估，评估专家A的判断是否逻辑严谨、证据充分 |
| `professor_c` | 仲裁总结，根据A/B结果进行最终归因，输出警告与建议 |

### 常识性错误类型

- `factual_impossibility` - 事实不可能
- `logical_contradiction` - 逻辑矛盾
- `definition_mismatch` - 定义不匹配
- `domain_invariant_violation` - 领域不变量违反
- `time_boundary_conflict` - 时间边界冲突
- `evidence_boundary_conflict` - 证据边界冲突

## 📦 安装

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

## 🚀 使用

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
python test_workflow.py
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
  "error_types": [],
  "patch_suggestions": ["..."],
  "report": "**Overview**\n..."
}
```

## 📁 项目结构

```
review-agent/
├── .env.example          # 环境变量示例
├── .env                  # 环境变量配置（不提交）
├── requirements.txt      # Python 依赖
├── test_workflow.py      # 测试脚本
├── md/                   # 设计文档
│   ├── design.md         # 详细设计说明
│   ├── idea.md           # 设计思路演进
│   └── v3.md             # V3 版本说明
└── src/
    ├── __init__.py
    ├── graph.py          # LangGraph 工作流定义
    ├── state.py          # 状态类型定义
    ├── context/          # Prompt 模板
    │   ├── professor_a.md
    │   ├── professor_b.md
    │   ├── professor_c.md
    │   ├── professor_generator_domain.md
    │   ├── professor_generator_profiles.md
    │   └── rule_classifier.md
    └── node/             # 工作流节点
        ├── __init__.py
        ├── professor_a.py
        ├── professor_b.py
        ├── professor_c.py
        ├── professor_generator.py
        ├── rule_classifier.py
        └── utils.py
```

## 📊 输入/输出字段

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
| `expert_profiles` | Object | 生成的专家画像 |
| `rule_classes` | List | 规则分类结果 |
| `A_ok` | Boolean | 专家A判断结果 |
| `A_reason` | List[String] | 专家A理由 |
| `B_ok` | Boolean | 专家B判断结果 |
| `B_reason` | List[String] | 专家B理由 |
| `final_has_commonsense_error` | Boolean | 最终是否存在常识性错误 |
| `error_types` | List[String] | 错误类型列表 |
| `patch_suggestions` | List[String] | 修订建议 |
| `citations` | List[String] | 引用的规则片段 |
| `report` | String | 人类可读的完整报告 |

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
