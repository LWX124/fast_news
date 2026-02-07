#!/usr/bin/env python3
"""
Fast News - 主抓取脚本
"""
import argparse
import json
import sys
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional, Dict, Any

# 添加路径
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from shared.schema import Report, FetchResult
from shared.config import get_settings, get_sources_config, is_source_available
from sources import get_source, get_available_sources


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='Fast News - 多源新闻聚合')

    parser.add_argument(
        '--days', '-d',
        type=int,
        default=None,
        help='获取最近N天的新闻'
    )
    parser.add_argument(
        '--from', '-f',
        dest='from_date',
        type=str,
        help='开始日期 (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--to', '-t',
        dest='to_date',
        type=str,
        help='结束日期 (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--sources', '-s',
        type=str,
        nargs='+',
        help='指定数据源 (x, reddit, hackernews, producthunt, toolify)'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        choices=['json', 'text', 'markdown'],
        default='json',
        help='输出格式'
    )
    parser.add_argument(
        '--limit', '-l',
        type=int,
        default=20,
        help='每个来源的最大条目数'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )

    return parser.parse_args()


def get_date_range(args) -> tuple:
    """获取日期范围"""
    settings = get_settings()
    default_days = settings.get('default_days', 2)
    max_days = settings.get('max_days', 30)

    today = datetime.now().date()

    if args.from_date and args.to_date:
        from_date = args.from_date
        to_date = args.to_date
    elif args.days:
        days = min(args.days, max_days)
        from_date = (today - timedelta(days=days)).isoformat()
        to_date = today.isoformat()
    else:
        from_date = (today - timedelta(days=default_days)).isoformat()
        to_date = today.isoformat()

    return from_date, to_date


def fetch_source(source_name: str, from_date: str, to_date: str, limit: int, verbose: bool) -> FetchResult:
    """抓取单个数据源"""
    if verbose:
        print(f"[INFO] Fetching {source_name}...", file=sys.stderr)

    try:
        source = get_source(source_name, limit=limit)
        if not source.is_available():
            return FetchResult(
                source=source_name,
                items=[],
                success=False,
                error=f"{source_name} is not available (API not configured)",
                fetch_time=datetime.now().isoformat()
            )
        return source.fetch(from_date, to_date, limit=limit)
    except Exception as e:
        return FetchResult(
            source=source_name,
            items=[],
            success=False,
            error=str(e),
            fetch_time=datetime.now().isoformat()
        )


def fetch_all(
    sources: List[str],
    from_date: str,
    to_date: str,
    limit: int,
    verbose: bool
) -> Dict[str, FetchResult]:
    """并行抓取所有数据源"""
    results = {}

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(fetch_source, source, from_date, to_date, limit, verbose): source
            for source in sources
        }

        for future in as_completed(futures):
            source = futures[future]
            try:
                result = future.result()
                results[source] = result
                if verbose:
                    status = "✓" if result.success else "✗"
                    count = len(result.items)
                    print(f"[{status}] {source}: {count} items", file=sys.stderr)
            except Exception as e:
                results[source] = FetchResult(
                    source=source,
                    items=[],
                    success=False,
                    error=str(e),
                    fetch_time=datetime.now().isoformat()
                )

    return results


def output_json(report: Report):
    """JSON 格式输出"""
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))


def output_text(report: Report):
    """文本格式输出"""
    print(f"Fast News Report")
    print(f"================")
    print(f"Range: {report.range_from} to {report.range_to}")
    print(f"Generated: {report.generated_at}")
    print(f"Total items: {report.total_items}")
    print()

    for source, result in report.results.items():
        print(f"\n## {source.upper()} ({len(result.items)} items)")
        if not result.success:
            print(f"   Error: {result.error}")
            continue

        for item in result.items:
            engagement_str = ""
            if item.engagement:
                parts = []
                if item.engagement.score:
                    parts.append(f"⬆️{item.engagement.score}")
                if item.engagement.comments:
                    parts.append(f"💬{item.engagement.comments}")
                if item.engagement.likes:
                    parts.append(f"❤️{item.engagement.likes}")
                engagement_str = " | ".join(parts)

            author_str = f" - {item.author}" if item.author else ""
            print(f"   • {item.title[:60]}{'...' if len(item.title) > 60 else ''}")
            print(f"     {item.url}")
            if engagement_str:
                print(f"     {engagement_str}{author_str}")


def output_markdown(report: Report):
    """Markdown 格式输出"""
    print(f"# Fast News Report")
    print()
    print(f"**Range:** {report.range_from} to {report.range_to}")
    print(f"**Generated:** {report.generated_at}")
    print(f"**Total items:** {report.total_items}")
    print()

    source_icons = {
        'x': '🐦',
        'reddit': '🔴',
        'hackernews': '🔶',
        'producthunt': '🚀',
        'toolify': '🤖'
    }

    for source, result in report.results.items():
        icon = source_icons.get(source, '📰')
        print(f"\n## {icon} {source.title()} ({len(result.items)} items)")

        if not result.success:
            print(f"\n> ⚠️ Error: {result.error}")
            continue

        for item in result.items:
            engagement_parts = []
            if item.engagement:
                if item.engagement.score:
                    engagement_parts.append(f"⬆️ {item.engagement.score}")
                if item.engagement.comments:
                    engagement_parts.append(f"💬 {item.engagement.comments}")
                if item.engagement.likes:
                    engagement_parts.append(f"❤️ {item.engagement.likes}")

            engagement_str = " | ".join(engagement_parts) if engagement_parts else ""
            author_str = f" by {item.author}" if item.author else ""

            print(f"\n- [{item.title}]({item.url})")
            if engagement_str or author_str:
                print(f"  - {engagement_str}{author_str}")


def main():
    args = parse_args()

    # 获取日期范围
    from_date, to_date = get_date_range(args)

    # 确定要抓取的数据源
    available_sources = get_available_sources()
    if args.sources:
        sources = [s for s in args.sources if s in available_sources]
    else:
        sources = available_sources

    if args.verbose:
        print(f"[INFO] Date range: {from_date} to {to_date}", file=sys.stderr)
        print(f"[INFO] Sources: {', '.join(sources)}", file=sys.stderr)

    # 抓取数据
    results = fetch_all(sources, from_date, to_date, args.limit, args.verbose)

    # 创建报告
    total_items = sum(len(r.items) for r in results.values())
    report = Report(
        range_from=from_date,
        range_to=to_date,
        generated_at=datetime.now().isoformat(),
        results=results,
        total_items=total_items
    )

    # 输出
    if args.output == 'json':
        output_json(report)
    elif args.output == 'text':
        output_text(report)
    elif args.output == 'markdown':
        output_markdown(report)


if __name__ == '__main__':
    main()
