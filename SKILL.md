---
name: fast-news
description: 多源新闻聚合工具 - 从 X、Reddit、HackerNews、ProductHunt、Toolify 等平台获取最新资讯
version: 0.1.0
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - WebFetch
  - WebSearch
  - Task
---

# Fast News - 多源新闻聚合 Skill

## 概述

Fast News 是一个多源新闻聚合工具，支持从以下平台获取资讯：
- **X (Twitter)**: 通过 xAI API 或 Twitter API v2 获取关注列表动态
- **Reddit**: 通过 OAuth API 或公开 JSON 接口获取热门帖子
- **HackerNews**: 通过 Firebase API 获取热门文章
- **ProductHunt**: 通过 GraphQL API 获取新产品
- **Toolify**: 通过网页抓取获取 AI 工具趋势

## 触发词

### Mode A: 快速获取（默认2天）
- `快速新闻`
- `最新资讯`
- `fast news`
- `fetch news`
- `抓取新闻`

### Mode B: 指定时间范围
- `获取最近N天的新闻`
- `fetch news from last N days`
- `新闻 --days N`
- `资讯 从 YYYY-MM-DD 到 YYYY-MM-DD`

### Mode C: 输出到 Obsidian
- `新闻导出到obsidian`
- `fast news --to-obsidian`
- `保存新闻到obsidian`
- `news to obsidian`

### Mode D: 清理过期新闻
- `清理过期新闻`
- `cleanup old news`
- `删除旧新闻`
- `归档新闻`

### Mode E: 查看统计
- `新闻统计`
- `news stats`
- `资讯来源统计`

---

## Mode A: 快速获取

### 触发条件
用户请求获取最新新闻，未指定时间范围

### 工作流程

```
1. 读取配置
   Claude 读取 config/settings.json 获取 API 配置和默认参数

2. 执行抓取脚本
   Bash: python3 {skill_path}/scripts/fetch_news.py --days 2 --output json

3. 处理输出
   Claude 解析 JSON 输出，按来源分类展示：
   - 过滤低质量内容
   - 翻译非中文标题（如需要）
   - 按分类整理（政治政策、金融、AI工具、用户需求、工具趋势）

4. 展示结果
   以结构化格式输出到终端
```

### 输出格式

```markdown
## 📰 Fast News - 最近2天资讯

### 🐦 X (Twitter)
- [标题1](链接) - @用户 - 2024-01-07
- [标题2](链接) - @用户 - 2024-01-06

### 🔴 Reddit
- [标题1](链接) - r/subreddit - ⬆️ 1.2k
- [标题2](链接) - r/subreddit - ⬆️ 890

### 🔶 HackerNews
- [标题1](链接) - 💬 234 comments
- [标题2](链接) - 💬 156 comments

### 🚀 ProductHunt
- [产品名](链接) - 简介 - ⬆️ 567
- [产品名](链接) - 简介 - ⬆️ 432

### 🤖 Toolify
- [工具名](链接) - 分类 - ⭐ 4.8
```

---

## Mode B: 指定时间范围

### 触发条件
用户指定了具体的时间范围，如"最近7天"、"从1月1日到1月7日"

### 工作流程

```
1. 解析时间参数
   Claude 从用户输入中提取时间范围（最大30天）

2. 读取配置并执行
   Bash: python3 {skill_path}/scripts/fetch_news.py --from YYYY-MM-DD --to YYYY-MM-DD --output json

3. 处理和展示
   同 Mode A
```

### 参数限制
- 最大时间跨度：30天
- 默认时间跨度：2天

---

## Mode C: 输出到 Obsidian

### 触发条件
用户请求将新闻保存到 Obsidian

### 工作流程

```
1. 读取 Obsidian 配置
   Claude 读取 config/obsidian.json 获取 vault 路径和输出设置

2. 执行抓取
   Bash: python3 {skill_path}/scripts/fetch_news.py --days N --output json

3. 生成 Obsidian 文件
   Claude 根据模板生成 Markdown 文件：
   - 按日期创建文件夹: Fast News/YYYY-MM-DD/
   - 按来源创建文件: X.md, Reddit.md, HackerNews.md, ProductHunt.md, Toolify.md
   - 创建索引文件: _Index.md

4. 写入文件
   Write: 将生成的 Markdown 写入 Obsidian vault

5. 确认完成
   输出生成的文件列表和统计
```

### Obsidian 文件结构

```
{vault}/Fast News/
├── YYYY-MM-DD/
│   ├── _Index.md          # 当日索引
│   ├── X.md               # X/Twitter 资讯
│   ├── Reddit.md          # Reddit 资讯
│   ├── HackerNews.md      # HackerNews 资讯
│   ├── ProductHunt.md     # ProductHunt 资讯
│   └── Toolify.md         # Toolify 资讯
└── YYYY-MM-DD/
    └── ...
```

