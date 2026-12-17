"""Fastest maze shortest-path solver (Python 3.13, stdlib only).

Input : one file in /input/<id>.in holding 1+ mazes separated by a blank
        line.  Each maze is R rows x C chars from '#', '.', 'S', 'E'.
Output: /output/<id>.out with one integer per maze: the shortest-path
        length in moves (4-directional) from S to E, or -1 if unreachable.

Strategy (chosen per maze from cheap C-speed statistics: wall density,
Manhattan distance, size -- the three regimes behave very differently):

* No walls at all        -> the answer is the Manhattan distance.
* Low wall density and a diameter that is not huge compared with the
  area -> bitset BFS.  The whole grid becomes one Python big int (one
  bit per cell); expanding a BFS level is four shifts + OR/AND on that
  int, i.e. C-speed work per level instead of per cell.  This wins on
  open grids and random-wall mazes, where the diameter is ~O(sqrt(N)).
  A step cap aborts to the cell BFS if the maze turns out to have a
  long forced detour, and a limited pre-expansion from E first checks
  that E is not sealed in a small pocket (which bitset BFS would only
  discover after exploring the whole S component).
* Everything else (perfect/looped mazes, serpentine corridors, dense
  walls) -> cell BFS on a list-of-ints grid (list indexing beats
  bytearray here), with the grid padded by a wall row top and bottom so
  the newline byte acts as the left/right wall and no bounds checks are
  needed.  We first expand a few thousand cells from E: if that
  component dies out the answer is -1, if its frontier stays tiny the
  maze is corridor-like and plain one-directional BFS is fastest, and
  otherwise bidirectional BFS (always expanding the smaller frontier)
  explores far fewer cells.  Bidirectional contact needs no distance
  array: the first time an expanding frontier touches a cell claimed
  by the other side, that cell is necessarily still on the other
  frontier (had it already been expanded, the contact would have been
  seen then), so the answer is exactly da + db + 1.
"""

import os
import sys

# Cell encoding for the list/bytearray grid: open=0, A-visited=1,
# wall/newline=2, S=3 (overwritten), E=0 (tracked by position), B-visited=4.
_TRANS = bytes.maketrans(b".#SE\n", b"\x00\x02\x03\x00\x02")
# Bitset encoding: open/S/E -> '1', wall/newline -> '0' for int(..., 2).
_BITTRANS = bytes.maketrans(b".SE#\n", b"11100")


def _padded_grid(chunk, stride):
    """Translated bytearray with a wall row above and below the maze.

    Neighbours of a cell p are p-1, p+1, p-stride, p+stride; the newline
    at each row end (encoded as wall) blocks left/right wrap-around and
    the padded rows block top/bottom, so no bounds checks are needed.
    Cell positions from the raw chunk shift by +stride.
    """
    wall = b"#" * (stride - 1) + b"\n"
    return bytearray((wall + chunk + b"\n" + wall).translate(_TRANS))


def _pocket_precheck(chunk, stride, s, e, limit):
    """Expand from E for at most `limit` cells.

    Returns -1 if E's component is exhausted (unreachable), the exact
    distance if S is reached, or None if the component is bigger than
    the limit (no conclusion).
    """
    g = _padded_grid(chunk, stride)
    s += stride
    e += stride
    g[s] = 0
    g[e] = 1
    frontier = [e]
    dist = 0
    seen = 1
    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for p in frontier:
            n = p - 1
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 1
                append(n)
            n = p + 1
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 1
                append(n)
            n = p - stride
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 1
                append(n)
            n = p + stride
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 1
                append(n)
        seen += len(nxt)
        frontier = nxt
        if seen > limit:
            # A frontier that is already shrinking is likely the tail of
            # a sealed pocket; keep going a while to confirm -1 cheaply
            # instead of paying for a full search of the S component.
            if len(frontier) > 40 or seen > 3 * limit:
                return None
    return -1


def _bitset_bfs(chunk, stride, s, e, dm, cap):
    """BFS where each level is a big-int bitmask dilation.

    Returns the distance, -1 if unreachable, or None if `cap` levels
    were exceeded (caller falls back to cell BFS).
    """
    avail = int(chunk.translate(_BITTRANS)[::-1], 2)
    frontier = 1 << s
    target = 1 << e
    avail ^= frontier
    dist = 0
    while frontier:
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << stride)
            | (frontier >> stride)
        ) & avail
        avail ^= frontier
        dist += 1
        # The target cannot be reached before the Manhattan distance.
        if dist >= dm and frontier & target:
            return dist
        if dist > cap:
            return None
    return -1


