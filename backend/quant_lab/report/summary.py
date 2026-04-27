from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def write_summary_json(summary: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_html_report(summary: dict, monthly: pd.DataFrame, selected: pd.DataFrame, excluded: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    warnings = summary.get("risk_warnings", [])
    warning_items = "".join(f"<li>{item}</li>" for item in warnings)
    risk_summary_html = _risk_summary_table(summary.get("risk_summary", {}))
    selected_html = selected.tail(20).to_html(index=False) if not selected.empty else "<p>No selected stocks.</p>"
    excluded_html = excluded.tail(50).to_html(index=False) if not excluded.empty else "<p>No exclusions.</p>"
    monthly_html = monthly.to_html(index=False) if not monthly.empty else "<p>No monthly returns.</p>"
    html = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>{summary['project']['strategy_name']} Report</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 32px; line-height: 1.5; }}
    h1, h2 {{ color: #17202a; }}
    table {{ border-collapse: collapse; width: 100%; margin: 12px 0 28px; font-size: 13px; }}
    th, td {{ border: 1px solid #d8dee4; padding: 6px 8px; text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    .warning {{ background: #fff7e6; border: 1px solid #f0c36d; padding: 12px; }}
  </style>
</head>
<body>
  <h1>{summary['project']['strategy_name']}</h1>
  <p><strong>주의:</strong> 이 결과는 투자 조언 또는 수익 보장이 아니라 전략 검증 도구의 출력입니다.</p>
  <h2>Risk Warnings First</h2>
  <div class="warning"><ul>{warning_items}</ul></div>
  <h2>Risk Summary</h2>
  {risk_summary_html}
  <h2>Reliability Grade</h2>
  <p><strong>{summary['reliability']['grade']}</strong> - {summary['reliability']['reason']}</p>
  <h2>Evaluation Window</h2>
  <pre>{json.dumps(summary['evaluation'], ensure_ascii=False, indent=2)}</pre>
  <h2>Evaluated Performance</h2>
  <pre>{json.dumps(summary['performance'], ensure_ascii=False, indent=2)}</pre>
  <h2>Full Period Reference</h2>
  <pre>{json.dumps(summary['full_period_performance'], ensure_ascii=False, indent=2)}</pre>
  <h2>Monthly Returns</h2>
  {monthly_html}
  <h2>Final Selected Stocks</h2>
  {selected_html}
  <h2>Recent Excluded Stocks</h2>
  {excluded_html}
  <h2>Data Limitations</h2>
  <ul>{"".join(f"<li>{item}</li>" for item in summary['reliability']['limitations'])}</ul>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")
    return path


def _risk_summary_table(risk_summary: dict) -> str:
    if not risk_summary:
        return "<p>No risk summary.</p>"
    rows = [
        ("평가 시작일", risk_summary.get("evaluation_start")),
        ("평가 종료일", risk_summary.get("evaluation_end")),
        ("Warm-up 제외 개월", risk_summary.get("warmup_months")),
        ("최종 편입 종목 수", risk_summary.get("latest_selected_count")),
        ("최종 코스닥 비중", f"{float(risk_summary.get('latest_kosdaq_weight', 0.0)):.2%}"),
        ("최대 허용 코스닥 비중", f"{float(risk_summary.get('max_allowed_kosdaq_weight', 0.0)):.2%}"),
        ("최대 업종", risk_summary.get("latest_max_sector")),
        ("최대 업종 비중", f"{float(risk_summary.get('latest_max_sector_weight', 0.0)):.2%}"),
        ("최대 허용 업종 비중", f"{float(risk_summary.get('max_allowed_sector_weight', 0.0)):.2%}"),
        ("시장 위험 국면 개월", risk_summary.get("risk_off_months")),
        ("총 제외 기록 수", risk_summary.get("total_exclusions")),
    ]
    body = "".join(f"<tr><th>{label}</th><td>{value}</td></tr>" for label, value in rows)
    return f"<table><tbody>{body}</tbody></table>"
