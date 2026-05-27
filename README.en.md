# FinClaw Coding Mode

[中文](README.md)

FinClaw Coding Mode is a design and research repository for adding a code-execution layer to the FinClaw financial AI platform. Its goal is to move precise computation, large-scale data processing, and professional visualization out of pure LLM reasoning and into a controlled Python execution workflow.

## Positioning

Pure LLM workflows are useful for reasoning and explanation, but they are unreliable for exact calculations such as backtests, factor normalization, portfolio optimization, Monte Carlo simulation, option pricing, and statistical testing. Coding Mode separates responsibilities:

- The LLM understands the task, designs the analysis plan, and interprets results.
- Python executes deterministic calculations, data transformations, and chart generation.
- The platform routes tasks between normal LLM mode and Coding Mode based on whether exact computation is required.

## Core Scenarios

The repository currently organizes financial coding needs into seven categories:

| Category | Focus |
| --- | --- |
| Quantitative backtesting | Net value curves, performance metrics, strategy comparison |
| Factor research | Cross-sectional processing, factor IC, grouped returns |
| Portfolio optimization | Mean-variance optimization, risk parity, constraints |
| Risk measurement | VaR/CVaR, stress tests, Monte Carlo simulation |
| Derivatives pricing | Black-Scholes, implied volatility, Greeks |
| Statistical analysis | Correlation, regression, hypothesis tests |
| Visualization and reporting | Financial charts, report-ready figures |

## Repository Structure

```text
AI-coding-mode/
├── docs/                  # Architecture, scenarios, and references
├── design/                # Executor, integration, and prompt-engineering designs
├── prototypes/            # Prototype folders for core scenario families
├── templates/             # Python code templates for generated analysis
├── evaluation/            # Evaluation matrix and metrics
├── tests/                 # Test placeholders
└── 调研/                  # Research materials and reference projects
```

Some folders preserve the original exported layout, including mirrored subdirectories. They are kept to avoid losing context during publication.

## How to Use

Start with the design documents:

```text
docs/overview.md
docs/architecture.md
docs/executor-design.md
docs/data-bridge.md
```

Then review scenario documents:

```text
docs/scenarios/01-quant-backtest.md
docs/scenarios/02-factor-research.md
docs/scenarios/03-portfolio-optimization.md
docs/scenarios/04-risk-measurement.md
docs/scenarios/05-derivatives-pricing.md
docs/scenarios/06-statistical-analysis.md
docs/scenarios/07-visualization.md
```

The `templates/` folder contains reusable Python templates that can be referenced by the code-generation layer.

## Development Notes

This repository is currently a design and prototype workspace rather than a packaged Python library. Recommended next steps:

1. Turn high-priority scenarios into executable prototypes.
2. Add unit tests for templates and numerical routines.
3. Define the code-execution I/O protocol as a stable contract.
4. Add safety checks for sandboxing, dependency allowlists, and output validation.

## Related Research

The project includes notes and references for FinRobot, AI Hedge Fund, OpenBB, Vibe Trading, vectorbt, Zipline, and other financial coding or research systems. These materials are used for architecture comparison and implementation inspiration.

## Disclaimer

This repository is for financial AI system design and research. It does not provide investment advice, trading recommendations, or production guarantees.