### 文件命名规则
- 日期文件夹: `YYYY-MM-DD`
- 索引文件: `_Index.md`
- 来源文件: `{Source}.md`
- Wikilink 格式: `[[Fast News/YYYY-MM-DD/Source#item-id|标题]]`

### Obsidian Callout 使用

```markdown
> [!info] 📰 新闻标题
> 来源: @用户 | 时间: 2024-01-07
> [原文链接](url)
>
> 摘要内容...

> [!tip] 🚀 产品推荐
> ProductHunt 今日热门
> ...

> [!warning] 🔥 热门话题
> 高互动内容
> ...
```

---

## Mode D: 清理过期新闻

### 触发条件
用户请求清理或归档旧新闻

### 工作流程

```
1. 确认操作 ⚠️ CLAUDE_ACTION_REQUIRED
   Claude 必须先向用户确认：
   - 清理范围（多少天前的新闻）
   - 操作类型（删除 or 归档）
   - 目标位置（Obsidian / 缓存 / 全部）

2. 用户确认后执行
   根据用户选择：
   - 删除: 直接删除指定文件/文件夹
   - 归档: 移动到 Archive 文件夹

3. 报告结果
   输出清理/归档的文件列表和统计
```

### 确认对话示例

```
Claude: 请确认清理操作：
- 清理范围: 30天前的新闻
- 操作类型: [删除] / [归档]
- 目标: [Obsidian文件] / [缓存数据] / [全部]

请回复确认或修改参数。
```

### 归档结构

```
{vault}/Fast News/
├── Archive/
│   └── 2024-01/
│       ├── 2024-01-01/
│       └── 2024-01-02/
└── 2024-02-07/  # 当前新闻
```

---

## Mode E: 查看统计

### 触发条件
用户请求查看新闻统计信息

### 工作流程

```
1. 读取状态文件
   Read: data/state.json

2. 统计分析
   - 各来源抓取数量
   - 时间分布
   - 分类分布
   - 缓存状态

3. 展示统计
   以表格或图表形式输出
```

---

## 配置文件

### config/settings.json
```json
{
  "default_days": 2,
  "max_days": 30,
  "sources": {
    "x": {
      "enabled": true,
      "api": "xai",
      "fallback": "twitter_v2"
    },
    "reddit": {
      "enabled": true,
      "api": "oauth",
      "fallback": ["public_json", "web_search"]
    },
    "hackernews": {
      "enabled": true
    },
    "producthunt": {
      "enabled": true
    },
    "toolify": {
      "enabled": true
    }
  },
  "api_keys": {
    "xai_api_key": "",
    "twitter_bearer_token": "",
    "reddit_client_id": "",
    "reddit_client_secret": "",
    "producthunt_api_key": ""
  },
  "cache": {
    "enabled": true,
    "ttl_hours": 1
  }
}
```

### config/obsidian.json
```json
{
  "vault_path": "",
  "output_folder": "Fast News",
  "use_callouts": true,
  "generate_wikilinks": true,
  "date_format": "YYYY-MM-DD"
}
```

### config/categories.json
```json
{
  "categories": [
    {
      "name": "政治政策",
      "keywords": ["政策", "政治", "法规", "监管", "policy", "regulation", "government"]
    },
    {
      "name": "金融",
      "keywords": ["金融", "股票", "投资", "crypto", "finance", "stock", "investment"]
    },
    {
      "name": "AI工具",
      "keywords": ["AI", "人工智能", "机器学习", "LLM", "GPT", "Claude", "模型"]
    },
    {
      "name": "用户需求",
      "keywords": ["需求", "痛点", "问题", "求助", "how to", "help"]
    },
    {
      "name": "工具趋势",
      "keywords": ["trending", "热门", "新品", "launch", "发布"]
    }
  ]
}
```

---

## 数据模型

### NewsItem
```python
@dataclass
class NewsItem:
    id: str
    source: str           # x, reddit, hackernews, producthunt, toolify
    title: str
    url: str
    author: Optional[str]
    date: str             # ISO format
    content: Optional[str]
    category: Optional[str]
    engagement: Optional[Engagement]
    metadata: Dict[str, Any]

@dataclass
class Engagement:
    score: Optional[int]
    comments: Optional[int]
    likes: Optional[int]
    reposts: Optional[int]
```

---

## 扩展性

### 添加新数据源

1. 在 `scripts/sources/` 下创建新的适配器文件
2. 实现 `BaseSource` 接口
3. 在 `config/settings.json` 中添加配置
4. 在 `scripts/sources/__init__.py` 中注册

### BaseSource 接口
```python
class BaseSource(ABC):
    @abstractmethod
    def fetch(self, from_date: str, to_date: str) -> List[NewsItem]:
        pass

    @abstractmethod
    def is_available(self) -> bool:
        pass
```

---

## 依赖

- Python 3.9+
- requests
- python-dateutil

---

## 版本历史

### v0.1.0 (2024-02-07)
- 初始版本
- 支持 X、Reddit、HackerNews、ProductHunt、Toolify
- 支持 Obsidian 输出
- 支持清理和归档功能
