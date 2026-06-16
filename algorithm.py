"""
Two closed king tours from a common non-corner start cell that together
cover an m x n grid, sharing only the start cell. Pure constructive logic.

Public API:
    build_routes(m, n, sr, sc) -> (routeA, routeB)
        routes are lists of (row, col), 1-indexed, each starting at (sr, sc);
        each route is a closed cycle (last cell is king-adjacent to the first).
Raises ValueError for invalid input (corner start, bad sizes).
"""

# ----------------------------------------------------------------------
# basic helpers
# ----------------------------------------------------------------------

def _adjacent(a, b):
    return a != b and max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1


def _rotate(cycle, start):
    i = cycle.index(start)
    return cycle[i:] + cycle[:i]


def _transpose(cells):
    return [(c, r) for r, c in cells]


# ----------------------------------------------------------------------
# Hamiltonian king cycle on an m x n rectangle (m, n >= 2).
# Guarantee: ALL vertical edges of column 1, i.e. (i,1)-(i+1,1), belong
# to the cycle ("straight column").
# ----------------------------------------------------------------------

def _base_cycle(m, n):
    assert m >= 2 and n >= 2
    p = []                                   # path over cols 2..n, (1,2)->(m,2)
    if n == 2:
        p = [(r, 2) for r in range(1, m + 1)]
    elif m % 2 == 0:                         # plain boustrophedon
        for r in range(1, m + 1):
            cols = range(2, n + 1) if r % 2 == 1 else range(n, 1, -1)
            p.extend((r, c) for c in cols)
    else:                                    # odd m: zig-zag in last two rows
        for r in range(1, m - 1):
            cols = range(2, n + 1) if r % 2 == 1 else range(n, 1, -1)
            p.extend((r, c) for c in cols)
        for c in range(n, 1, -1):            # (m-1,c),(m,c),(m-1,c-1)... diag
            p.append((m - 1, c))
            p.append((m, c))
    return [(1, 1)] + p + [(r, 1) for r in range(m, 1, -1)]


def _rect_cycle(m, c1, c2, straight):
    """Cycle on rows 1..m, cols c1..c2; 'straight' in {'left','right'}."""
    w = c2 - c1 + 1
    cyc = _base_cycle(m, w)
    if straight == 'right':
        cyc = [(r, w + 1 - c) for r, c in cyc]
    return [(r, c + c1 - 1) for r, c in cyc]


# ----------------------------------------------------------------------
# rectangle + one bump cell
# ----------------------------------------------------------------------

def _insert_bump(cycle, u, v, bump):
    L = len(cycle)
    for i in range(L):
        if {cycle[i], cycle[(i + 1) % L]} == {u, v}:
            return cycle[:i + 1] + [bump] + cycle[i + 1:]
    raise RuntimeError("splice edge not found")


def _rect_plus_bump(m, c1, c2, br, bc):
    """Cycle on (rows 1..m x cols c1..c2) + bump (br,bc), bc == c1-1 or c2+1."""
    w = c2 - c1 + 1
    if w == 1:                               # degenerate strip cases
        c = c1
        if m == 2:
            return [(1, c), (2, c), (br, bc)]
        if m == 3 and br == 2:
            return [(1, c), (2, c), (3, c), (br, bc)]
        raise RuntimeError("infeasible strip")
    side = 'right' if bc == c2 + 1 else 'left'
    adj = c2 if side == 'right' else c1
    cyc = _rect_cycle(m, c1, c2, side)
    r1, r2 = (br, br + 1) if br < m else (br - 1, br)
    return _insert_bump(cyc, (r1, adj), (r2, adj), (br, bc))


# ----------------------------------------------------------------------
# vertical split through column sc (2 <= sc <= n-1)
# ----------------------------------------------------------------------

def _solve_vertical(m, n, sr, sc):
    Lw, Rw = sc - 1, n - sc
    if Lw >= 2:
        A = _rect_plus_bump(m, 1, sc - 1, sr, sc)       # left rect + start
        B = _rect_cycle(m, sc, n, 'left')               # right rect
    elif Rw >= 2:
        A = _rect_cycle(m, 1, sc, 'left')               # left rect
        B = _rect_plus_bump(m, sc + 1, n, sr, sc)       # right rect + start
    else:   # n == 3, sc == 2, and m == 2 or (m == 3 and sr == 2)
        A = _rect_plus_bump(m, 1, 1, sr, sc)            # column + start
        B = _rect_cycle(m, 2, 3, 'left')
    s = (sr, sc)
    return _rotate(A, s), _rotate(B, s)


