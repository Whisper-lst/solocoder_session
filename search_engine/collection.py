from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
import re

from .engine import SearchEngine, Document, SearchResult, SearchQuery
from .types import RankingConfig, SortConfig, GroupConfig
from .geo import GeoPoint, GeoCalculator, GeoSearchQuery, GeoSearchResult


@dataclass
class CollectionSearchResult:
    collection_name: str
    results: List[SearchResult]
    total_results: int
    groups: Optional[List] = None
    geo_results: Optional[List[GeoSearchResult]] = None


@dataclass
class UnionSearchResult:
    total_results: int
    collections: Dict[str, CollectionSearchResult]
    merged_results: List[SearchResult]
    merged_geo_results: Optional[List[GeoSearchResult]] = None


@dataclass
class CollectionConfig:
    name: str
    default_ranking: Optional[RankingConfig] = None
    collection_weight: float = 1.0
    enable_geo_search: bool = False
    geo_field: str = 'location'


class Collection:
    def __init__(self, config: CollectionConfig):
        self.config = config
        self.name = config.name
        self.weight = config.collection_weight
        self.enable_geo_search = config.enable_geo_search
        self.geo_field = config.geo_field
        self.engine = SearchEngine(default_ranking_config=config.default_ranking)
        self.geo_locations: Dict[Any, GeoPoint] = {}
    
    def index_document(self, document: Document, location: Optional[GeoPoint] = None):
        if location is not None and not isinstance(location, GeoPoint):
            location = GeoPoint(*location) if isinstance(location, (list, tuple)) else None
        
        self.engine.index_document(document)
        
        if location is not None:
            self.geo_locations[document.id] = location
    
    def index_documents(self, documents: List[Document], locations: Optional[Dict[Any, GeoPoint]] = None):
        locations = locations or {}
        for doc in documents:
            loc = locations.get(doc.id)
            self.index_document(doc, loc)
    
    def update_document(self, document: Document, location: Optional[GeoPoint] = None):
        self.engine.update_document(document)
        
        if location is not None:
            if not isinstance(location, GeoPoint):
                location = GeoPoint(*location) if isinstance(location, (list, tuple)) else None
            self.geo_locations[document.id] = location
    
    def delete_document(self, doc_id: Any):
        self.engine.delete_document(doc_id)
        if doc_id in self.geo_locations:
            del self.geo_locations[doc_id]
    
    def search(self, query: SearchQuery) -> CollectionSearchResult:
        result = self.engine.search(query)
        
        for r in result['results']:
            r.score *= self.weight
        
        return CollectionSearchResult(
            collection_name=self.name,
            results=result['results'],
            total_results=result['total_results'],
            groups=result['groups']
        )
    
    def geo_search(
        self,
        geo_query: GeoSearchQuery,
        search_query: Optional[SearchQuery] = None
    ) -> CollectionSearchResult:
        if search_query:
            text_result = self.engine.search(search_query)
            valid_doc_ids = {r.document.id for r in text_result['results']}
            text_scores = {r.document.id: r.score for r in text_result['results']}
        else:
            valid_doc_ids = set(self.engine.documents.keys())
            text_scores = {doc_id: 1.0 for doc_id in valid_doc_ids}
        
        geo_results: List[GeoSearchResult] = []
        
        for doc_id, location in self.geo_locations.items():
            if doc_id not in valid_doc_ids:
                continue
            
            distance = GeoCalculator.haversine_distance(
                geo_query.center,
                location,
                geo_query.unit
            )
            
            if distance > geo_query.radius:
                continue
            
            if geo_query.min_distance is not None and distance < geo_query.min_distance:
                continue
            
            base_score = text_scores.get(doc_id, 1.0)
            
            if geo_query.sort_by_distance:
                if geo_query.radius > 0:
                    distance_score = 1.0 - (distance / geo_query.radius)
                else:
                    distance_score = 1.0
                final_score = base_score * self.weight * distance_score
            else:
                final_score = base_score * self.weight
            
            geo_result = GeoSearchResult(
                document=self.engine.documents[doc_id],
                distance=distance,
                score=final_score,
                location=location
            )
            geo_results.append(geo_result)
        
        if geo_query.sort_by_distance:
            geo_results.sort(
                key=lambda r: r.distance,
                reverse=not geo_query.ascending
            )
        else:
            geo_results.sort(
                key=lambda r: r.score,
                reverse=True
            )
        
        return CollectionSearchResult(
            collection_name=self.name,
            results=[],
            total_results=len(geo_results),
            geo_results=geo_results
        )
    
    def simple_search(
        self,
        query: str,
        include_synonyms: bool = True,
        spell_correction: bool = True,
        sort_by: Optional[str] = None,
        sort_ascending: bool = False,
        group_by: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> CollectionSearchResult:
        result = self.engine.simple_search(
            query=query,
            include_synonyms=include_synonyms,
            spell_correction=spell_correction,
            sort_by=sort_by,
            sort_ascending=sort_ascending,
            group_by=group_by,
            filters=filters
        )
        
        for r in result['results']:
            r.score *= self.weight
        
        return CollectionSearchResult(
            collection_name=self.name,
            results=result['results'],
            total_results=result['total_results'],
            groups=result['groups']
        )


@dataclass
class UnionQuery:
    text_query: Optional[str] = None
    search_query: Optional[SearchQuery] = None
    geo_query: Optional[GeoSearchQuery] = None
    collections: Optional[List[str]] = None
    merge_strategy: str = 'score'
    apply_collection_weights: bool = True
    min_score: Optional[float] = None
    max_results_per_collection: Optional[int] = None
    max_total_results: Optional[int] = None


class CollectionManager:
    def __init__(self):
        self.collections: Dict[str, Collection] = {}
    
    def create_collection(self, config: CollectionConfig) -> Collection:
        if config.name in self.collections:
            raise ValueError(f"Collection '{config.name}' already exists")
        
        collection = Collection(config)
        self.collections[config.name] = collection
        return collection
    
    def get_collection(self, name: str) -> Collection:
        if name not in self.collections:
            raise ValueError(f"Collection '{name}' does not exist")
        return self.collections[name]
    
    def list_collections(self) -> List[str]:
        return list(self.collections.keys())
    
    def delete_collection(self, name: str):
        if name not in self.collections:
            raise ValueError(f"Collection '{name}' does not exist")
        del self.collections[name]
    
    def union_search(self, union_query: UnionQuery) -> UnionSearchResult:
        target_collections = union_query.collections or list(self.collections.keys())
        
        collection_results: Dict[str, CollectionSearchResult] = {}
        all_merged: List[SearchResult] = []
        all_geo_merged: List[GeoSearchResult] = []
        
        for name in target_collections:
            if name not in self.collections:
                continue
            
            collection = self.collections[name]
            
            if union_query.geo_query:
                result = collection.geo_search(
                    union_query.geo_query,
                    union_query.search_query
                )
                collection_results[name] = result
                
                if result.geo_results:
                    if union_query.max_results_per_collection:
                        geo_slice = result.geo_results[:union_query.max_results_per_collection]
                    else:
                        geo_slice = result.geo_results
                    
                    for gr in geo_slice:
                        if union_query.apply_collection_weights:
                            gr.score *= collection.weight
                        all_geo_merged.append(gr)
            else:
                if union_query.search_query:
                    result = collection.search(union_query.search_query)
                elif union_query.text_query:
                    result = collection.simple_search(union_query.text_query)
                else:
                    continue
                
                collection_results[name] = result
                
                if union_query.max_results_per_collection:
                    result_slice = result.results[:union_query.max_results_per_collection]
                else:
                    result_slice = result.results
                
                for r in result_slice:
                    if union_query.apply_collection_weights:
                        r.score *= collection.weight
                    all_merged.append(r)
        
        if union_query.min_score is not None:
            all_merged = [r for r in all_merged if r.score >= union_query.min_score]
            all_geo_merged = [r for r in all_geo_merged if r.score >= union_query.min_score]
        
        if union_query.merge_strategy == 'score':
            all_merged.sort(key=lambda r: r.score, reverse=True)
            all_geo_merged.sort(key=lambda r: r.score, reverse=True)
        
        if union_query.max_total_results:
            all_merged = all_merged[:union_query.max_total_results]
            all_geo_merged = all_geo_merged[:union_query.max_total_results]
        
        total_count = sum(cr.total_results for cr in collection_results.values())
        
        return UnionSearchResult(
            total_results=total_count,
            collections=collection_results,
            merged_results=all_merged,
            merged_geo_results=all_geo_merged if all_geo_merged else None
        )
