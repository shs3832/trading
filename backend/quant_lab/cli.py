from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from quant_lab.backtest.engine import run_backtest
from quant_lab.config import load_config
from quant_lab.data.curated_universe import DEFAULT_SMOKE_TICKERS, curated_universe_for
from quant_lab.data.pykrx_provider import PykrxPriceProvider, fetch_kodex200_benchmark, fetch_market_universe
from quant_lab.data.sample_data import write_sample_data
from quant_lab.data.storage import raw_path, read_csv, result_path, write_csv
from quant_lab.paths import CONFIG_DIR, RAW_DATA_DIR, RESULTS_DIR
from quant_lab.risk.market_regime import is_risk_off
from quant_lab.strategy.factors import score_candidates
from quant_lab.strategy.filters import apply_risk_filters
from quant_lab.strategy.portfolio import build_equal_weight_portfolio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="quant_lab", description="K-Quant Lab MVP 0/1 CLI")
    parser.add_argument("--config", default=str(CONFIG_DIR / "strategy.yaml"), help="strategy config path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("show-config")
    sub.add_parser("run-sample")

    smoke = sub.add_parser("smoke-test")
    smoke.add_argument("--start", default="2022-01-03")
    smoke.add_argument("--end", default="2024-12-30")
    smoke.add_argument("--tickers", nargs="*", default=None)

    fetch = sub.add_parser("fetch-prices")
    fetch.add_argument("--start", required=True)
    fetch.add_argument("--end", required=True)
    fetch.add_argument("--tickers", nargs="*", default=None)

    sub.add_parser("validate-data")

    backtest = sub.add_parser("run-backtest")
    backtest.add_argument("--prices", default=str(raw_path("prices.csv")))
    backtest.add_argument("--universe", default=str(raw_path("universe.csv")))
    backtest.add_argument("--benchmark", default=str(raw_path("benchmark.csv")))
    backtest.add_argument("--start", default=None)
    backtest.add_argument("--end", default=None)
    backtest.add_argument("--source", default="pykrx", choices=["sample", "pykrx"])

    recommend = sub.add_parser("recommend")
    recommend.add_argument("--date", required=True)
    recommend.add_argument("--prices", default=str(raw_path("prices.csv")))
    recommend.add_argument("--universe", default=str(raw_path("universe.csv")))
    recommend.add_argument("--benchmark", default=str(raw_path("benchmark.csv")))

    risk = sub.add_parser("risk-check")
    risk.add_argument("--date", required=True)
    risk.add_argument("--prices", default=str(raw_path("prices.csv")))
    risk.add_argument("--universe", default=str(raw_path("universe.csv")))

    sub.add_parser("make-report")

    run_all = sub.add_parser("run-all")
    run_all.add_argument("--start", required=True)
    run_all.add_argument("--end", required=True)
    run_all.add_argument("--tickers", nargs="*", default=None)

    args = parser.parse_args(argv)
    config = load_config(args.config)

    if args.command == "show-config":
        print(json.dumps(config, ensure_ascii=False, indent=2))
        return 0
    if args.command == "run-sample":
        return _run_sample(config)
    if args.command == "smoke-test":
        return _smoke_test(args, config)
    if args.command == "fetch-prices":
        return _fetch_prices(args.start, args.end, args.tickers)
    if args.command == "validate-data":
        return _validate_data()
    if args.command == "run-backtest":
        return _run_backtest_from_files(args, config)
    if args.command == "recommend":
        return _recommend(args, config)
    if args.command == "risk-check":
        return _risk_check(args, config)
    if args.command == "make-report":
        return _make_report()
    if args.command == "run-all":
        _fetch_prices(args.start, args.end, args.tickers)
        return _run_backtest_from_files(
            argparse.Namespace(
                prices=str(raw_path("prices.csv")),
                universe=str(raw_path("universe.csv")),
                benchmark=str(raw_path("benchmark.csv")),
                start=args.start,
                end=args.end,
                source="pykrx",
            ),
            config,
        )
    raise AssertionError(f"Unhandled command: {args.command}")


def _run_sample(config: dict) -> int:
    paths = write_sample_data()
    prices = read_csv(Path(paths.prices))
    universe = read_csv(Path(paths.universe))
    benchmark = read_csv(Path(paths.benchmark))
    result = run_backtest(prices, universe, benchmark, config, source="sample", write_results=True)
    print(f"sample data written: {paths}")
    print(f"summary written: {result_path('backtest_summary.json')}")
    print(json.dumps(result.summary["performance"], ensure_ascii=False, indent=2))
    return 0


def _smoke_test(args: argparse.Namespace, config: dict) -> int:
    tickers = args.tickers or DEFAULT_SMOKE_TICKERS
    print(f"smoke-test start={args.start} end={args.end} tickers={len(tickers)}")
    _fetch_prices(args.start, args.end, tickers)

    universe = curated_universe_for(tickers)
    write_csv(universe, raw_path("universe.csv"))
    print(f"curated universe written: {raw_path('universe.csv')} ({len(universe)} rows)")

    _validate_data()
    result = run_backtest(
        read_csv(raw_path("prices.csv")),
        read_csv(raw_path("universe.csv")),
        read_csv(raw_path("benchmark.csv")),
        config,
        start=args.start,
        end=args.end,
        source="pykrx",
        write_results=True,
    )
    _print_smoke_summary(result.summary)
    print(f"report: {result_path('report.html')}")
    return 0


def _fetch_prices(start: str, end: str, tickers: list[str] | None) -> int:
    provider = PykrxPriceProvider()
    prices = provider.fetch_prices(start, end, tickers=tickers)
    try:
        universe = fetch_market_universe(end)
    except Exception as exc:
        universe = pd.DataFrame()
        print(f"warning: market universe fetch failed; fallback universe created ({exc})")
    if universe.empty:
        fallback_tickers = tickers or sorted(prices["ticker"].astype(str).unique().tolist())
        universe = pd.DataFrame(
            {
                "ticker": fallback_tickers,
                "name": fallback_tickers,
                "market": "UNKNOWN",
                "sector": "UNKNOWN",
                "security_type": "common",
            }
        )
        print("warning: market universe is empty; fallback universe created")
    benchmark = fetch_kodex200_benchmark(start, end)
    write_csv(prices, raw_path("prices.csv"))
    write_csv(universe, raw_path("universe.csv"))
    write_csv(benchmark, raw_path("benchmark.csv"))
    print(f"prices: {raw_path('prices.csv')} ({len(prices)} rows)")
    print(f"universe: {raw_path('universe.csv')} ({len(universe)} rows)")
    print(f"benchmark: {raw_path('benchmark.csv')} ({len(benchmark)} rows)")
    return 0


def _validate_data() -> int:
    required = [raw_path("prices.csv"), raw_path("universe.csv"), raw_path("benchmark.csv")]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        sample_required = [raw_path("sample_prices.csv"), raw_path("sample_universe.csv"), raw_path("sample_benchmark.csv")]
        missing_sample = [str(path) for path in sample_required if not path.exists()]
        if missing_sample:
            raise FileNotFoundError("Missing data files. Run fetch-prices or run-sample first: " + ", ".join(missing + missing_sample))
        required = sample_required
    prices = read_csv(required[0])
    universe = read_csv(required[1])
    benchmark = read_csv(required[2])
    _require_columns(prices, ["date", "ticker", "close", "volume", "trading_value"], "prices")
    _require_columns(universe, ["ticker", "name", "market", "sector", "security_type"], "universe")
    _require_columns(benchmark, ["date", "symbol", "close"], "benchmark")
    print("data validation passed")
    return 0


def _run_backtest_from_files(args: argparse.Namespace, config: dict) -> int:
    prices = read_csv(Path(args.prices))
    universe = read_csv(Path(args.universe))
    benchmark = read_csv(Path(args.benchmark))
    result = run_backtest(prices, universe, benchmark, config, start=args.start, end=args.end, source=args.source, write_results=True)
    print(f"results written under: {RESULTS_DIR}")
    print(json.dumps(result.summary["performance"], ensure_ascii=False, indent=2))
    return 0


def _recommend(args: argparse.Namespace, config: dict) -> int:
    prices = read_csv(Path(args.prices))
    universe = read_csv(Path(args.universe))
    benchmark = read_csv(Path(args.benchmark))
    risk_off = is_risk_off(benchmark, args.date, int(config["market_regime"]["moving_average_days"]))
    eligible, excluded = apply_risk_filters(prices, universe, config, args.date)
    scored = score_candidates(eligible, config["factors"]["mvp1_weights"])
    portfolio = build_equal_weight_portfolio(scored, config, risk_off=risk_off)
    write_csv(portfolio, result_path("recommended_portfolio.csv"))
    write_csv(excluded, result_path("risk_check_excluded_stocks.csv"))
    print(f"recommended portfolio: {result_path('recommended_portfolio.csv')} ({len(portfolio)} rows)")
    return 0


def _risk_check(args: argparse.Namespace, config: dict) -> int:
    prices = read_csv(Path(args.prices))
    universe = read_csv(Path(args.universe))
    _, excluded = apply_risk_filters(prices, universe, config, args.date)
    write_csv(excluded, result_path("risk_check_excluded_stocks.csv"))
    print(excluded["reasons"].str.get_dummies(sep="; ").sum().sort_values(ascending=False).to_string() if not excluded.empty else "no exclusions")
    return 0


def _make_report() -> int:
    summary_path = result_path("backtest_summary.json")
    report_path = result_path("report.html")
    if not summary_path.exists() or not report_path.exists():
        raise FileNotFoundError("Run run-sample or run-backtest first; report.html is generated with backtest results.")
    print(f"report ready: {report_path}")
    return 0


def _require_columns(df: pd.DataFrame, columns: list[str], label: str) -> None:
    missing = set(columns).difference(df.columns)
    if missing:
        raise ValueError(f"{label} missing columns: {sorted(missing)}")


def _print_smoke_summary(summary: dict) -> None:
    performance = summary["performance"]
    print("\nMVP 1 smoke-test summary")
    print(f"reliability: {summary['reliability']['grade']} - {summary['reliability']['reason']}")
    print(f"evaluation_start: {summary['evaluation']['start']}")
    print(f"evaluation_end: {summary['evaluation']['end']}")
    print(f"warmup_months_excluded: {summary['evaluation']['warmup_months']}")
    print(f"cumulative_return: {performance['cumulative_return']:.4f}")
    print(f"benchmark_cumulative_return: {performance['benchmark_cumulative_return']:.4f}")
    print(f"excess_return: {performance['excess_return']:.4f}")
    print(f"mdd: {performance['mdd']:.4f}")
    print(f"turnover: {performance['turnover']:.4f}")
    print(f"cost_impact: {performance['cost_impact']:.4f}")
    print("risk_warnings:")
    for warning in summary["risk_warnings"]:
        print(f"- {warning}")


if __name__ == "__main__":
    raise SystemExit(main())
