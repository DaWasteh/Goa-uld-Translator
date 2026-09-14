# -*- coding: utf-8 -*-
"""Goa'uld Linguistic Engine — gemeinsame Engine für PC- und Android-App.

Single Source of Truth: ``shared/goauld_engine`` im Monorepo. Die Kopien in
``PC/`` und ``Android/`` werden mit ``python tools/sync_shared.py`` erzeugt.
"""

ENGINE_VERSION = "1.1.0"

from .lexicon import (  # noqa: E402
    YAML_LOADER_AVAILABLE,
    LexiconResult,
    load_full_lexicon,
    load_markdown_lexicon,
)
from .search import SearchEngine  # noqa: E402
from .analyzer import SentenceAnalyzer  # noqa: E402
from .translator import (  # noqa: E402
    build_mapping,
    translate_text,
    normalize_lookup,
    preserve_case,
    DE_GOAULD_MAP,
    EN_GOAULD_MAP,
    PRIMARY_GOAULD_MAPS,
    SECONDARY_GOAULD_MAPS,
)
from .lemma import (  # noqa: E402
    de_lemma_candidates,
    en_lemma_candidates,
    detect_lang,
    GERMAN_STOP_WORDS,
    ENGLISH_STOP_WORDS,
    STOP_WORDS_BY_LANG,
)
from .resources import get_app_dir, find_md_files, MD_CANDIDATES  # noqa: E402
from .parser import parse_markdown_dictionary, parse_de_map_from_entries  # noqa: E402

__all__ = [
    "ENGINE_VERSION",
    "YAML_LOADER_AVAILABLE",
    "LexiconResult",
    "load_full_lexicon",
    "load_markdown_lexicon",
    "SearchEngine",
    "SentenceAnalyzer",
    "build_mapping",
    "translate_text",
    "normalize_lookup",
    "preserve_case",
    "DE_GOAULD_MAP",
    "EN_GOAULD_MAP",
    "PRIMARY_GOAULD_MAPS",
    "SECONDARY_GOAULD_MAPS",
    "de_lemma_candidates",
    "en_lemma_candidates",
    "detect_lang",
    "GERMAN_STOP_WORDS",
    "ENGLISH_STOP_WORDS",
    "STOP_WORDS_BY_LANG",
    "get_app_dir",
    "find_md_files",
    "MD_CANDIDATES",
    "parse_markdown_dictionary",
    "parse_de_map_from_entries",
]
