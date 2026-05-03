from typing import Dict, Any, Set, Optional, List, Callable
from dataclasses import dataclass, field


@dataclass
class Document:
    id: Any
    content: str
    fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    document: Document
    score: float
    matched_terms: Set[str]
    rank_details: Dict[str, float] = field(default_factory=dict)


@dataclass
class SearchQuery:
    query: str
    include_synonyms: bool = True
    spell_correction: bool = True
    ranking_config: Optional['RankingConfig'] = None
    sort_config: Optional['SortConfig'] = None
    group_config: Optional['GroupConfig'] = None
    filters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RankingConfig:
    tf_weight: float = 1.0
    idf_weight: float = 1.0
    field_boost: Dict[str, float] = field(default_factory=dict)
    term_boost: Dict[str, float] = field(default_factory=dict)
    use_bm25: bool = True
    bm25_k1: float = 1.2
    bm25_b: float = 0.75
    proximity_boost: float = 0.0
    minimum_should_match: float = 0.0
    coord_factor: bool = True
    
    def get_field_boost(self, field: str) -> float:
        return self.field_boost.get(field, 1.0)
    
    def get_term_boost(self, term: str) -> float:
        return self.term_boost.get(term, 1.0)


@dataclass
class SortConfig:
    field: Optional[str] = None
    ascending: bool = False
    secondary_field: Optional[str] = None
    secondary_ascending: bool = False
    missing_last: bool = True
    custom_sort: Optional[Callable[[SearchResult], Any]] = None


@dataclass
class GroupConfig:
    field: str
    max_per_group: Optional[int] = None
    include_missing: bool = True
    missing_group_name: str = '_missing'
    sort_groups_by: str = 'count'
    sort_groups_ascending: bool = False
    distinct: bool = False
    distinct_fields: Optional[List[str]] = None
    
    def should_distinct(self) -> bool:
        return self.distinct and self.distinct_fields is not None


@dataclass
class GroupResult:
    group_key: Any
    results: List[SearchResult]
    count: int
    max_score: float
    avg_score: float
