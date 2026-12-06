"""
Generates spelling variants of a product name so a ChromaDB `$in` filter on
`product_name` still matches when casing, spacing or punctuation differ
between the user's query and the stored metadata.

Used by rag._create_chromadb_filter, which reads result["variants"].
"""

import re
from typing import Dict, List

_SEPARATORS = r"[\s\-_/.]+"


def _dedupe(items: List[str]) -> List[str]:
    seen, out = set(), []
    for item in items:
        item = item.strip()
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def generate_product_name_variants(product_name: str) -> Dict[str, List[str]]:
    """
    Return {"original": str, "normalized": str, "variants": [str, ...]}.

    Variants cover: original, lower/upper/title case, collapsed whitespace,
    hyphen/space/underscore/no-separator forms, and letter-digit splits
    (e.g. "PT100" <-> "PT 100" <-> "PT-100").
    """
    if not isinstance(product_name, str) or not product_name.strip():
        return {"original": product_name or "", "normalized": "", "variants": []}

    original = product_name.strip()
    collapsed = re.sub(r"\s+", " ", original)
    tokens = [t for t in re.split(_SEPARATORS, collapsed) if t]

    # Split letter/digit boundaries: "PT100X" -> ["PT", "100", "X"]
    split_tokens: List[str] = []
    for t in tokens:
        split_tokens.extend(re.findall(r"[A-Za-z]+|\d+(?:\.\d+)?|[^A-Za-z\d]+", t))

    bases = [collapsed]
    for toks in (tokens, split_tokens):
        if toks:
            bases += [" ".join(toks), "-".join(toks), "_".join(toks), "".join(toks)]

    variants: List[str] = []
    for b in _dedupe(bases):
        variants += [b, b.lower(), b.upper(), b.title()]

    variants = _dedupe(variants)
    return {
        "original": original,
        "normalized": " ".join(split_tokens).lower(),
        "variants": variants,
    }
