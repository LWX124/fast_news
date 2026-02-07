---
tags:
  - fast-news
  - index
date: {{date}}
sources: {{sources}}
total_items: {{total_items}}
---

# 📰 Fast News - {{date}}

> [!summary] 今日概览
> - **时间范围**: {{range_from}} 至 {{range_to}}
> - **来源数量**: {{source_count}}
> - **总条目数**: {{total_items}}

## 📊 来源统计

| 来源 | 条目数 | 状态 |
|------|--------|------|
{{#each sources}}
| [[Fast News/{{../date}}/{{name}}|{{icon}} {{display_name}}]] | {{count}} | {{status}} |
{{/each}}

## 🔗 快速导航

{{#each sources}}
- [[Fast News/{{../date}}/{{name}}|{{icon}} {{display_name}}]] ({{count}})
{{/each}}

---

*生成时间: {{generated_at}}*
