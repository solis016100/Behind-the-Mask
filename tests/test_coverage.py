import json
from pathlib import Path
import unittest

from btm.engine import Engine


ROOT = Path(__file__).resolve().parents[1]
KB = json.loads((ROOT / "data" / "knowledge.json").read_text(encoding="utf-8"))


class DiagramCoverageTests(unittest.TestCase):
    def test_every_diagram_node_is_present_unique_and_queryable(self):
        nodes = KB["diagram"]["nodes"]
        engine = Engine()
        self.assertEqual(68, len(nodes))
        self.assertEqual(68, len({n["id"] for n in nodes}))
        for node in nodes:  # 68 per-node subtests
            with self.subTest(node=node["id"]):
                self.assertTrue(node["raw_label"].strip())
                self.assertTrue(node["label"].strip())
                self.assertEqual("diagram", node["fact_layer"])
                self.assertIsNotNone(node["geometry"])
                matches = {candidate[0] for candidate in engine._entity_candidates(node["label"])}
                self.assertIn(node["id"], matches)

    def test_every_diagram_edge_is_present_unique_and_resolved(self):
        nodes = {n["id"] for n in KB["diagram"]["nodes"]}
        edges = KB["diagram"]["edges"]
        engine = Engine()
        self.assertEqual(68, len(edges))
        self.assertEqual(68, len({e["id"] for e in edges}))
        for edge in edges:  # 68 per-edge subtests
            with self.subTest(edge=edge["id"]):
                self.assertIn(edge["source"], nodes)
                self.assertIn(edge["target"], nodes)
                self.assertTrue(edge["predicate"])
                self.assertEqual("diagram", edge["fact_layer"])
                view = engine._fact_view(edge)
                self.assertEqual(edge["id"], view["id"])
                self.assertEqual("diagram", view["layer"])
                self.assertTrue(view["subject"] and view["object"])

    def test_only_three_geometry_resolutions_and_each_is_documented(self):
        resolved = [e for e in KB["diagram"]["edges"] if e["endpoint_origin"] == "geometry_resolved"]
        self.assertEqual(3, len(resolved))
        for edge in resolved:
            self.assertGreaterEqual(edge["uncertainty"]["confidence"], 0.9)
            self.assertIn("bounds", edge["uncertainty"]["evidence"])

    def test_source_typos_preserved_but_normalized(self):
        pairs = {(n["raw_label"], n["label"]) for n in KB["diagram"]["nodes"]}
        self.assertIn(("Operatic SInginging", "Operatic Singing"), pairs)
        self.assertIn(("Bowed String Intrument", "Bowed String Instrument"), pairs)
        self.assertIn(("SIchuan Opera", "Sichuan Opera"), pairs)

    def test_supplementary_layer_never_masquerades_as_diagram(self):
        sources = {source["id"] for source in KB["supplementary"]["sources"]}
        for fact in KB["supplementary"]["facts"]:
            self.assertEqual("supplementary", fact["fact_layer"])
            self.assertIn(fact["source_ref"], sources)


if __name__ == "__main__":
    unittest.main()

