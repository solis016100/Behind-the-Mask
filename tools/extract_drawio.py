"""Reproducibly extract the authoritative diagrams.net knowledge graph.

Usage: python tools/extract_drawio.py source/AI-assignment.drawio data/knowledge.json
"""
from __future__ import annotations

import argparse
from datetime import date
import html
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


TAG_RE = re.compile(r"<[^>]+>")
TYPO_FIXES = {
    "Operatic SInginging": "Operatic Singing",
    "Bowed String Intrument": "Bowed String Instrument",
    "SIchuan Opera": "Sichuan Opera",
}
ALIASES = {
    "Peking Opera": ["Beijing Opera", "Jingju"],
    "Cantonese Opera": ["Yueju Opera"],
    "Facial Makeup": ["face paint", "makeup", "mask"],
    "Painted-Face Characters": ["Jing roles"],
    "Comic Characters": ["Chou roles"],
    "Male Characters": ["male roles"],
    "Female Characters": ["female roles"],
}


def clean(value: str) -> str:
    value = html.unescape(value or "")
    value = TAG_RE.sub("", value)
    return " ".join(html.unescape(value).replace("\xa0", " ").split())


def geometry(cell):
    geo = cell.find("mxGeometry")
    if geo is None:
        return None
    return {k: float(geo.get(k, 0)) for k in ("x", "y", "width", "height")}


