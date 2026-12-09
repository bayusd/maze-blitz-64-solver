[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bayusd/maze-blitz-64-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bayusd/maze-blitz-64-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

# 64-Maze Blitz — Fastest Python Solver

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

The grid is padded with a one-cell wall border and flattened, so
neighbours are `p-1`, `p+1`, `p-W`, `p+W` with no per-neighbour
bounds checks and no row wrap. Three exact BFS variants share that
representation; a measured dispatch picks per maze:

| Case | Search |
|---|---|
| cells <= 1200 | plain level BFS; walls pre-marked in the visited bytearray by one C-level `bytes.translate`, so the inner loop has a single visited test |
| open fraction >= 0.58 | bidirectional bitset BFS: one bit per cell in a Python int (mask built by `translate` + `int(..., 2)`), one level = four shifts; per-side level bitsets recover exact meeting distances; depth-sum stop |
| otherwise | bidirectional per-cell BFS over one signed distance array (`+(d+1)` from S, `-(d+1)` from E), expanding the smaller frontier, depth-sum stop |

Fallbacks keep every shape on its cheapest search: the bitset search
returns to the per-cell search if the depth-sum passes 320 (deep
shapes), and the per-cell bidirectional search aborts to plain BFS
when both frontiers stay at width <= 2 for 100 levels
(serpentine/spiral corridors, where the plain loop is cheaper per
cell). The depth-sum stop is the classic correct rule: once
`depth_f + depth_b + 1 >= best`, any unseen path must cross between
two unexpanded frontier cells and is therefore at least
`depth_f + 1 + depth_b` long, so it cannot beat `best`. Meetings are
checked on every expansion step onto a cell the other side reached
(node and edge meetings alike).

Parsing is one `bytes.split()` over the whole file; rows are joined
with C-level `bytes.join`. Output is built once and written once.
The solver is deterministic (no randomness, no dict ordering).

## Correctness evidence

Differential fuzzing against an independent oracle (plain deque BFS
over `(row, col)` pairs, written separately from the entry):

- 3,200 mazes, 0 mismatches across all three searches and the
  dispatch, each maze also solved twice for determinism.
- Strata: 13 hand traps (S next to E, E reachable only diagonally,
  S boxed in, 2x2, 2x120 and 120x2 corridors, wrap/row-join traps,
  the kit's edge examples), 532 open, 531 random-wall
  (densities 0-0.45), 531 serpentine, 531 perfect/braided,
  531 rooms-with-doors, 531 walled-pocket mazes; sizes 2x2 to
  120x120, including unreachable cases.
- Corpus answer hash (sha256 over the 3,200 oracle answers):
  `8be4d609a154c1123c10d9dbc647126576a51999831d57fa12168f0f5e2f51b1`,
  identical before and after the post-bench revision of `main.py`.
- Kit examples: `ex1-brief`, `ex2-edges`, `p1-practice` outputs
  byte-match the kit references; two runs byte-identical. CRLF input
  without a final newline also parses (the kit guarantees LF; the
  tokeniser is whitespace-based regardless).

## Bench evidence

In-process interleaved medians (9 rounds, parse included) over
hidden-test-shaped classes, on a heavily loaded shared VM
(load ~23 on 1.5 CPUs, so absolute ms are inflated; the paired
ratios are the evidence). "plain" is the kit-reference algorithm
(layer BFS over the padded flat grid).

| class | plain | bidir | bitset | dispatch | dispatch/plain |
|---|---|---|---|---|---|
| small64 | 6.5-13.8ms | 10.8-35.4ms | 6.3-9.4ms | 7.2-11.6ms | 0.84-1.11 |
| dense37 | 81-84ms | 82-83ms | 35-100ms | 30-61ms | 0.36-0.75 |
| open19 | 90-97ms | 88-115ms | 9-13ms | 8-46ms | 0.09-0.47 |
| pocket26 | 171-193ms | 1-9ms | 3-7ms | 2-25ms | 0.01-0.13 |
| serpentine39 | 81-114ms | 84-118ms | 147-247ms | 76-82ms | 0.67-1.01 |
| perfect31 | 74-117ms | 74-82ms | 221-246ms | 84-166ms | 1.13-1.42 |
| rooms29 | 17-27ms | 21-24ms | 31-41ms | 18-23ms | 0.65-1.35 |
| single120 | 1.7-2.5ms | 1.9-7.4ms | 3.7-20ms | 3.3-11ms | 1.94-4.50 |
| heavy250k | 42-268ms | 57-165ms | 22-50ms | 38-66ms | 0.25-0.91 |
| practice (kit) | 124-190ms | 84-194ms | 29-35ms | 71-78ms | 0.37-0.63 |
| **total** | **806-988ms** | **578-756ms** | **610-665ms** | **453-454ms** | **0.46-0.56** |

Ranges are two independent bench runs; the dispatch total was the
lowest in both. Cold fresh-process runs (startup included) under the
same load gave dispatch the lowest total as well (4.20 s vs plain
6.21 s summed medians over the 10 classes), with a null
`python -c pass` control at 275 ms median — i.e. the VM's load, not
the solver, dominated cold absolutes. On the kit's graders the
reference needed 0.09-0.21 s per hidden test against the 0.75 s cap;
this dispatch runs at roughly half the reference algorithm's CPU in
paired local measurement, so every class projects well under the
cap (target <= 50% of cap met by projection, to be confirmed by the
dev grade).

Known weak spots, accepted: perfect/braided mazes run at
1.1-1.4x plain (the bidirectional search still wins the class
against plain in one of two runs; absolute cost is small), and the
single 120x120 maze pays a few ms of bidirectional warm-up before
the corridor abort — immaterial against a 750 ms cap.

## Layout

- `main.py` — the entry (the only code the grader runs).
- `LICENSE` — MIT.

Built with the `fastest-python-solver` and
`generator-coverage-differential-fuzzing` skills: trap-map first,
oracle-proven equivalence before any timing was trusted, paired
A/A-noise-aware benching, dispatch chosen by measurement.
