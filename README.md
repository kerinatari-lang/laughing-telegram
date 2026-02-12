# 订单数据整合与文档录入程序

这个小工具可以把原始订单 CSV 数据进行字段提取与清洗，并自动输出：

1. 可再次导入系统的 `orders_cleaned.csv`
2. 可直接归档或发送的 `order_report.md`

## 快速开始

```bash
python3 order_document_tool.py \
  --input sample/orders.csv \
  --output-dir output \
  --fields order_id,customer,amount,status
```

运行后会在 `output/` 下生成清洗后的 CSV 和 Markdown 报告。

## 支持配置文件（可选）

你可以通过 `--config` 传入 JSON 配置，例如：

```json
{
  "fields": ["order_id", "customer", "amount", "status", "created_at"],
  "amount_field": "amount",
  "status_field": "status",
  "status_mapping": {
    "PAID": "已付款",
    "PENDING": "待付款",
    "CANCELLED": "已取消"
  }
}
```

运行示例：

```bash
python3 order_document_tool.py \
  --input sample/orders.csv \
  --output-dir output \
  --config sample/config.json
```

## 输入格式

输入文件需为带表头的 CSV，例如：

```csv
order_id,customer,amount,status,created_at
A001,张三,99.50,PAID,2026-01-01
A002,李四,88.00,PENDING,2026-01-02
```

## 适用场景

- 每天收集多渠道订单，统一汇总
- 按固定字段输出“可录入文档”
- 形成标准化日报/周报材料
