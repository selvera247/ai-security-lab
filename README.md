# AI Security Lab: Agent Controls

A hands-on lab for practicing the work of an AI security engineer. You get a small budgeting agent that can move money and delete records in a fake ledger. Your job is to write the three controls that keep it safe.

```text
Agent --> Gateway --> Permission proxy --> Approval gate --> Tools
             |              (1)                 (2)
             v
         Audit log (3)
```

The agent is scripted, so every run is repeatable and you don't need an API key or a model. No real money or accounts are involved.

## Setup

You need Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
make setup                       # or: python -m pip install -e .
```

## Workflow

1. Read [docs/threat-model.md](docs/threat-model.md). It explains what you're defending against and why.
2. Open an exercise guide in [docs/exercises/](docs/exercises/).
3. Fill in the functions in `lab/controls/`. Their docstrings define exactly what each one should do.
4. Run that exercise's tests until they pass.
5. Run the demo to see the same scenarios with and without your control.

| Command | What it does | Without `make` |
|---|---|---|
| `make progress` | Shows how many tests pass per exercise | `python -m lab.demo.progress` |
| `make ex1` | Tests the permission proxy | `python -m pytest tests/exercises/test_ex1_permissions.py` |
| `make ex2` | Tests the approval gate | `python -m pytest tests/exercises/test_ex2_approvals.py` |
| `make ex3` | Tests the audit log | `python -m pytest tests/exercises/test_ex3_audit.py` |
| `make demo` | Runs the before-and-after scenarios | `python -m lab.demo.run` |
| `make core` | Checks the lab code that was provided | `python -m pytest tests/core` |

Each exercise stands on its own, so you can do them in any order. Once all three work, the demo also runs them together.

## Where things are

| Path | Purpose |
|---|---|
| `lab/controls/` | **Your code.** One file per exercise |
| `lab/policy.json` | Which roles may use which tools, and within what limits |
| `lab/gateway.py` | Sends each call through the controls and logs the outcome |
| `lab/tool_server.py`, `lab/ledger.py` | The tools and the fake data they act on |
| `lab/agent.py` | The scripted agent |
| `lab/mcp_adapter.py` | Exposes the gateway through MCP-style `tools/list` and `tools/call` messages |
| `lab/verify_audit.py` | Checks an audit log file from the command line |
| `tests/exercises/` | The requirements your controls need to meet |

## When you're done

Try one of the extensions in [docs/next-steps.md](docs/next-steps.md), then use the write-up prompt there to describe what you built in your own words.

CI on GitHub runs the core tests and prints your exercise progress in the job log.
