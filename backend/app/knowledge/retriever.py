"""
Hybrid Search & Retrieval-Augmented Generation (RAG) Retriever over all ingested PDFs.
Combines topic affinity matching with TF-IDF/BM25 lexical & technical symbol scoring
so every question and professor answer is grounded in exact PDF sources and pages.
"""

from __future__ import annotations

import math
import re
from collections import Counter
import logging
from typing import Any, Dict, List, Optional

from .extractor import KNOWLEDGE_REPOSITORY, UnifiedKnowledgeRepository
from .professor_course import match_question_to_course

_RETRIEVER_LOGGER = logging.getLogger("knowledge.retriever")
from .schemas import KnowledgeChunk, KnowledgeTopicEntry

_SYNONYMS: Dict[str, List[str]] = {
    "fv": ["front", "view", "elevation"],
    "tv": ["top", "view", "plan"],
    "sv": ["side", "view"],
    "vt": ["vertical", "trace"],
    "ht": ["horizontal", "trace"],
    "rf": ["representative", "fraction", "scale"],
    "hp": ["horizontal", "plane"],
    "vp": ["vertical", "plane"],
    "xy": ["reference", "line"],
    "alpha": ["apparent", "angle", "front"],
    "beta": ["apparent", "angle", "top"],
    "theta": ["inclination", "hp"],
    "phi": ["inclination", "vp"],
}


def _tokenize_query(text: str) -> List[str]:
    tokens = re.findall(r"[a-zA-Z0-9_]{2,24}", (text or "").lower())
    expanded: List[str] = []
    for tok in tokens:
        expanded.append(tok)
        if tok in _SYNONYMS:
            expanded.extend(_SYNONYMS[tok])
    return expanded


