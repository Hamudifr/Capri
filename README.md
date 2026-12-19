# Capri

Provider-neutral Python runtime for reliable, evidence-driven AI workflows:
durable state, permissioned execution, bounded orchestration, project memory.

An agent's work should be provable, not just plausible.

[![Python quality](https://github.com/Hamudifr/Capri/actions/workflows/quality.yml/badge.svg)](https://github.com/Hamudifr/Capri/actions/workflows/quality.yml)
[![CodeQL](https://github.com/Hamudifr/Capri/actions/workflows/codeql.yml/badge.svg)](https://github.com/Hamudifr/Capri/actions/workflows/codeql.yml)
[![Keep-alive](https://github.com/Hamudifr/Capri/actions/workflows/keep-alive.yml/badge.svg)](https://github.com/Hamudifr/Capri/actions/workflows/keep-alive.yml)
[![Python 3.15](https://img.shields.io/badge/python-3.15-blue)](docs/PYTHON_SUPPORT_POLICY.md)
[![Runtime deps: stdlib only](https://img.shields.io/badge/runtime%20deps-stdlib%20only-teal)](pyproject.toml)

## Quick start

```bash
python -m pip install .
capri doctor
```

Run the tests:

```bash
python -m unittest discover -s tests
```

## Status

Experimental personal project. The runtime is a CLI (`capri`); it is not a
hosted service. The [status page](https://capri-orcin.vercel.app) only reports
repository/infrastructure health.

## Documentation

- [Detailed overview](docs/OVERVIEW.md) — capabilities, architecture, FAQ
- [Docs index](docs/README.md) — every document, grouped
- [Golden rules](docs/GOLDEN_RULES.md) — quality before implementation
- [AI Atlas](docs/AI_ATLAS.md) — subsystem map for agents
- [Roadmap](docs/CAPABILITY_ROADMAP.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
