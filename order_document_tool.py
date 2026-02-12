#!/usr/bin/env python3
"""订单整合与文档录入工具。

功能：
1. 从 CSV 文件读取订单数据。
2. 按用户指定字段抽取并清洗数据。
3. 自动汇总订单数量、金额、状态分布。
4. 输出：
   - 结构化 CSV（便于后续系统导入）
   - Markdown 文档（便于人工查看、归档）
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


@dataclass
class OrderSummary:
    total_orders: int
    total_amount: Decimal
    status_counter: Counter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="整合订单并录入文档")
    parser.add_argument("--input", required=True, help="原始订单 CSV 文件路径")
    parser.add_argument("--output-dir", default="output", help="输出目录（默认 output）")
    parser.add_argument(
        "--fields",
        help="需要保留的字段，逗号分隔。例如：order_id,customer,amount,status",
    )
    parser.add_argument(
        "--config",
        help="可选 JSON 配置文件。可定义 fields/status_mapping/amount_field/status_field",
    )
    parser.add_argument("--amount-field", default="amount", help="金额字段名（默认 amount）")
    parser.add_argument("--status-field", default="status", help="状态字段名（默认 status）")
    parser.add_argument(
        "--doc-name",
        default="order_report.md",
        help="输出文档文件名（默认 order_report.md）",
    )
    parser.add_argument(
        "--cleaned-name",
        default="orders_cleaned.csv",
        help="输出清洗后 CSV 文件名（默认 orders_cleaned.csv）",
    )
    return parser.parse_args()


def load_config(config_path: str | None) -> dict:
    if not config_path:
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_fields(cli_fields: str | None, config: dict, source_headers: list[str]) -> list[str]:
    if cli_fields:
        fields = [x.strip() for x in cli_fields.split(",") if x.strip()]
    else:
        fields = config.get("fields", source_headers)

    missing = [f for f in fields if f not in source_headers]
    if missing:
        raise ValueError(f"以下字段在输入 CSV 中不存在: {', '.join(missing)}")
    return fields


def normalize_row(row: dict[str, str], fields: Iterable[str], status_mapping: dict[str, str]) -> dict[str, str]:
    normalized = {}
    for field in fields:
        value = (row.get(field) or "").strip()
        if field in {"status", "订单状态"} and value in status_mapping:
            value = status_mapping[value]
        normalized[field] = value
    return normalized


def parse_decimal(value: str) -> Decimal:
    if not value:
        return Decimal("0")
    cleaned = value.replace(",", "").replace("¥", "").strip()
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return Decimal("0")


def summarize(rows: list[dict[str, str]], amount_field: str, status_field: str) -> OrderSummary:
    total_amount = Decimal("0")
    counter = Counter()

    for row in rows:
        total_amount += parse_decimal(row.get(amount_field, ""))
        counter[row.get(status_field, "未知") or "未知"] += 1

    return OrderSummary(total_orders=len(rows), total_amount=total_amount, status_counter=counter)


def write_cleaned_csv(rows: list[dict[str, str]], fields: list[str], output_path: Path) -> None:
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown_report(rows: list[dict[str, str]], fields: list[str], summary: OrderSummary, output_path: Path) -> None:
    lines = [
        "# 订单整合报告",
        "",
        "## 一、汇总信息",
        f"- 订单总数：**{summary.total_orders}**",
        f"- 订单总金额：**{summary.total_amount}**",
        "- 状态分布：",
    ]

    for status, count in summary.status_counter.most_common():
        lines.append(f"  - {status}: {count}")

    lines.extend(["", "## 二、订单明细", "", "| " + " | ".join(fields) + " |", "| " + " | ".join(["---"] * len(fields)) + " |"])

    for row in rows:
        lines.append("| " + " | ".join(row.get(field, "") for field in fields) + " |")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    args = parse_args()
    config = load_config(args.config)

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"输入文件不存在: {input_path}")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    status_mapping = config.get("status_mapping", {})
    amount_field = config.get("amount_field", args.amount_field)
    status_field = config.get("status_field", args.status_field)

    with open(input_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("输入 CSV 缺少表头")

        fields = resolve_fields(args.fields, config, reader.fieldnames)
        rows = [normalize_row(row, fields, status_mapping) for row in reader]

    summary = summarize(rows, amount_field=amount_field, status_field=status_field)

    cleaned_path = output_dir / args.cleaned_name
    report_path = output_dir / args.doc_name

    write_cleaned_csv(rows, fields, cleaned_path)
    write_markdown_report(rows, fields, summary, report_path)

    print(f"已生成清洗数据: {cleaned_path}")
    print(f"已生成订单文档: {report_path}")


if __name__ == "__main__":
    main()