def point(geo, name):
    if geo is None:
        return None
    p = geo.find(f"mxPoint[@as='{name}']")
    return None if p is None else [float(p.get("x")), float(p.get("y"))]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    root = ET.parse(args.source).getroot()
    cells = {c.get("id"): c for c in root.findall(".//mxCell")}
    concept_cells = [c for c in cells.values() if c.get("vertex") == "1" and not c.get("style", "").startswith("edgeLabel")]
    edge_cells = [c for c in cells.values() if c.get("edge") == "1"]
    labels = {c.get("parent"): clean(c.get("value", "")) for c in cells.values() if c.get("vertex") == "1" and c.get("style", "").startswith("edgeLabel")}

    nodes = []
    for c in concept_cells:
        raw = clean(c.get("value", ""))
        label = TYPO_FIXES.get(raw, raw)
        aliases = list(dict.fromkeys([raw] + ALIASES.get(label, [])))
        nodes.append({
            "id": c.get("id"), "label": label, "raw_label": raw,
            "aliases": aliases, "fact_layer": "diagram", "geometry": geometry(c),
        })

    # Three disconnected endpoints were resolved manually from source/target
    # points landing on, or immediately beside, the named node geometries.
    resolutions = {
        "QfiKuCMX0T3zljmCrKgm-15": {
            "target": "QfiKuCMX0T3zljmCrKgm-3", "confidence": 0.99,
            "evidence": "targetPoint (986,-46) lies inside Male Characters bounds x=963..1089, y=-156..-30",
        },
        "QfiKuCMX0T3zljmCrKgm-21": {
            "source": "LHNebhHgYgbJOOYXOV1g-50", "confidence": 0.99,
            "evidence": "sourcePoint (705.116,847.234) lies inside Red bounds x=660..786, y=845..971",
        },
        "QfiKuCMX0T3zljmCrKgm-22": {
            "source": "LHNebhHgYgbJOOYXOV1g-50", "confidence": 0.99,
            "evidence": "sourcePoint (753.5,851.392) lies inside Red bounds x=660..786, y=845..971",
        },
    }

    edges = []
    for c in edge_cells:
        edge_id = c.get("id")
        source, target = c.get("source"), c.get("target")
        uncertainty = None
        if edge_id in resolutions:
            fix = resolutions[edge_id]
            source, target = fix.get("source", source), fix.get("target", target)
            geo = c.find("mxGeometry")
            uncertainty = {
                "status": "geometry_resolved", "confidence": fix["confidence"],
                "evidence": fix["evidence"], "source_point": point(geo, "sourcePoint"),
                "target_point": point(geo, "targetPoint"),
            }
        predicate = labels.get(edge_id) or clean(c.get("value", "")) or "related to"
        edges.append({
            "id": edge_id, "source": source, "target": target,
            "predicate": predicate, "raw_predicate": predicate,
            "predicate_key": predicate.lower().replace(" ", "_"),
            "fact_layer": "diagram", "endpoint_origin": "geometry_resolved" if uncertainty else "explicit_xml",
            "uncertainty": uncertainty, "source_ref": "source/AI-assignment.drawio",
        })

    source_ids = {n["id"] for n in nodes}
    assert len(nodes) == 68, len(nodes)
    assert len(edges) == 68, len(edges)
    assert all(e["source"] in source_ids and e["target"] in source_ids for e in edges)

    supplementary = {
        "separation_note": "These facts are not claims extracted from the assignment diagram. They are independently sourced and never overwrite diagram facts.",
        "sources": [
            {"id": "visit-beijing-peking-opera", "title": "Peking Opera", "publisher": "Visit Beijing", "url": "https://english.visitbeijing.com.cn/article/47ONmHzWDVU", "accessed": "2026-12-13"},
            {"id": "unesco-peking-decision", "title": "Peking opera inscription decision (5.COM 6.7)", "publisher": "UNESCO Intangible Cultural Heritage", "url": "https://ich.unesco.org/en/decisions/5.COM/6.7", "accessed": "2026-12-13"},
            {"id": "unesco-peking", "title": "Peking opera", "publisher": "UNESCO Intangible Cultural Heritage", "url": "https://ich.unesco.org/en/RL/peking-opera-00418", "accessed": str(date.today())},
            {"id": "unesco-yueju", "title": "Yueju opera", "publisher": "UNESCO Intangible Cultural Heritage", "url": "https://ich.unesco.org/en/RL/cantonese-opera-00203", "accessed": str(date.today())},
            {"id": "unesco-kunqu", "title": "Kun Qu opera", "publisher": "UNESCO Intangible Cultural Heritage", "url": "https://ich.unesco.org/en/RL/kun-qu-opera-00004", "accessed": str(date.today())},
        ],
        "facts": [
            {"id": "supp-001", "subject": "Peking Opera", "predicate": "incorporates", "object": "singing, reciting, acting, and martial arts", "fact_layer": "supplementary", "source_ref": "unesco-peking"},
            {"id": "supp-002", "subject": "Peking Opera", "predicate": "was inscribed in", "object": "2010 on UNESCO's Representative List", "fact_layer": "supplementary", "source_ref": "unesco-peking"},
            {"id": "supp-003", "subject": "Cantonese Opera", "predicate": "is rooted in", "object": "the Cantonese-speaking provinces of Guangdong and Guangxi", "fact_layer": "supplementary", "source_ref": "unesco-yueju"},
            {"id": "supp-004", "subject": "Cantonese Opera", "predicate": "combines", "object": "string and percussion instruments, elaborate costumes, and face painting", "fact_layer": "supplementary", "source_ref": "unesco-yueju"},
            {"id": "supp-005", "subject": "Kun Qu Opera", "predicate": "developed in", "object": "Kunshan during the Ming dynasty", "fact_layer": "supplementary", "source_ref": "unesco-kunqu"},
            {"id": "supp-006", "subject": "Facial makeup in Peking opera", "predicate": "uses", "object": "colors and patterns to show a character's personality and social identity", "fact_layer": "supplementary", "source_ref": "unesco-peking-decision"},
            {"id": "supp-007", "subject": "The dizi", "predicate": "is", "object": "a flute heard in Peking opera, particularly in civilian plays", "fact_layer": "supplementary", "source_ref": "unesco-peking-decision"},
            {"id": "supp-008", "subject": "Wuchang", "predicate": "is", "object": "the percussion section of a Peking opera orchestra", "fact_layer": "supplementary", "source_ref": "visit-beijing-peking-opera", "definition": True},
            {"id": "supp-009", "subject": "Wuchang", "predicate": "provides", "object": "rhythmic accompaniment for stage action such as acrobatic fight scenes", "fact_layer": "supplementary", "source_ref": "visit-beijing-peking-opera", "definition": True},
        ],
    }
    output = {
        "schema_version": "2.0", "project_version": "0.2.0",
        "metadata": {
            "authoritative_source": "source/AI-assignment.drawio",
            "diagram_node_count": len(nodes), "diagram_edge_count": len(edges),
            "geometry_resolved_edge_count": len(resolutions),
            "extraction_note": "Concept nodes exclude edge-label cells; relation text is attached to each parent edge.",
        },
        "diagram": {"nodes": nodes, "edges": edges},
        "supplementary": supplementary,
        "rules": [{"id": "R1", "name": "containment transitivity", "description": "IF A contains B and B contains C, infer A contains C; support retains both source edges."}],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: {len(nodes)} nodes, {len(edges)} edges, {len(resolutions)} geometry resolutions")


if __name__ == "__main__":
    main()

