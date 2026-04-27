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
python -m quant_lab.cli smoke-test
```