class EngineeringKnowledgeRetriever:
    def __init__(self, repo: UnifiedKnowledgeRepository = KNOWLEDGE_REPOSITORY) -> None:
        self._repo = repo

    def search_entries(
        self,
        query: str,
        topic: Optional[str] = None,
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        entries: List[KnowledgeTopicEntry] = self._repo.entries
        chunks: List[KnowledgeChunk] = self._repo.chunks
        q_tokens = _tokenize_query(f"{topic or ''} {query}")
        q_counts = Counter(q_tokens)

        # Build IDF over entries + chunks
        total_docs = max(1, len(entries) + len(chunks))
        df: Counter[str] = Counter()
        for e in entries:
            toks = set(_tokenize_query(f"{e.topic} {e.subtopic} {e.concepts_definitions} {' '.join(e.formulas)} {' '.join(e.interpretation_patterns)}"))
            for t in toks:
                df[t] += 1
        for c in chunks:
            for t in set(c.keywords):
                df[t] += 1

        def _score_text(bag: Counter[str], doc_topic: str) -> float:
            s = 0.0
            for t, tf in q_counts.items():
                if t in bag:
                    idf = math.log(1.0 + total_docs / (1.0 + df.get(t, 0)))
                    s += tf * (1.0 + math.log(1.0 + bag[t])) * idf
            if topic and doc_topic == topic:
                s += 12.0
            return s

        ranked_entries: List[Dict[str, Any]] = []
        for e in entries:
            e_text = " ".join([
                e.chapter,
                e.topic,
                e.subtopic,
                e.concepts_definitions,
                e.construction_principles,
                " ".join(str(m) for m in e.methods),
                " ".join(e.step_by_step_procedures),
                " ".join(e.formulas),
                " ".join(e.common_mistakes),
                " ".join(e.interpretation_patterns),
            ])
            score = _score_text(Counter(_tokenize_query(e_text)), e.topic)
            ranked_entries.append({
                "kind": "curated_topic_knowledge",
                "score": round(score, 3),
                "pdf_number": e.pdf_number,
                "source_pdf": e.source_pdf,
                "chapter": e.chapter,
                "topic": e.topic,
                "subtopic": e.subtopic,
                "pages": e.page_numbers[:12],
                "concepts_definitions": e.concepts_definitions,
                "construction_principles": e.construction_principles,
                "methods": e.methods,
                "step_by_step_procedures": e.step_by_step_procedures,
                "formulas": e.formulas,
                "diagram_inspection_notes": e.diagram_inspection_notes,
                "common_mistakes": e.common_mistakes,
                "verification_methods": e.verification_methods,
            })
        ranked_entries.sort(key=lambda r: float(r["score"]), reverse=True)

        ranked_chunks: List[Dict[str, Any]] = []
        for c in chunks:
            score = _score_text(Counter(_tokenize_query(c.text) + c.keywords), c.topic)
            if score > 0:
                ranked_chunks.append({
                    "kind": c.chunk_type,
                    "score": round(score, 3),
                    "pdf_number": c.pdf_number,
                    "source_pdf": c.source_pdf,
                    "chapter": c.chapter,
                    "topic": c.topic,
                    "page": c.page,
                    "excerpt": c.text[:480],
                })
        ranked_chunks.sort(key=lambda r: float(r["score"]), reverse=True)

        return ranked_entries[:top_k] + ranked_chunks[: max(2, top_k)]

    def format_rag_context(self, query: str, topic: Optional[str] = None, max_chars: int = 3400) -> str:
        hits = self.search_entries(query=query, topic=topic, top_k=3)
        pdf_parts: List[str] = []
        for h in hits:
            if h["kind"] == "curated_topic_knowledge":
                pages_str = ", ".join(str(p) for p in h.get("pages", [])[:8])
                formulas_str = "; ".join(h.get("formulas", [])[:5])
                mistakes_str = "; ".join(h.get("common_mistakes", [])[:3])
                block = (
                    f"[Source: {h['source_pdf']} | {h['chapter']} | Pages: {pages_str}]\n"
                    f"Concept: {h['concepts_definitions']}\n"
                    f"Principles: {h['construction_principles']}\n"
                    f"Formulas: {formulas_str}\n"
                    f"Common Pitfalls: {mistakes_str}"
                )
                pdf_parts.append(block)
            else:
                pdf_parts.append(
                    f"[Page Reference: {h['source_pdf']} — p.{h['page']} ({h['chapter']})]\n"
                    f"{h['excerpt']}"
                )
        course_parts: List[str] = []
        try:
            course_match = match_question_to_course(query, topic, top_videos=2)
            for m in course_match.get("matched_methods", [])[:1]:
                course_parts.append(
                    f"[Course Method {m['code']}: {m['title']} | Status: {m['implementation_status']}]\n"
                    f"Summary: {m['method_summary']}"
                )
            for v in course_match.get("matched_videos", [])[:2]:
                course_parts.append(
                    f"[Tikle's Academy Playlist #{v['index']} ({v['duration']}): {v['title']} | Status: {v['implementation_status']} | URL: {v['url']}]"
                )
            if course_match.get("study_honesty_notice"):
                course_parts.append(f"[Study Verification Disclosure] {course_match['study_honesty_notice']}")
        except Exception as exc:
            _RETRIEVER_LOGGER.debug("Course match skipped during RAG formatting: %s", exc)
        course_block = "\n\n".join(course_parts)
        pdf_budget = max(400, max_chars - (len(course_block) + 2 if course_block else 0))
        pdf_block = "\n\n".join(pdf_parts)[:pdf_budget]
        sections = [s for s in (pdf_block, course_block) if s]
        if not sections:
            return ""
        return "\n\n".join(sections)[:max_chars]

    def get_source_citations(self, topic: str) -> List[str]:
        entries = [e for e in self._repo.entries if e.topic == topic]
        cites: List[str] = []
        for e in entries:
            p_list = e.page_numbers
            p_range = f"pp. {min(p_list)}–{max(p_list)}" if p_list else "extracted"
            cites.append(f"{e.source_pdf}, {e.chapter} ({p_range})")
        try:
            course_match = match_question_to_course(topic, topic, top_videos=2)
            for v in course_match.get("matched_videos", [])[:2]:
                cites.append(f"Tikle's Academy #{v['index']}: {v['title']} [{v['implementation_status']}] ({v['url']})")
        except Exception as exc:
            _RETRIEVER_LOGGER.debug("Course citation lookup skipped: %s", exc)
        return cites


KNOWLEDGE_RETRIEVER = EngineeringKnowledgeRetriever()
