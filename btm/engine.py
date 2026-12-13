"""Dependency-free hybrid symbolic/retrieval engine.

The engine deliberately keeps diagram facts, supplementary facts, and inferred
facts distinct.  Every answer carries the exact facts used as provenance.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import json
import math
from pathlib import Path
import re
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_KNOWLEDGE = ROOT / "data" / "knowledge.json"
WORD_RE = re.compile(r"[a-z0-9]+")
STOP = {
    "a", "an", "and", "are", "about", "does", "do", "for", "from", "how",
    "i", "in", "is", "it", "me", "of", "on", "please", "tell", "that",
    "the", "this", "to", "what", "which", "who", "why", "with",
}
CONTAINMENT = {"has", "include", "includes", "incorporates", "presents"}
PLURAL_SUBJECTS = {"Character Roles", "Costumes", "Performance Techniques", "Stories & Performances", "Traditional Instruments"}
COLORS = {"Red", "Black", "White", "Blue"}
GREETINGS = {
    "hi": "Hi!",
    "hello": "Hello!",
    "hey": "Hey!",
    "good morning": "Good morning!",
    "good afternoon": "Good afternoon!",
    "good evening": "Good evening!",
}
INSTRUMENT_CATEGORIES = {"Bowed String Instrument", "Plucked String Instrument", "Wind Instrument"}


def natural_list(items: list[str]) -> str:
    if len(items) < 3:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def describe_facts(facts: list[dict[str, Any]]) -> str:
    groups: dict[tuple[str, str, str], list[str]] = {}
    for fact in facts:
        predicate = fact["predicate"].lower()
        if predicate == "includes":
            predicate = "include"
        groups.setdefault((fact["subject"], predicate, fact["layer"]), []).append(fact["object"])

    sentences = []
    for (subject, predicate, _layer), objects in groups.items():
        if predicate == "symbolizes" and subject in COLORS:
            sentences.append(f"{subject} facial makeup symbolizes {natural_list([obj.lower() for obj in objects])}.")
            continue
        if predicate == "include" and subject not in PLURAL_SUBJECTS:
            predicate = "includes"
        if predicate == "has" and subject in PLURAL_SUBJECTS:
            predicate = "have"
        if predicate == "uses colour":
            sentences.append(f"{subject} uses colors such as {natural_list([obj.lower() for obj in objects])}.")
            continue
        if subject == "Opera Type":
            subject, predicate = "Chinese opera styles", "include"
        if subject in INSTRUMENT_CATEGORIES:
            subject = f"The {subject} category"
        if predicate == "uses" and objects == ["Percussion"]:
            objects = ["percussion"]
        sentences.append(f"{subject} {predicate} {natural_list(objects)}.")
    return " ".join(sentences)


def normalise(text: str) -> str:
    text = text.lower().replace("&", " and ")
    return " ".join(WORD_RE.findall(text))


def tokens(text: str) -> list[str]:
    return [w for w in WORD_RE.findall(text.lower()) if w not in STOP]


@dataclass
class Conversation:
    last_entities: list[str] = field(default_factory=list)
    turns: int = 0


class Engine:
    def __init__(self, knowledge_path: str | Path = DEFAULT_KNOWLEDGE):
        self.knowledge_path = Path(knowledge_path)
        self.kb = json.loads(self.knowledge_path.read_text(encoding="utf-8"))
        self.nodes = {n["id"]: n for n in self.kb["diagram"]["nodes"]}
        self.edges = list(self.kb["diagram"]["edges"])
        self.edges_by_id = {edge["id"]: edge for edge in self.edges}
        self.supplementary = list(self.kb["supplementary"]["facts"])
        self.supplementary_by_id = {fact["id"]: fact for fact in self.supplementary}
        self.context = Conversation()
        self.aliases: dict[str, str] = {}
        for node in self.nodes.values():
            for alias in {node["label"], node["raw_label"], *node.get("aliases", [])}:
                self.aliases[normalise(alias)] = node["id"]
        self.forward_facts = self._forward_chain()
        self._documents = self._make_documents()

    def reset(self) -> None:
        self.context = Conversation()

    def _make_documents(self) -> list[dict[str, Any]]:
        docs = []
        for edge in self.edges:
            s, o = self.nodes[edge["source"]]["label"], self.nodes[edge["target"]]["label"]
            docs.append({"text": f"{s} {edge['predicate']} {o}", "fact": edge})
        for fact in self.supplementary:
            docs.append({"text": f"{fact['subject']} {fact['predicate']} {fact['object']}", "fact": fact})
        return docs

    def _forward_chain(self) -> list[dict[str, Any]]:
        adjacency: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        for edge in self.edges:
            if edge["predicate_key"] in CONTAINMENT:
                adjacency.setdefault(edge["source"], []).append((edge["target"], edge))
        inferred: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, str]] = set()
        for start in self.nodes:
            queue = deque([(start, [])])
            visited = {start}
            while queue:
                current, path = queue.popleft()
                for nxt, edge in adjacency.get(current, []):
                    if nxt in visited:
                        continue
                    visited.add(nxt)
                    new_path = path + [edge]
                    queue.append((nxt, new_path))
                    if len(new_path) >= 2 and (start, nxt) not in seen_keys:
                        seen_keys.add((start, nxt))
                        inferred.append({
                            "id": f"inferred:{start}:{nxt}",
                            "source": start,
                            "target": nxt,
                            "predicate": "contains transitively",
                            "predicate_key": "contains_transitively",
                            "fact_layer": "inferred",
                            "rule": "R1 containment transitivity",
                            "support": [e["id"] for e in new_path],
                        })
        return inferred

    def _entity_candidates(self, question: str) -> list[tuple[str, float, str]]:
        q = normalise(question)
        q_tokens = set(tokens(question))
        candidates: dict[str, tuple[float, str]] = {}
        for alias, node_id in self.aliases.items():
            score, method = 0.0, ""
            if alias and re.search(rf"\b{re.escape(alias)}\b", q):
                score, method = 1.0, "exact alias"
            else:
                alias_tokens = set(tokens(alias))
                overlap = len(alias_tokens & q_tokens) / max(1, len(alias_tokens))
                fuzzy = SequenceMatcher(None, alias, q).ratio()
                if len(q_tokens) == 1 or len(alias_tokens) == 1:
                    word_fuzzy = max((SequenceMatcher(None, a, b).ratio() for a in alias_tokens for b in q_tokens), default=0)
                else:
                    # Match each alias word to its closest question word. This
                    # tolerates several small misspellings in a multiword name
                    # without treating one coincidental word as a full match.
                    word_fuzzy = sum(max((SequenceMatcher(None, a, b).ratio() for b in q_tokens), default=0) for a in alias_tokens) / len(alias_tokens)
                score = max(overlap * 0.88, fuzzy * 0.72, word_fuzzy * 0.88)
                method = "token/fuzzy"
            if score >= 0.60 and score > candidates.get(node_id, (0, ""))[0]:
                candidates[node_id] = (score, method)
        # When scores are near-equal, prefer the more specific multiword concept
        # (e.g. "Sichuan Opera" over the location node "Sichuan").
        ranked = sorted(
            ((nid, s, m) for nid, (s, m) in candidates.items()),
            key=lambda x: (-round(x[1], 1), -len(tokens(self.nodes[x[0]]["label"])), -x[1]),
        )
        return ranked

    def _retrieve(self, question: str, limit: int = 4) -> list[tuple[float, dict[str, Any]]]:
        query = tokens(question)
        if not query:
            return []
        doc_tokens = [tokens(d["text"]) for d in self._documents]
        df = Counter(term for term in set(query) for doc in doc_tokens if term in doc)
        scored = []
        for doc, words in zip(self._documents, doc_tokens):
            counts = Counter(words)
            score = 0.0
            for term in query:
                if counts[term]:
                    idf = math.log((1 + len(doc_tokens)) / (1 + df[term])) + 1
                    score += (counts[term] / max(1, len(words))) * idf
            if score:
                scored.append((score, doc))
        return sorted(scored, key=lambda x: -x[0])[:limit]

    def _fact_view(self, edge: dict[str, Any]) -> dict[str, Any]:
        if "source" in edge and edge.get("source") in self.nodes:
            subject = self.nodes[edge["source"]]["label"]
            obj = self.nodes[edge["target"]]["label"]
        else:
            subject, obj = edge.get("subject"), edge.get("object")
        return {
            "id": edge["id"], "subject": subject, "predicate": edge["predicate"],
            "object": obj, "layer": edge.get("fact_layer", "diagram"),
            "source_ref": edge.get("source_ref", "source/AI-assignment.drawio"),
            "uncertainty": edge.get("uncertainty"),
            "rule": edge.get("rule"), "support": edge.get("support", []),
        }

    def _path(self, start: str, goal: str) -> list[dict[str, Any]] | None:
        all_edges = self.edges + self.forward_facts
        adjacency: dict[str, list[dict[str, Any]]] = {}
        for edge in all_edges:
            adjacency.setdefault(edge["source"], []).append(edge)
        queue = deque([(start, [])])
        visited = {start}
        while queue:
            node, path = queue.popleft()
            for edge in adjacency.get(node, []):
                new_path = path + [edge]
                if edge["target"] == goal:
                    return new_path
                if edge["target"] not in visited and len(new_path) < 7:
                    visited.add(edge["target"])
                    queue.append((edge["target"], new_path))
        return None

    def ask(self, question: str) -> dict[str, Any]:
        question = question.strip()
        self.context.turns += 1
        if not question:
            return self._abstain("The question is empty.", 0.0, [])

        qn = normalise(question)
        if greeting := GREETINGS.get(qn):
            return self._answer(f"{greeting} What would you like to know about Chinese opera?", 1.0,
                                "greeting", [], [], False)

        candidates = self._entity_candidates(question)
        explicit = [x for x in candidates if x[1] >= 0.72]
        contextual = False
        if not explicit and self.context.last_entities and re.search(r"\b(it|that|those|them|what about|and)\b", qn):
            explicit = [(self.context.last_entities[0], 0.66, "conversation context")]
            contextual = True

        entity_ids = []
        for nid, score, _ in explicit:
            if nid not in entity_ids:
                entity_ids.append(nid)
        if entity_ids:
            self.context.last_entities = entity_ids[:2]

        colors = [nid for nid, _, method in explicit
                  if method == "exact alias" and self.nodes[nid]["label"] in COLORS]
        if len(colors) > 1 or (colors and entity_ids and self.nodes[entity_ids[0]]["label"] == "Facial Makeup"):
            views = [self._fact_view(edge) for edge in self.edges
                     if edge["source"] in colors and edge["predicate_key"] == "symbolizes"]
            if views:
                if makeup_context := self.supplementary_by_id.get("supp-006"):
                    views.append(self._fact_view(makeup_context))
                return self._answer(describe_facts(views), 0.92, "color symbolism lookup", views, candidates, contextual)

        # Backward chaining / relationship proof between two named concepts.
        if len(entity_ids) >= 2 and ("related" in qn or qn.startswith("does ") or "connection" in qn):
            for a, b in ((entity_ids[0], entity_ids[1]), (entity_ids[1], entity_ids[0])):
                path = self._path(a, b)
                if path:
                    views = [self._fact_view(e) for e in path]
                    if len(views) == 1 and views[0]["support"]:
                        steps = [self.edges_by_id[edge_id] for edge_id in views[0]["support"]]
                        top, item = views[0]["subject"], views[0]["object"]
                        parent = self.nodes[steps[-1]["source"]]["label"]
                        answer = f"{item} falls under {top}. "
                        answer += f"Its immediate category is {parent}."
                        if len(steps) == 3:
                            branch = self.nodes[steps[0]["target"]]["label"]
                            answer += f" You'll find that category within {branch}."
                        elif len(steps) > 3:
                            answer += " " + describe_facts([self._fact_view(step) for step in steps[:-1]])
                        views.extend(self._fact_view(step) for step in steps)
                    else:
                        answer = describe_facts(views)
                    return self._answer(
                        answer,
                        0.95 if all(v["layer"] == "diagram" for v in views) else 0.88,
                        "backward chaining", views, candidates, contextual,
                    )

        if entity_ids:
            focus = entity_ids[0]
            focus_name = self.nodes[focus]["label"]
            supplemental = [f for f in self.supplementary if normalise(f["subject"]) in {normalise(focus_name), *[a for a, nid in self.aliases.items() if nid == focus]}]
            definitions = [fact for fact in supplemental if fact.get("definition")]
            if definitions and (qn == normalise(focus_name) or re.match(r"^(what is|what s|define|tell me about)\b", qn)):
                views = [self._fact_view(fact) for fact in definitions]
                answer = describe_facts(views)
                if answer.startswith(f"{focus_name} is ") and f". {focus_name} " in answer:
                    answer = answer.replace(f". {focus_name} ", ". It ", 1)
                return self._answer(answer, 0.92, "definition lookup", views, candidates, contextual)
            if supplemental and re.search(r"\b(unesco|inscrib|heritage|source|verified|rooted|combine|developed)\w*\b", qn):
                if re.search(r"\b(when|unesco|inscrib\w*)\b", qn):
                    inscription = [fact for fact in supplemental if "inscribed" in fact["predicate"]]
                    if inscription:
                        supplemental = inscription
                views = [self._fact_view(f) for f in supplemental]
                return self._answer(describe_facts(views), 0.92, "verified supplementary lookup", views, candidates, contextual)
            direct = [e for e in self.edges if e["source"] == focus]
            incoming = [e for e in self.edges if e["target"] == focus]
            facts = direct or incoming
            if re.search(r"\b(who|what) (uses|includes|has|contains)\b", qn) or "part of" in qn:
                facts = incoming
            if facts:
                views = [self._fact_view(e) for e in facts[:8]]
                certainty = min(0.98, max(x[1] for x in explicit) if explicit else 0.66)
                if facts is incoming and all(e["predicate_key"] in CONTAINMENT for e in facts[:8]):
                    parents = natural_list([view["subject"] for view in views])
                    answer = f"{focus_name} falls under {parents}."
                else:
                    answer = describe_facts(views)
                context_id = None
                if any(view["predicate"].lower() == "symbolizes" for view in views) or focus_name == "Facial Makeup":
                    context_id = "supp-006"
                elif focus_name == "Dizi":
                    context_id = "supp-007"
                context_fact = self.supplementary_by_id.get(context_id)
                if context_fact:
                    context_view = self._fact_view(context_fact)
                    context_sentence = describe_facts([context_view])
                    if focus_name == "Dizi":
                        answer = f"{context_sentence} {answer}"
                    else:
                        answer = f"{answer} {context_sentence}"
                    views.append(context_view)
                return self._answer(answer, certainty, "entity graph lookup", views, candidates, contextual)

        retrieved = self._retrieve(question)
        if retrieved and retrieved[0][0] >= 0.15:
            top = [d["fact"] for score, d in retrieved if score >= retrieved[0][0] * 0.60][:3]
            views = [self._fact_view(f) for f in top]
            text = describe_facts(views)
            return self._answer(text, min(0.82, 0.55 + retrieved[0][0]), "TF-IDF retrieval", views, candidates, contextual)

        return self._abstain(
            "I don’t have enough information to answer that. You could ask about opera styles, face makeup, or instruments.",
            0.18, candidates,
        )

    def _answer(self, answer: str, confidence: float, method: str, provenance: list[dict[str, Any]], candidates: Iterable[Any], contextual: bool) -> dict[str, Any]:
        return {
            "answer": answer, "confidence": round(confidence, 3), "abstained": False,
            "method": method, "context_used": contextual,
            "entities": [{"id": nid, "label": self.nodes[nid]["label"], "score": round(score, 3), "method": m} for nid, score, m in candidates[:5]],
            "provenance": provenance,
        }

    def _abstain(self, answer: str, confidence: float, candidates: Iterable[Any]) -> dict[str, Any]:
        return {
            "answer": answer, "confidence": confidence, "abstained": True,
            "method": "abstention threshold", "context_used": False,
            "entities": [{"id": nid, "label": self.nodes[nid]["label"], "score": round(score, 3), "method": m} for nid, score, m in list(candidates)[:5]],
            "provenance": [],
        }

