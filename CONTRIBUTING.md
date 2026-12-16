# Contributing to pypaw

Thanks for helping! pypaw follows the spirit of [TM1py](https://github.com/cubewise-code/tm1py):
one service class per kind of PAW object, thin objects over the JSON PAW returns, and
no hidden magic.

## Set up

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate elsewhere)
pip install -e ".[dev,tm1py]"
pytest
ruff check src tests && ruff format src tests
```

## Guidelines

- Every new endpoint gets a method on the matching service and an offline test with `responses`.
- Note the PAW release that introduced the endpoint in the docstring (e.g. *PAW 2.1.25 / 3.1.12*).
- If you validated an endpoint against a live PAW, say which version in the pull request.
- Never commit credentials, tenant ids or token caches.
