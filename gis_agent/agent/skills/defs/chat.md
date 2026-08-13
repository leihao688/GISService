---
name: chat
description: 通用土壤分析助手，处理各类请求（持有全部工具）
triggers: []
tools: "*"
priority: 1
examples:
  - 你好
  - 帮我看看土壤数据
  - 分析一下酸化情况
prompt_file: rag_main_path
---

通用兜底技能。system prompt 由 prompts 配置中的 rag_main_path 指定文件提供。
当用户的请求无法匹配到 data / knowledge / spatial 任一专家角色时，回退到本技能，
持有全部 MCP 工具，可应对泛化请求。
