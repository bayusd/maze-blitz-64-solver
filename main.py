"""64-Maze Blitz: fastest exact shortest-path solver (Python 3.13, stdlib only).

Reads the single batch file in /input, writes one answer per maze to
/output/<id>.out: the fewest 4-directional steps from 'S' to 'E', or -1.

Method (bench-chosen dispatch over a wall-padded flat grid):
  * small mazes        -> plain level BFS (walls pre-marked in the
                          visited bytearray by a C-level translate)
  * open mazes         -> bidirectional bitset BFS (one bit per cell,
                          level bitsets kept for exact meeting distances,
                          depth-sum stop; falls back to per-cell
                          bidirectional BFS if the search runs deep)
  * corridor/dense     -> bidirectional per-cell BFS (single signed
                          distance array) expanding the smaller frontier,
                          depth-sum stop; aborts to plain BFS when both
                          frontiers stay corridor-thin, where the plain
                          search's cheaper per-cell loop wins

All three searches are exact BFS variants; equivalence with a plain
deque-BFS oracle is proven by differential fuzzing (see README).
"""

import os
import sys

WALL = 35  # ord('#')

# Dispatch thresholds (measured; see README bench table).
SMALL_CELLS = 1200       # at or below: plain BFS wins on overhead
BITSET_MIN_OPEN = 0.58   # open-cell fraction at or above: bitset BFS
BITSET_DEPTH_CAP = 320   # depth-sum beyond this: fall back to per-cell
CORRIDOR_LEVELS = 100    # bidir levels before the corridor abort may fire
CORRIDOR_WIDTH = 2       # frontier width at or below: corridor-thin

# Byte-translate tables (C-level): wall -> 1 else 0 (visited pre-mark),
# and wall -> '0' else '1' (bitset mask construction).
_MARK_TABLE = bytes(1 if i == WALL else 0 for i in range(256))
_BIT_TABLE = bytes(48 if i == WALL else 49 for i in range(256))


def plain_bfs(grid, width, start, goal):
    """Level-order BFS on the padded grid; returns steps or -1.

    Walls are pre-marked in the visited bytearray with one C-level
    translate, so the inner loop needs a single visited test per
    neighbour and no wall test.
    """
    visited = bytearray(grid.translate(_MARK_TABLE))
    visited[start] = 1
    frontier = [start]
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        append = nxt.append
        for p in frontier:
            q = p - 1
            if not visited[q]:
                if q == goal:
                    return depth
                visited[q] = 1
                append(q)
            q = p + 1
            if not visited[q]:
                if q == goal:
                    return depth
                visited[q] = 1
                append(q)
            q = p - width
            if not visited[q]:
                if q == goal:
                    return depth
                visited[q] = 1
                append(q)
            q = p + width
            if not visited[q]:
                if q == goal:
                    return depth
                visited[q] = 1
                append(q)
        frontier = nxt
    return -1


def bidir_bfs(grid, width, start, goal):
    """Bidirectional BFS expanding the smaller frontier, depth-sum stop.

    One signed distance array: 0 = unreached (or wall), +(d+1) = reached
    from S at distance d, -(d+1) = reached from E at distance d. A
    meeting is recorded whenever an expansion steps onto a cell the
    other side has reached. The search stops once
    depth_f + depth_b + 1 >= best: any path not yet seen must cross
    between two unexpanded frontier cells, so its length is at least
    depth_f + 1 + depth_b and cannot beat best.

    Returns None when both frontiers stay corridor-thin for
    CORRIDOR_LEVELS levels (serpentine/spiral shapes): there the plain
    search visits the same cells with a cheaper loop, so the caller
    restarts with plain_bfs.
    """
    dist = [0] * len(grid)
    dist[start] = 1
    dist[goal] = -1
    front_f = [start]
    front_b = [goal]
    depth_f = 0
    depth_b = 0
    best = -1
    widest = 1
    wall = WALL
    while front_f and front_b:
        if best >= 0 and depth_f + depth_b + 1 >= best:
            break
        if (
            depth_f + depth_b >= CORRIDOR_LEVELS
            and widest <= CORRIDOR_WIDTH
            and best < 0
        ):
            return None
        if len(front_f) <= len(front_b):
            depth_f += 1
            d = depth_f
            nxt = []
            append = nxt.append
            for p in front_f:
                q = p - 1
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = d + 1
                        append(q)
                elif v < 0:
                    cand = d - v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p + 1
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = d + 1
                        append(q)
                elif v < 0:
                    cand = d - v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p - width
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = d + 1
                        append(q)
                elif v < 0:
                    cand = d - v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p + width
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = d + 1
                        append(q)
                elif v < 0:
                    cand = d - v - 1
                    if best < 0 or cand < best:
                        best = cand
            front_f = nxt
            if len(nxt) > widest:
                widest = len(nxt)
        else:
            depth_b += 1
            d = depth_b
            nxt = []
            append = nxt.append
            for p in front_b:
                q = p - 1
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = -(d + 1)
                        append(q)
                elif v > 0:
                    cand = d + v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p + 1
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = -(d + 1)
                        append(q)
                elif v > 0:
                    cand = d + v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p - width
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = -(d + 1)
                        append(q)
                elif v > 0:
                    cand = d + v - 1
                    if best < 0 or cand < best:
                        best = cand
                q = p + width
                v = dist[q]
                if v == 0:
                    if grid[q] != wall:
                        dist[q] = -(d + 1)
                        append(q)
                elif v > 0:
                    cand = d + v - 1
                    if best < 0 or cand < best:
                        best = cand
            front_b = nxt
            if len(nxt) > widest:
                widest = len(nxt)
    return best


