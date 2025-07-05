# src/core/network.py


import networkx as nx

from src.config import settings

class Network:
    def __init__(self):
        self.graph = nx.Graph()
        self.graph.add_nodes_from(settings.NODES)
        self.graph.add_edges_from(settings.LINKS)
        self.unique_links = {tuple(sorted(edge)) for edge in self.graph.edges()}

    # def compute_k_paths(self, src, dst, k):
    #     try:
    #         k_paths = list(nx.shortest_simple_paths(self.graph, source=src, target=dst))
    #         paths = []
    #         for path_nodes in k_paths[:k]:  # take top-k only
    #             path_edges = [tuple(sorted((path_nodes[i], path_nodes[i+1]))) for i in range(len(path_nodes)-1)]
    #             paths.append(path_edges)
    #         return paths
            
    #     except nx.NetworkXNoPath:
    #        return []

    def compute_k_paths(self, src, dst, k):
        """
        Compute up to k shortest simple paths from src to dst.
        Each path is a list of edges, where each edge is represented as a sorted tuple (min(u,v), max(u,v)).
        """
        try:
            k_paths = list(nx.shortest_simple_paths(self.graph, source=src, target=dst))
            paths = []
            for path_nodes in k_paths[:k]:
                path_edges = []
                for i in range(len(path_nodes) - 1):
                    u, v = path_nodes[i], path_nodes[i + 1]
                    link = (min(u, v), max(u, v))
                    path_edges.append(link)
                paths.append(path_edges)
            return paths
        except nx.NetworkXNoPath:
            return []