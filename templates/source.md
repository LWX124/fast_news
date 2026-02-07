---
tags:
  - fast-news
  - {{source}}
date: {{date}}
source: {{source}}
item_count: {{item_count}}
---

# {{icon}} {{display_name}} - {{date}}

> [!info] 来源信息
> - **来源**: {{display_name}}
> - **API**: {{api_used}}
> - **条目数**: {{item_count}}
> - **抓取时间**: {{fetch_time}}

{{#if error}}
> [!warning] 抓取错误
> {{error}}
{{/if}}

## 📋 内容列表

{{#each items}}
> [!{{callout_type}}] {{title}}
> **来源**: {{#if author}}{{author}}{{else}}{{../display_name}}{{/if}} | **时间**: {{date}}
> {{#if engagement}}**互动**: {{engagement_str}}{{/if}}
>
> {{#if summary}}{{summary}}{{/if}}
>
> 🔗 [原文链接]({{url}})

{{/each}}

---

[[Fast News/{{date}}/_Index|← 返回索引]]