def _cell_bfs(chunk, stride, s, e, limit, force_uni=False):
    """Adaptive one-/bidirectional BFS on a list-of-ints grid."""
    g = _padded_grid(chunk, stride)
    s += stride
    e += stride
    g[s] = 1
    g[e] = 4

    # Phase 1: expand from E a little (bytearray is fine for this and
    # avoids the list conversion when E sits in a small pocket).
    fb = [e]
    db = 0
    seen = 1
    b_cells = [e]
    while seen <= limit:
        nxt = []
        append = nxt.append
        for p in fb:
            n = p - 1
            v = g[n]
            if not v:
                g[n] = 4
                append(n)
            elif v == 1:
                return db + 1
            n = p + 1
            v = g[n]
            if not v:
                g[n] = 4
                append(n)
            elif v == 1:
                return db + 1
            n = p - stride
            v = g[n]
            if not v:
                g[n] = 4
                append(n)
            elif v == 1:
                return db + 1
            n = p + stride
            v = g[n]
            if not v:
                g[n] = 4
                append(n)
            elif v == 1:
                return db + 1
        db += 1
        fb = nxt
        seen += len(fb)
        b_cells.extend(fb)
        if not fb:
            return -1

    # Phase 2: list grid for the main search (measurably faster indexing).
    g = list(g)
    if force_uni or len(fb) <= 6:
        # Corridor-like maze: bidirectional overhead is not repaid.
        # Clear the E-side marks and run plain BFS from S.
        for cell in b_cells:
            g[cell] = 0
        g[e] = 0
        frontier = [s]
        dist = 0
        while frontier:
            dist += 1
            nxt = []
            append = nxt.append
            for p in frontier:
                n = p - 1
                if not g[n]:
                    if n == e:
                        return dist
                    g[n] = 1
                    append(n)
                n = p + 1
                if not g[n]:
                    if n == e:
                        return dist
                    g[n] = 1
                    append(n)
                n = p - stride
                if not g[n]:
                    if n == e:
                        return dist
                    g[n] = 1
                    append(n)
                n = p + stride
                if not g[n]:
                    if n == e:
                        return dist
                    g[n] = 1
                    append(n)
            frontier = nxt
        return -1

    # Bidirectional BFS, always expanding the smaller frontier.
    fa = [s]
    da = 0
    while True:
        if len(fa) <= len(fb):
            nxt = []
            append = nxt.append
            for p in fa:
                n = p - 1
                v = g[n]
                if not v:
                    g[n] = 1
                    append(n)
                elif v == 4:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if not v:
                    g[n] = 1
                    append(n)
                elif v == 4:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if not v:
                    g[n] = 1
                    append(n)
                elif v == 4:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if not v:
                    g[n] = 1
                    append(n)
                elif v == 4:
                    return da + db + 1
            da += 1
            fa = nxt
            if not fa:
                return -1
        else:
            nxt = []
            append = nxt.append
            for p in fb:
                n = p - 1
                v = g[n]
                if not v:
                    g[n] = 4
                    append(n)
                elif v == 1:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if not v:
                    g[n] = 4
                    append(n)
                elif v == 1:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if not v:
                    g[n] = 4
                    append(n)
                elif v == 1:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if not v:
                    g[n] = 4
                    append(n)
                elif v == 1:
                    return da + db + 1
            db += 1
            fb = nxt
            if not fb:
                return -1


def solve(chunk):
    """Shortest S->E path length for one maze (bytes, no trailing newline)."""
    nl = chunk.find(b"\n")
    cols = nl if nl >= 0 else len(chunk)
    stride = cols + 1
    s = chunk.find(b"S")
    e = chunk.find(b"E")
    sr, sc = divmod(s, stride)
    er, ec = divmod(e, stride)
    dm = abs(sr - er) + abs(sc - ec)
    walls = chunk.count(b"#")
    if walls == 0:
        return dm
    n = len(chunk)
    density = walls / n
    if density <= 0.30 and dm >= 40 and dm * dm <= 7 * n:
        # Pillar-lattice mazes (isolated single walls: almost no '##'
        # pairs) have a Manhattan-length answer but a huge frontier;
        # plain cell BFS beats both bitset and bidirectional there.
        if (
            density >= 0.08
            and dm * dm > 2.5 * n
            and chunk.count(b"##") * 50 < walls
        ):
            return _cell_bfs(chunk, stride, s, e, 1500, force_uni=True)
        # Open / random-wall regime: bitset BFS, guarded by a pocket
        # precheck and a step cap (long detours fall back to cell BFS).
        limit = min(6000, max(500, n // 15))
        pre = _pocket_precheck(chunk, stride, s, e, limit)
        if pre is not None:
            return pre
        ans = _bitset_bfs(chunk, stride, s, e, dm, int(dm * 1.8) + 50)
        if ans is not None:
            return ans
    limit = min(1500, max(300, n // 20))
    return _cell_bfs(chunk, stride, s, e, limit)


def main(argv):
    in_dir = argv[1] if len(argv) > 2 else "/input"
    out_dir = argv[2] if len(argv) > 2 else "/output"
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read().strip()
        answers = [str(solve(chunk)) for chunk in data.split(b"\n\n") if chunk]
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        with open(os.path.join(out_dir, out_name), "w") as fh:
            fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main(sys.argv)