# ----------------------------------------------------------------------
# special case:  m x 3 grid, start (1,2), m >= 3
# ----------------------------------------------------------------------

def _cut(cycle, a, b):
    """Return Hamiltonian path a..b where a,b are cycle-neighbours."""
    cyc = _rotate(cycle, a)
    if cyc[-1] == b:
        return cyc
    if cyc[1] == b:
        return [cyc[0]] + cyc[:0:-1]
    raise RuntimeError("a and b are not neighbours")


def _special_top(m):
    A = [(1, 2), (1, 1), (2, 1)]                        # small triangle
    if m == 3:
        B = [(1, 2), (1, 3), (2, 3), (3, 3), (3, 2), (3, 1), (2, 2)]
    else:
        R = _base_cycle(3, m - 2)                       # 3 x (m-2)
        R = _transpose(R)                               # (m-2) x 3, straight row 1
        R = [(r + 2, c) for r, c in R]                  # rows 3..m
        path = _cut(R, (3, 3), (3, 2))
        # 2x2 block (rows 1-2, cols 2-3) merged with R by edge exchange
        B = [(1, 2), (1, 3), (2, 3)] + path + [(2, 2)]
    return A, B


# ----------------------------------------------------------------------
# public entry point
# ----------------------------------------------------------------------

def build_routes(m, n, sr, sc):
    if m < 2 or n < 2:
        raise ValueError("Grid must be at least 2 x 2.")
    if not (1 <= sr <= m and 1 <= sc <= n):
        raise ValueError("Start cell is outside the grid.")
    if sr in (1, m) and sc in (1, n):
        raise ValueError("Start cell must not be a corner of the grid.")

    v_ok = 2 <= sc <= n - 1 and (sc >= 3 or sc <= n - 2
                                 or m == 2 or (m == 3 and sr == 2))
    h_ok = 2 <= sr <= m - 1 and (sr >= 3 or sr <= m - 2
                                 or n == 2 or (n == 3 and sc == 2))
    if v_ok:
        return _solve_vertical(m, n, sr, sc)
    if h_ok:
        A, B = _solve_vertical(n, m, sc, sr)
        return _transpose(A), _transpose(B)

    if n == 3 and sc == 2:                  # sr in {1, m}, m >= 3
        A, B = _special_top(m)
        if sr == m:                         # flip vertically
            A = [(m + 1 - r, c) for r, c in A]
            B = [(m + 1 - r, c) for r, c in B]
        return A, B
    if m == 3 and sr == 2:                  # transposed special case
        A, B = build_routes(n, m, sc, sr)
        return _transpose(A), _transpose(B)

    raise RuntimeError("unreachable")       # covered by the case analysis


# ----------------------------------------------------------------------
# validation + exhaustive self-test
# ----------------------------------------------------------------------

def validate(m, n, sr, sc):
    A, B = build_routes(m, n, sr, sc)
    for cyc in (A, B):
        assert cyc[0] == (sr, sc), "route must start at the start cell"
        assert len(set(cyc)) == len(cyc), "cell repeated inside a route"
        assert len(cyc) >= 3, "degenerate cycle"
        for p, q in zip(cyc, cyc[1:] + cyc[:1]):
            assert _adjacent(p, q), f"illegal move {p}->{q}"
    assert set(A) & set(B) == {(sr, sc)}, "routes overlap outside start"
    assert set(A) | set(B) == {(r, c) for r in range(1, m + 1)
                               for c in range(1, n + 1)}, "not full coverage"
    return A, B


if __name__ == "__main__":
    tested = 0
    for m in range(2, 13):
        for n in range(2, 13):
            for sr in range(1, m + 1):
                for sc in range(1, n + 1):
                    if sr in (1, m) and sc in (1, n):
                        continue
                    validate(m, n, sr, sc)
                    tested += 1
    print(f"OK: {tested} configurations verified.")