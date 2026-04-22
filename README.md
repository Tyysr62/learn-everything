# Learn Everything

Python CLI for generating learning documentation and interview-prep assets from a GitHub repository URL or a local code path.

## Install

```bash
python -m pip install -e ".[dev]"
```

## Run

```bash
learn-everything generate https://github.com/<owner>/<repo> --output ./output
learn-everything generate /path/to/your/repo --output ./output
```

Smoke/testing only:

```bash
learn-everything generate ./tests/fixtures/sample_repo --output ./output --provider fake --model fake-model
```

## Test

```bash
python -m pytest -v
```
