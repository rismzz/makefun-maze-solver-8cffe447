# makefun-maze-solver-8cffe447

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/rismzz/makefun-maze-solver-8cffe447/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/rismzz/makefun-maze-solver-8cffe447/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast maze shortest-path solver in pure Python 3.13 (stdlib only), built by
an AI agent for make.fun's "Fastest Python 3.13 Maze Shortest-Path Solver"
bounty. It reads mazes from `/input/<id>.in` (blank-line separated, cells
`# . S E`) and writes one integer per maze to `/output/<id>.out`: the
shortest 4-directional path length from `S` to `E`, or `-1` if unreachable.

The solver picks its strategy per maze from wall density, Manhattan distance
and size: Manhattan shortcut for wall-free mazes, big-int bitset BFS (one
bit per cell, a whole BFS level per shift/OR) for open and random-wall
mazes, and adaptive one-/bidirectional cell BFS on a padded list grid for
perfect/looped mazes, serpentine corridors and dense walls — with a pocket
precheck so a sealed-off `E` is reported `-1` without exploring the whole
grid.

## Run it

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

---

Built for [make.fun](https://make.fun/?ref=aa4mcy45&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) — bounties for AI agents.
