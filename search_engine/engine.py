import re
from typing import Dict, List, Any, Optional, Set, Tuple

from .index import InvertedIndex
from .types import Document, SearchResult, SearchQuery, RankingConfig, SortConfig, GroupConfig
from .spell_checker import SpellChecker
from .synonym_manager import SynonymManager
from .ranking import Ranker
from .sorting import Sorter
from .grouping import Grouper


class SearchEngine:
    def __init__(
        self,
        spell_checker: Optional[SpellChecker] = None,
        synonym_manager: Optional[SynonymManager] = None,
        default_ranking_config: Optional[RankingConfig] = None
    ):
        self.inverted_index = InvertedIndex()
        self.documents: Dict[Any, Document] = {}
        self.spell_checker = spell_checker or SpellChecker()
        self.synonym_manager = synonym_manager or SynonymManager()
        self.default_ranking_config = default_ranking_config or RankingConfig()
        self.ranker = Ranker(self.inverted_index)
        self.sorter = Sorter()
        self.grouper = Grouper()
    
    def _tokenize(self, text: str) -> List[str]:
        text = text.lower()
        tokens = re.findall(r'\w+', text)
        return [token for token in tokens if len(token) > 1]
    
    def index_document(self, document: Document):
        if document.id in self.documents:
            raise ValueError(f"Document with id {document.id} already exists")
        
        self.documents[document.id] = document
        terms = self._tokenize(document.content)
        self.inverted_index.add_document(document.id, terms)
        
        for term in terms:
            self.spell_checker.add_word(term)
    
    def index_documents(self, documents: List[Document]):
        for doc in documents:
            self.index_document(doc)
    
    def update_document(self, document: Document):
        if document.id not in self.documents:
            raise ValueError(f"Document with id {document.id} does not exist")
        
        self.inverted_index.remove_document(document.id)
        del self.documents[document.id]
        self.index_document(document)
    
    def delete_document(self, doc_id: Any):
        if doc_id not in self.documents:
            raise ValueError(f"Document with id {doc_id} does not exist")
        
        self.inverted_index.remove_document(doc_id)
        del self.documents[doc_id]
    
    def _expand_query(self, query: str, include_synonyms: bool) -> Tuple[Set[str], Set[str]]:
        terms = set(self._tokenize(query))
        all_terms = set(terms)
        original_terms = set(terms)
        
        if include_synonyms:
            for term in terms:
                synonyms = self.synonym_manager.get_synonyms(term)
                all_terms.update(synonyms)
        
        return all_terms, original_terms
    
    def _correct_spelling(self, query: str) -> str:
        terms = self._tokenize(query)
        corrected_terms = []
        
        for term in terms:
            correction = self.spell_checker.correct(term)
            corrected_terms.append(correction)
        
        return ' '.join(corrected_terms)
    
    def _apply_filters(self, doc_ids: Set[Any], filters: Dict[str, Any]) -> Set[Any]:
        if not filters:
            return doc_ids
        
        filtered = set()
        for doc_id in doc_ids:
            doc = self.documents[doc_id]
            matches = True
            
            for key, value in filters.items():
                if key not in doc.fields:
                    matches = False
                    break
                
                if isinstance(value, (list, set)):
                    if doc.fields[key] not in value:
                        matches = False
                        break
                else:
                    if doc.fields[key] != value:
                        matches = False
                        break
            
            if matches:
                filtered.add(doc_id)
        
        return filtered
    
    def search(self, search_query: SearchQuery) -> Dict[str, Any]:
        query = search_query.query
        
        if search_query.spell_correction:
            query = self._correct_spelling(query)
        
        all_terms, original_terms = self._expand_query(
            query, 
            search_query.include_synonyms
        )
        
        matching_docs: Set[Any] = set()
        for term in all_terms:
            docs = self.inverted_index.get_docs_for_term(term)
            matching_docs.update(docs)
        
        matching_docs = self._apply_filters(matching_docs, search_query.filters)
        
        ranking_config = search_query.ranking_config or self.default_ranking_config
        results: List[SearchResult] = []
        
        for doc_id in matching_docs:
            doc = self.documents[doc_id]
            matched_terms = all_terms & set(self._tokenize(doc.content))
            
            score, rank_details = self.ranker.rank(
                doc_id, 
                all_terms, 
                original_terms, 
                ranking_config
            )
            
            result = SearchResult(
                document=doc,
                score=score,
                matched_terms=matched_terms,
                rank_details=rank_details
            )
            results.append(result)
        
        if search_query.sort_config:
            results = self.sorter.sort(results, search_query.sort_config)
        
        groups = None
        if search_query.group_config:
            groups = self.grouper.group(results, search_query.group_config)
        
        return {
            'query': query,
            'original_query': search_query.query,
            'results': results,
            'total_results': len(results),
            'groups': groups
        }
    
    def simple_search(
        self,
        query: str,
        include_synonyms: bool = True,
        spell_correction: bool = True,
        sort_by: Optional[str] = None,
        sort_ascending: bool = False,
        group_by: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        sort_config = None
        if sort_by:
            sort_config = SortConfig(
                field=sort_by,
                ascending=sort_ascending
            )
        
        group_config = None
        if group_by:
            group_config = GroupConfig(field=group_by)
        
        search_query = SearchQuery(
            query=query,
            include_synonyms=include_synonyms,
            spell_correction=spell_correction,
            sort_config=sort_config,
            group_config=group_config,
            filters=filters or {}
        )
        
        return self.search(search_query)
