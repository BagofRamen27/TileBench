# TileBench — Codex project instructions

## Objective

Build an original, open-source Mahjong Solitaire simulation and AI research benchmark. TileBench is separate from MahjongLab, which studies four-player Mahjong. TileBench evaluates single-agent sequential decision-making, planning, search, and puzzle-solving.

Act as a senior software engineer and AI research developer. Inspect the repository before changing it. Prefer small, testable milestones. Explain assumptions and ask about ambiguous rules before implementing them.

## Milestone 1 — Research and specification

- Create RULES.md, ENGINE_PLAN.md, and EXPERIMENT_DESIGN.md.
- Document the selected Mahjong Solitaire rules and cite reliable rule references. Distinguish Mahjong Solitaire from multiplayer Mahjong.
- Define the standard 144-tile inventory: 34 ordinary types with four copies each, four flowers, and four seasons. Specify flower and season matching classes.
- Define legal removal: two matching, unobstructed tiles, each with no overlapping tile above and at least one free horizontal side.
- Document how coordinates, tile footprints, partial overlaps, and layers are represented. Distinguish supported layout geometry from individual tile identities.
- Do not copy proprietary game layouts, art, or interfaces. Use original layouts and visual assets.
- Define win (all tiles removed), deadlock (tiles remain but no legal pair exists), and budget exhaustion as distinct outcomes.

## Milestone 2 — Core engine

Use Python for the initial engine and a dependency-light, headless architecture. Keep business logic independent of any future UI.

- Implement immutable or safely copied board states, unique tile IDs, matching, open-tile detection, legal move enumeration, and validated pair removal.
- Implement multiple original layouts, seeded random board generation, and a guaranteed-solvable generation mode with a verified witness solution.
- Keep witness solutions hidden from agents. Record generator version, layout, seed, and generation mode.
- Support deterministic game replay.
- Write automated tests for tile inventory, side and top blocking, flower/season matching, legal and illegal moves, wins, deadlocks, reproducibility, and solution verification.
- Run all tests before starting the next milestone.

## Milestone 3 — Baseline solvers

Implement one common agent interface and these agents:
1. Uniform random legal move selection.
2. Greedy heuristic using mobility and newly freed tiles.
3. Budget-limited backtracking search.
4. Monte Carlo tree search using a documented selection policy.

Every agent receives the same allowed board information. Use explicit per-game or per-decision time/compute budgets. Never give an agent the generating solution. Log search effort and distinguish a proven deadlock or unsolvable state from a timeout.

## Milestone 4 — AI model integration

- Build configurable adapters for external LLMs, such as OpenAI, Anthropic, Google, and other providers.
- Use a standardized prompt and structured response containing a pair of tile IDs. Validate every response with the engine.
- Support mock providers for offline testing.
- Document full-information vs restricted-visibility evaluation; do not mix conditions in the same leaderboard.
- Record exact model/version, prompt version, temperature, limits, retries, latency, tokens, and costs when available.
- Use environment variables for credentials. Never commit secrets.
- Do not make paid API requests without the user's explicit authorization and budget.

## Milestone 5 — Experiments and export

Build a CLI to run reproducible batches across the same board seeds and layouts for every agent. Separate guaranteed-solvable boards from unrestricted random boards. Keep tuning and held-out evaluation boards separate.

Export CSV and JSON with at least:
- experiment_id, game_id, agent, model_version, layout, board_seed, generation_mode, trial, agent_seed
- outcome (win, deadlock, timeout, invalid_action, error), initial_tiles, remaining_tiles, tiles_cleared, moves
- invalid_decisions, decision_time_ms, total_runtime_ms, search_nodes_or_rollouts
- input_tokens, output_tokens, API_cost_usd (null when unavailable), prompt_version, budget, information_mode

Include summary metrics:
- Win rate, loss/deadlock rate, timeout rate, tile clearance rate, invalid action rate.
- Time per game and per decision, search effort, token usage, cost per completed game.
- Confidence intervals for win rates; paired win-rate comparisons across identical seeds; variability across repeated trials.
- Report counts and denominators, not percentages alone. Analyze speed/cost and accuracy separately rather than assuming computational budgets are equivalent across model types.

## Milestone 6 — Visualization

After the engine and benchmark pass their tests, build a distinct visualization for board inspection, step-by-step replay, and model performance. Do not let UI code determine game legality. Support export for further analysis in Excel or Python.

## Development workflow

- Maintain README.md with setup, commands, methodology, limitations, and sample output.
- Keep the rules, engine, agents, experiments, tests, and presentation separated.
- Use Git for version control, small coherent commits, and GitHub for collaboration when configured.
- Do not fabricate results or publish to GitHub without approval.
- At each milestone report completed work, test results, limitations, and the next step.

## Acceptance criteria for the initial prototype

A user can generate a reproducible board, inspect legal pairs, play or solve the board using at least random and greedy agents, run multiple seeded experiments, and export real results. All rule and determinism tests pass. Implement this foundation before spending money on external AI models.
