import networkx as nx


class GeneratedGraph:
    """Орграф генерации и его изображение PNG"""

    def __init__(self, graph: nx.DiGraph, image: bytes) -> None:
        """Сохраняет орграф и байты изображения"""
        self.graph = graph
        self.image = image
