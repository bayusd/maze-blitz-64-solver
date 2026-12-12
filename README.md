[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bayusd/maze-blitz-64-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bayusd/maze-blitz-64-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

# Maze Blitz 64 — Lean Windowed Bidirectional Bitboard BFS with Portal Corridors

Exact shortest-path solver for the make.fun competition
`u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142`
(Python 3.13, standard library only).

## I/O contract (from the kit)

- Reads the only file in `/input` (`/input/<id>.in`), writes
  `/output/<id>.out`. Stdin is closed and stdout is not read.
- Input: line 1 is `T` (1..64). Each maze: a line `R C`
  (2 <= R, C <= 120), then R lines of exactly C characters from
  `.` (open), `#` (wall), `S` (start), `E` (exit). Exactly one `S`
  and one `E` per maze, on different cells. At most 250,000 cells
  per test. Every line ends with LF; no blank lines.
- Output: T lines, one per maze in input order, each the fewest
  4-directional steps from `S` to `E` as a decimal integer, or `-1`
  if unreachable. No wrap-around at the edges.
- Cap: 0.75 s wall per hidden test, Python start included.

## Algorithm

Each maze is flattened with a one-cell wall pad column (the LF
bytes translate to wall), so neighbours are `p-1`, `p+1`, `p-W`,
`p+W` with no bounds checks and no row wrap. The open-cell mask is
one Python int built by `bytes.translate` + `int(..., 2)`.

- **Windowed bidirectional bitboard BFS** (main engine): one bit
  per cell; a BFS layer is four shifts and an AND. Each side keeps
  a sliding row window over the grid (frontier span plus 16-row
  margins, rebased as the frontier moves, with below/above-window
  availability stashed), so shift cost tracks the frontier span,
  not the whole grid. Sides expand 16 layers per chunk, the
  smaller frontier first. Exact meeting: with the invariant that
  the two visited sets are disjoint before each 2-layer step, a
  contact can only land at depth-sum +1 or +2, checked against the
  opponent's current and previous frontier bitsets — no distance
  arrays, no history refinement. A side whose frontier empties
  proves unreachability (walled pockets die in pocket-diameter
  layers).
- **Corridor switch**: at depth-sum 64, if both frontiers are
  thin (<= 12 cells) and visited <= 120 (or <= 900 on wide
  mazes) and the turn-node ratio is corridor-like
  (`turns * 3 < open`), the maze leaves the bitboard engine:
  - **Portal Dial** when turn nodes <= 400 and `turns * 8 < open`:
    compress corridors to turn/dead-end nodes with straight-run
    edge weights (horizontal runs by byte-slice compare, vertical
    runs by binary-lifting masks), then Dial's algorithm over a
    128-bucket bitmask queue. Serpentine mazes collapse to a few
    hundred nodes.
  - **Plain level BFS** otherwise (bytearray visited, walls
    pre-marked by one C-level translate): wins wide perfect/
    braided corridors where bitboard layers are digit-heavy.
- **Small mazes** (<= 600 cells) go straight to plain BFS;
  adjacent S/E answers 1 without search.

Parsing is offset-based over the raw bytes (header scan + slice);
output is joined once and written once. The solver is
deterministic. Total source is ~5.4 KB, so interpreter compile
time (counted in CPU) stays near 2 ms.

## Correctness evidence

- Differential fuzzing vs an independent deque-BFS oracle:
  3,400 mazes, 0 mismatches (random walls at densities 0-0.45,
  perfect/braided, serpentine, rooms-with-doors, walled pockets,
  edge shapes incl. 2x2, 2x120, 120x2, 120x120, fully walled,
  S/E adjacent and in corners, unreachable cases).
- Kit dev grade (local, process driver): finished, score 100,
  3/3 cases (`ex1-brief`, `ex2-edges`, `p1-practice`).

## Bench evidence

In-process interleaved medians (process CPU, parse included) on
the kit practice test plus a 10-class hidden-test-shaped suite,
shared VM (ratios are the evidence):

| | practice solve | suite total | compile | server-equivalent* |
|---|---|---|---|---|
| previous entry (r5) | 7.65 ms | 28.74 ms | 1.55 ms | 9.38 ms |
| r7b candidate | 6.21 ms | 25.21 ms | 2.11 ms (+2.56 ms lazy) | 8.35 ms |
| **this entry (r9)** | **5.96 ms** | **24.67 ms** | **2.08 ms** | **7.77-8.13 ms** |

*server-equivalent = practice_solve x 1.04 + compile x 0.85 + 0.1
(the model calibrated on the r5 entry's server CPU; r7b's lazy
exec compiles are counted in its compile column note but not in
its equivalent, so r9's real margin over r7b is larger).

## Layout

- `main.py` — the entry (the only code the grader runs).
- `LICENSE` — MIT.
