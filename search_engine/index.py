from typing import Dict, List, Any, Set
from collections import defaultdict


class InvertedIndex:
    def __init__(self):
        self.term_to_docs: Dict[str, Set[Any]] = defaultdict(set)
        self.doc_term_freq: Dict[Any, Dict[str, int]] = defaultdict(dict)
        self.term_freq: Dict[str, int] = defaultdict(int)
        self.doc_length: Dict[Any, int] = {}
        self.total_docs: int = 0
        self.avg_doc_length: float = 0.0
    
    def add_document(self, doc_id: Any, terms: List[str]):
        self.total_docs += 1
        doc_len = len(terms)
        self.doc_length[doc_id] = doc_len
        
        term_freq = defaultdict(int)
        for term in terms:
            term_freq[term] += 1
            self.term_to_docs[term].add(doc_id)
            self.term_freq[term] += 1
        
        self.doc_term_freq[doc_id] = dict(term_freq)
        self._update_avg_length()
    
    def remove_document(self, doc_id: Any):
        if doc_id not in self.doc_term_freq:
            return
        
        term_freq = self.doc_term_freq[doc_id]
        
        for term, freq in term_freq.items():
            self.term_to_docs[term].discard(doc_id)
            self.term_freq[term] -= freq
            
            if len(self.term_to_docs[term]) == 0:
                del self.term_to_docs[term]
            if self.term_freq[term] <= 0:
                del self.term_freq[term]
        
        del self.doc_term_freq[doc_id]
        del self.doc_length[doc_id]
        self.total_docs -= 1
        
        self._update_avg_length()
    
    def _update_avg_length(self):
        if self.total_docs > 0:
            total_len = sum(self.doc_length.values())
            self.avg_doc_length = total_len / self.total_docs
        else:
            self.avg_doc_length = 0.0
    
    def get_docs_for_term(self, term: str) -> Set[Any]:
        return self.term_to_docs.get(term, set())
    
    def get_term_freq_in_doc(self, doc_id: Any, term: str) -> int:
        return self.doc_term_freq.get(doc_id, {}).get(term, 0)
    
    def get_doc_count_for_term(self, term: str) -> int:
        return len(self.term_to_docs.get(term, set()))
    
    def get_doc_length(self, doc_id: Any) -> int:
        return self.doc_length.get(doc_id, 0)
