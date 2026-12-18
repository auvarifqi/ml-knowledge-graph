"""One named snapshot per project. Both stores have load() and save(graph)."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from research_graph.models import Graph, check_id


class LocalStore:
    def __init__(self, name, root=Path(".research-graph")):
        self.path = root / (check_id(name) + ".json")

    def load(self):
        import networkx as nx

        if not self.path.exists():
            return Graph()
        data = json.loads(self.path.read_text())
        network = nx.node_link_graph(data["network"], edges="edges")
        return Graph.load({"version": data["version"],
                           "nodes": [d["record"] for _, d in network.nodes(data=True)],
                           "edges": [
                               (a, rel, b) for a, b, rel in network.edges(keys=True)
                           ]})

    def save(self, graph):
        import networkx as nx

        graph.validate()
        network = nx.MultiDiGraph()
        for key, node in graph.nodes.items():
            network.add_node(key, record=node)
        for a, rel, b in sorted(graph.edges):
            network.add_edge(a, b, key=rel)
        data = {"version": graph.schema["version"],
                "network": nx.node_link_data(network, edges="edges")}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", dir=self.path.parent, delete=False) as file:
            json.dump(data, file, indent=2)
        os.replace(file.name, self.path)


class Neo4jStore:
    def __init__(self, name):
        self.name = check_id(name)

    def _driver(self):
        from neo4j import GraphDatabase

        password = os.getenv("NEO4J_PASSWORD")
        if not password:
            raise ValueError("Set NEO4J_PASSWORD")
        return GraphDatabase.driver(os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                                    auth=(os.getenv("NEO4J_USER", "neo4j"), password))

    def load(self):
        with self._driver() as driver, driver.session() as session:
            return session.execute_read(self._read)

    def _read(self, tx):
        records = list(tx.run("MATCH (n:ResearchRecord {graph:$g}) RETURN n", g=self.name))
        if not records:
            return Graph()
        edges = tx.run("""MATCH (a:ResearchRecord {graph:$g})-[r]->(b:ResearchRecord {graph:$g})
                          RETURN a.id, type(r), b.id""", g=self.name)
        return Graph.load({"version": records[0]["n"]["version"],
                           "nodes": [json.loads(row["n"]["payload"]) for row in records],
                           "edges": [tuple(row.values()) for row in edges]})

    def save(self, graph):
        graph.validate()
        with self._driver() as driver, driver.session() as session:
            session.execute_write(self._write, graph)

    def _write(self, tx, graph):
        # Replace only this kit's named snapshot. Never detach unrelated edges.
        tx.run("""MATCH (a:ResearchRecord {graph:$g})-[r]->(b:ResearchRecord {graph:$g})
                  DELETE r""", g=self.name).consume()
        tx.run("MATCH (n:ResearchRecord {graph:$g}) DELETE n", g=self.name).consume()
        tx.run("""UNWIND $rows AS row CREATE (n:ResearchRecord {graph:$g, version:$v})
                  SET n += row""", g=self.name, v=graph.schema["version"],
               rows=[dict(id=k, entity=n["type"], label=n["label"], payload=json.dumps(n))
                     for k, n in graph.nodes.items()]).consume()
        # Relationship names come exclusively from the checked ontology.
        for rel in graph.schema["relationships"]:
            pairs = [[a, b] for a, r, b in graph.edges if r == rel]
            if pairs:
                tx.run("""UNWIND $pairs AS pair
                          MATCH (a:ResearchRecord {graph:$g}), (b:ResearchRecord {graph:$g})
                          WHERE a.id = pair[0] AND b.id = pair[1]
                          CREATE (a)-[:""" + rel + "]->(b)", g=self.name, pairs=pairs).consume()
