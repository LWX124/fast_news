# Fast News

多源新闻聚合 Claude Code Skill

## 安装

```bash
# 克隆仓库
git clone <repo-url> ~/.claude/skills/fast-news

# 或者使用 Claude Code 安装
claude skill install <repo-url>
```

## 配置

编辑 `config/settings.json` 配置 API Keys：

```json
{
  "api_keys": {
    "xai_api_key": "your-xai-api-key",
    "twitter_bearer_token": "your-twitter-bearer-token",
    "reddit_client_id": "your-reddit-client-id",
    "reddit_client_secret": "your-reddit-client-secret",
    "producthunt_api_key": "your-producthunt-api-key"
  }
}
```

或者设置环境变量：

```bash
export XAI_API_KEY="your-xai-api-key"
export TWITTER_BEARER_TOKEN="your-twitter-bearer-token"
export REDDIT_CLIENT_ID="your-reddit-client-id"
export REDDIT_CLIENT_SECRET="your-reddit-client-secret"
export PRODUCTHUNT_API_KEY="your-producthunt-api-key"
```

## 使用

在 Claude Code 中使用以下触发词：

- `快速新闻` / `fast news` - 获取最近2天的新闻
- `获取最近7天的新闻` - 指定时间范围
- `新闻导出到obsidian` - 保存到 Obsidian
- `清理过期新闻` - 清理旧数据
- `新闻统计` - 查看统计信息

## 数据源

| 来源 | API | 需要配置 |
|------|-----|----------|
| X (Twitter) | xAI / Twitter v2 | API Key |
| Reddit | OAuth / Public JSON | 可选 |
| HackerNews | Firebase | 无需 |
| ProductHunt | GraphQL | API Key |
| Toolify | Web Scrape | 无需 |

## 许可

MIT
