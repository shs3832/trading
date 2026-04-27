# K-Quant Lab Backend

Python CLI backend for MVP 0 and MVP 1.

```bash
pip install -e ".[dev]"
python -m quant_lab.cli run-sample
pytest
```

For pykrx:

```bash
pip install -e ".[dev,pykrx]"
python -m quant_lab.cli fetch-prices --start 2018-01-01 --end 2026-04-27
```