def _meeting_depth(levels, hit):
    """Smallest level index whose bitset intersects hit (hit is nonzero)."""
    for i, lv in enumerate(levels):
        if lv & hit:
            return i
    return -1  # unreachable: hit is a subset of the levels' union


def bitset_bidir(grid, width, start, goal):
    """Bidirectional BFS over Python-int bitsets (one bit per cell).

    The padded grid becomes an integer mask with bit p set iff cell p
    is open: a C-level translate maps '#' to '0' and every other byte
    to '1', and int(..., 2) over the reversed digit string puts cell p
    at bit p. One BFS level is four shifts (1 bit horizontally, width
    bits vertically) masked by open cells and unvisited cells; the
    wall padding absorbs every edge shift, so nothing wraps.
    Per-side level bitsets are kept so a meeting cell's exact distance
    on the other side is recoverable; the depth-sum stop matches
    bidir_bfs. Returns None if the depth-sum passes BITSET_DEPTH_CAP
    (deep shapes belong to the per-cell search).
    """
    open_mask = int(grid.translate(_BIT_TABLE)[::-1], 2)
    bit_f = 1 << start
    bit_b = 1 << goal
    vis_f = bit_f
    vis_b = bit_b
    front_f = bit_f
    front_b = bit_b
    levels_f = [bit_f]
    levels_b = [bit_b]
    depth_f = 0
    depth_b = 0
    best = -1
    while front_f and front_b:
        if best >= 0 and depth_f + depth_b + 1 >= best:
            break
        if depth_f + depth_b > BITSET_DEPTH_CAP:
            return None
        if front_f.bit_count() <= front_b.bit_count():
            depth_f += 1
            new_f = (
                (front_f << 1)
                | (front_f >> 1)
                | (front_f << width)
                | (front_f >> width)
            ) & open_mask & ~vis_f
            hit = new_f & vis_b
            if hit:
                cand = depth_f + _meeting_depth(levels_b, hit)
                if best < 0 or cand < best:
                    best = cand
            vis_f |= new_f
            levels_f.append(new_f)
            front_f = new_f
        else:
            depth_b += 1
            new_b = (
                (front_b << 1)
                | (front_b >> 1)
                | (front_b << width)
                | (front_b >> width)
            ) & open_mask & ~vis_b
            hit = new_b & vis_f
            if hit:
                cand = depth_b + _meeting_depth(levels_f, hit)
                if best < 0 or cand < best:
                    best = cand
            vis_b |= new_b
            levels_b.append(new_b)
            front_b = new_b
    return best


def solve_one(rows_count, cols_count, rows):
    """Solve one maze given as a list of row byte-strings.

    The kit guarantees exactly R rows of exactly C characters; the
    padding below only hardens the solver against a short or missing
    row token (treated as wall) without changing any valid input's
    answer.
    """
    if len(rows) < rows_count:
        rows = list(rows) + [b"#" * cols_count] * (rows_count - len(rows))
    else:
        rows = [
            row[:cols_count]
            if len(row) >= cols_count
            else row + b"#" * (cols_count - len(row))
            for row in rows[:rows_count]
        ]
    width = cols_count + 2
    wall_row = b"#" * width
    grid = wall_row + b"#" + b"##".join(rows) + b"#" + wall_row
    start = grid.find(83)  # 'S'
    goal = grid.find(69)   # 'E'
    cells = rows_count * cols_count
    if cells <= SMALL_CELLS:
        return plain_bfs(grid, width, start, goal)
    walls = grid.count(WALL) - 2 * width - 2 * rows_count
    open_fraction = 1.0 - walls / cells
    if open_fraction >= BITSET_MIN_OPEN:
        answer = bitset_bidir(grid, width, start, goal)
        if answer is not None:
            return answer
    answer = bidir_bfs(grid, width, start, goal)
    if answer is None:  # corridor-thin: plain search is cheaper there
        return plain_bfs(grid, width, start, goal)
    return answer


def solve(data):
    """Solve a whole batch; returns the output bytes (T lines)."""
    tokens = data.split()
    if not tokens:
        return b""
    total = int(tokens[0])
    idx = 1
    answers = []
    append = answers.append
    for _ in range(total):
        rows_count = int(tokens[idx])
        cols_count = int(tokens[idx + 1])
        idx += 2
        rows = tokens[idx:idx + rows_count]
        idx += rows_count
        append(solve_one(rows_count, cols_count, rows))
    return ("\n".join(map(str, answers)) + "\n").encode()


def main():
    if os.path.isdir("/input"):
        names = os.listdir("/input")
        name = names[0]
        in_path = os.path.join("/input", name)
        out_id = name[:-3] if name.endswith(".in") else name
        out_path = os.path.join("/output", out_id + ".out")
    elif len(sys.argv) >= 3:
        in_path = sys.argv[1]
        out_path = sys.argv[2]
    else:
        return
    with open(in_path, "rb") as fh:
        data = fh.read()
    result = solve(data)
    with open(out_path, "wb") as fh:
        fh.write(result)
    os.chmod(out_path, 0o644)


if __name__ == "__main__":
    main()
