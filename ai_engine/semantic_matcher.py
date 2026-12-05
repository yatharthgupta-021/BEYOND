"""Lightweight ontology-assisted and lexical semantic matching utilities."""

from collections import Counter
import math
import re

from ai_engine.skill_ontology import (
    get_related_skills,
    get_skill_info,
    normalize_skill_name,
)

_TOKEN_REGEX = re.compile(r"[a-z0-9\+\#]+")

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "in", "into", "is", "it", "of", "on", "or", "the", "to", "with",
        "will", "work", "working", "using", "build", "building", "students",
    }
)


def tokenize_text(text):
    """Tokenize text into normalized lowercase alphanumeric/symbol tokens."""
    if not isinstance(text, str) or not text.strip():
        return []
    return [
        tok
        for tok in _TOKEN_REGEX.findall(text.lower())
        if tok not in _STOPWORDS and len(tok) > 1
    ]


def build_corpus_idf(documents):
    """Compute smoothed IDF weights for a list of text documents."""
    if not documents:
        return {}

    doc_count = len(documents)
    df = Counter()
    for doc in documents:
        tokens = set(tokenize_text(doc))
        for tok in tokens:
            df[tok] += 1

    return {
        tok: math.log((1.0 + doc_count) / (1.0 + freq)) + 1.0
        for tok, freq in df.items()
    }


def compute_lexical_cosine_similarity(text_a, text_b, corpus_idf=None):
    """Compute TF-IDF-weighted (or TF-weighted) cosine similarity in [0.0, 1.0]."""
    tokens_a = tokenize_text(text_a)
    tokens_b = tokenize_text(text_b)
    if not tokens_a or not tokens_b:
        return 0.0

    counts_a = Counter(tokens_a)
    counts_b = Counter(tokens_b)

    vec_a = {
        tok: count * (corpus_idf.get(tok, 1.0) if corpus_idf else 1.0)
        for tok, count in counts_a.items()
    }
    vec_b = {
        tok: count * (corpus_idf.get(tok, 1.0) if corpus_idf else 1.0)
        for tok, count in counts_b.items()
    }

    common = set(vec_a.keys()) & set(vec_b.keys())
    if not common:
        return 0.0

    dot = sum(vec_a[t] * vec_b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return round(min(1.0, dot / (norm_a * norm_b)), 4)


def match_skills_with_ontology(student_skills, required_skills):
    """Compare student skills and required skills using canonical normalization and ontology.

    Separates exact canonical matches, alias-normalized matches, and ontology
    related-skill suggestions. Related skills do NOT count as confirmed mandatory matches.
    """
    raw_student = [s.strip() for s in (student_skills or []) if isinstance(s, str) and s.strip()]
    raw_required = [s.strip() for s in (required_skills or []) if isinstance(s, str) and s.strip()]

    student_raw_lower = {s.lower(): s for s in raw_student}
    student_canonical = {}
    for s in raw_student:
        norm = normalize_skill_name(s)
        student_canonical[norm.lower()] = norm

    exact_matches = []
    alias_matches = []
    matched_skills = []
    missing_skills = []
    related_suggestions = []

    seen_req = set()
    for req in raw_required:
        req_lower = req.lower()
        req_norm = normalize_skill_name(req)
        req_norm_lower = req_norm.lower()
        if req_norm_lower in seen_req:
            continue
        seen_req.add(req_norm_lower)

        if req_lower in student_raw_lower:
            exact_matches.append(req)
            matched_skills.append(req)
        elif req_norm_lower in student_canonical:
            # Matched via canonical alias normalization (e.g., ML <-> Machine Learning).
            alias_matches.append(
                {
                    "required_skill": req,
                    "canonical_skill": req_norm,
                    "student_skill": student_canonical[req_norm_lower],
                }
            )
            matched_skills.append(req)
        else:
            missing_skills.append(req)
            # Look for ontology-related skills the student already has.
            related_set = {r.lower() for r in get_related_skills(req_norm)}
            # Also check reverse relationship in ontology.
            supporting_student_skills = []
            for st_lower, st_norm in student_canonical.items():
                if st_lower in related_set:
                    supporting_student_skills.append(st_norm)
                elif req_norm_lower in {r.lower() for r in get_related_skills(st_norm)}:
                    supporting_student_skills.append(st_norm)

            if supporting_student_skills:
                related_suggestions.append(
                    {
                        "missing_skill": req_norm,
                        "related_student_skills": sorted(set(supporting_student_skills)),
                        "note": "Related technology only; does not satisfy mandatory requirement.",
                    }
                )

    return {
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "exact_matches": exact_matches,
        "alias_matches": alias_matches,
        "related_skill_suggestions": related_suggestions,
        "matching_method": "ontology_assisted_and_lexical",
    }


def compute_interest_alignment(student_interests, student_skills, opportunity, corpus_idf=None):
    """Compute contextual domain/interest alignment score in [0.0, 1.0] or None if unavailable."""
    interests = [
        str(i).strip()
        for i in (student_interests or [])
        if isinstance(i, str) and str(i).strip()
    ]
    if not interests:
        return None

    opp_domain = str(opportunity.get("domain") or "").strip()
    opp_title = str(opportunity.get("title") or "").strip()
    opp_desc = str(opportunity.get("description") or "").strip()
    opp_type = str(opportunity.get("type") or "").strip()
    opp_skills = " ".join(str(s) for s in (opportunity.get("skills") or []))
    opp_text = f"{opp_domain} {opp_title} {opp_desc} {opp_type} {opp_skills}".strip()

    if not opp_text:
        return None

    # Direct domain/interest substring check + lexical cosine similarity.
    # Uses explicit student interests only so adding unrelated technical skills
    # does not inflate interest alignment.
    opp_lower = opp_text.lower()
    direct_hits = sum(1 for interest in interests if interest.lower() in opp_lower)
    direct_score = min(1.0, direct_hits / max(1, len(interests)))

    domain_hit = 1.0 if opp_domain and opp_domain.lower() in {i.lower() for i in interests} else 0.0

    interest_text = " ".join(interests)
    lexical_sim = compute_lexical_cosine_similarity(interest_text, opp_text, corpus_idf=corpus_idf)

    combined = max(direct_score, 0.5 * direct_score + 0.3 * lexical_sim + 0.2 * domain_hit)
    return round(min(1.0, combined), 4)
