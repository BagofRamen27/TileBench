# TileBench

A Mahjong Solitaire simulator and reproducible single-player planning benchmark.
Requires Python 3.10+ with the standard library. No packages or API keys are needed for local play.

## Play

Run `python site_app.py` or double-click Start.cmd on Windows. Open
[the simulator](http://127.0.0.1:8765/) while the process is running.
Use Board settings to pick a layout, seed and deal. New game chooses a fresh seed. Hint highlights a legal pair. Shuffle rearranges live faces and exposes a match, without guaranteeing a complete solution. Undo reverses a shuffle or move. These assists are excluded from benchmark games. Use Run, Step, Undo
or click a pair. The browser requests legal moves from the local Python engine.
Stop the server with Ctrl+C. GitHub Pages alone cannot run this server.

## Benchmark

```sh
python -m unittest
python bench.py --agents random greedy dfs mock --count 5 --trials 2 --budget 2000
python bench.py --agents greedy mcts --layout canal --mode random --split tune --budget 12
```

Open runs/<experiment ID>/index.html for an offline replay and win rates.
games.csv and games.json hold individual results. summary.json contains
intervals, paired comparisons and timing. History and latencies are JSON strings.
Use --seed for a starting index. Tuning index i maps to -(i+1) with a separate
RNG namespace. Use the same Python version for exact reproducibility.

On a five-seed Terrace solvable smoke run with two trials, greedy won 6/10,
random 2/10 and DFS 4/10 with six timeouts. These are development examples.
Reserve fresh seeds for formal evaluation.

Random samples uniformly. Greedy checks all successors for mobility, then
newly open tiles. Both have at most 72 decisions. DFS caches visited masks
and uses --budget nodes per game. Allow at least 72. MCTS uses --budget
rollouts per decision with UCT (mean clearance plus sqrt(2 ln(parent visits)
divided by child visits)), uniform playouts and most-visited final choice.
Effort units differ. The interactive simulator replans each step with a fresh
seed offset, 1500 nodes for DFS or 10 rollouts for MCTS. Use the CLI for scoring.

## Optional providers

Mock chooses the first legal pair offline. OpenAI, Anthropic and Google adapters
use OPENAI_API_KEY, ANTHROPIC_API_KEY or GOOGLE_API_KEY from the environment.
External use requires --agents with one provider name in lowercase, --model with
an explicit compatible model ID and --calls with a positive batch request cap.
Calls may incur charges. The cap is a request count, not a dollar limit.
Use provider billing controls. External endpoints have not been live-tested.
Only models accepting temperature zero and max_tokens 128 are supported.
Costs are unknown for external calls. No retries. Provider outputs may vary.

See [rules](RULES.md), [geometry](ENGINE_PLAN.md) and [methodology](EXPERIMENT_DESIGN.md).



## Deal versions

Version 2 solvable deals mix layers and separate matching faces by more than
one tile width or height, including diagonal and stacked neighbors. Each deal
is verified by replay. Random deals and interactive shuffles allow adjacent
matches. Use generator_version when comparing experiments. The example above
uses version 1, which remains available for replay.
