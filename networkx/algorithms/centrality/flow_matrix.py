# Helpers for current-flow betweenness and current-flow closeness
# Lazy computations for inverse Laplacian and flow-matrix rows.
import networkx as nx


@nx._dispatchable(edge_attrs="weight")
def flow_matrix_row(G, weight=None, dtype=float, solver="lu"):
    # Generate a row of the current-flow matrix
    pass


# Class to compute the inverse laplacian only for specified rows
# Allows computation of the current-flow matrix without storing entire
# inverse laplacian matrix
class InverseLaplacian:
    def __init__(self, L, width=None, dtype=None):
        global np
        import numpy as np

        (n, n) = L.shape
        self.dtype = dtype
        self.n = n
        if width is None:
            self.w = self.width(L)
        else:
            self.w = width
        self.C = np.zeros((self.w, n), dtype=dtype)
        self.L1 = L[1:, 1:]
        self.init_solver(L)

    def init_solver(self, L):
        pass

    def solve(self, r):
        raise nx.NetworkXError("Implement solver")

    def solve_inverse(self, r):
        raise nx.NetworkXError("Implement solver")

    def get_rows(self, r1, r2):
        pass

    def get_row(self, r):
        pass

    def width(self, L):
        pass


class FullInverseLaplacian(InverseLaplacian):
    def init_solver(self, L):
        pass

    def solve(self, rhs):
        pass

    def solve_inverse(self, r):
        pass


class SuperLUInverseLaplacian(InverseLaplacian):
    def init_solver(self, L):
        pass

    def solve_inverse(self, r):
        pass

    def solve(self, rhs):
        pass


class CGInverseLaplacian(InverseLaplacian):
    def init_solver(self, L):
        pass

    def solve(self, rhs):
        pass

    def solve_inverse(self, r):
        pass
