from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from quant_lab.paths import CONFIG_DIR


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        loaded = yaml.safe_load(file) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"YAML root must be an object: {path}")
    return loaded


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(
    strategy_path: str | Path | None = None,
    risk_path: str | Path | None = None,
) -> dict[str, Any]:
    strategy_file = Path(strategy_path) if strategy_path else CONFIG_DIR / "strategy.yaml"
    risk_file = Path(risk_path) if risk_path else CONFIG_DIR / "risk.yaml"

    config = load_yaml(strategy_file)
    if risk_file.exists():
        config["risk_config"] = load_yaml(risk_file)
    validate_safety(config)
    return config


def validate_safety(config: dict[str, Any]) -> None:
    safety = config.get("safety", {})
    if safety.get("order_mode") != "disabled":
        raise ValueError("MVP 0/1 requires safety.order_mode=disabled")
    if safety.get("allow_live_order") is not False:
        raise ValueError("MVP 0/1 requires safety.allow_live_order=false")
    if int(safety.get("max_order_amount_krw", 0)) != 0:
        raise ValueError("MVP 0/1 requires max_order_amount_krw=0")
    if int(safety.get("max_daily_orders", 0)) != 0:
        raise ValueError("MVP 0/1 requires max_daily_orders=0")
