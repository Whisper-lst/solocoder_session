from typing import Dict, List, Set, Any, Optional
import math

from .index import InvertedIndex
from .types import RankingConfig


class Ranker:
    def __init__(self, inverted_index: InvertedIndex):
        self.inverted_index = inverted_index
    
    def _calculate_tf(self, term_freq: int, doc_length: int, avg_doc_length: float, config: RankingConfig) -> float:
        if config.use_bm25:
            numerator = term_freq * (config.bm25_k1 + 1)
            denominator = term_freq + config.bm25_k1 * (1 - config.bm25_b + config.bm25_b * (doc_length / avg_doc_length))
            return numerator / denominator if denominator > 0 else 0.0
        else:
            return math.sqrt(term_freq)
    
    def _calculate_idf(self, term: str, config: RankingConfig) -> float:
        doc_count = self.inverted_index.get_doc_count_for_term(term)
        total_docs = self.inverted_index.total_docs
        
        if total_docs == 0 or doc_count == 0:
            return 0.0
        
        if config.use_bm25:
            return math.log(1 + (total_docs - doc_count + 0.5) / (doc_count + 0.5))
        else:
            return math.log(total_docs / doc_count)
    
    def _calculate_proximity_score(self, doc_id: Any, terms: Set[str], config: RankingConfig) -> float:
        if config.proximity_boost <= 0 or len(terms) < 2:
            return 0.0
        
        doc_terms = self.inverted_index.doc_term_freq.get(doc_id, {})
        
        if not doc_terms:
            return 0.0
        
        matched_terms = [t for t in terms if t in doc_terms]
        if len(matched_terms) < 2:
            return 0.0
        
        return config.proximity_boost * (len(matched_terms) - 1) / (len(terms) - 1)
    
    def rank(
        self,
        doc_id: Any,
        query_terms: Set[str],
        original_terms: Set[str],
        config: RankingConfig
    ) -> tuple:
        if not query_terms:
            return 0.0, {}
        
        total_score = 0.0
        rank_details = {}
        
        matched_count = 0
        total_terms = len(original_terms)
        
        for term in query_terms:
            term_freq = self.inverted_index.get_term_freq_in_doc(doc_id, term)
            
            if term_freq == 0:
                continue
            
            matched_count += 1
            
            doc_length = self.inverted_index.get_doc_length(doc_id)
            avg_doc_length = self.inverted_index.avg_doc_length
            
            tf = self._calculate_tf(term_freq, doc_length, avg_doc_length, config)
            idf = self._calculate_idf(term, config)
            
            term_boost = config.get_term_boost(term)
            
            term_score = tf * config.tf_weight * idf * config.idf_weight * term_boost
            total_score += term_score
            
            rank_details[f'tf_{term}'] = tf
            rank_details[f'idf_{term}'] = idf
            rank_details[f'score_{term}'] = term_score
        
        if config.minimum_should_match > 0:
            min_match = int(total_terms * config.minimum_should_match) if total_terms > 0 else 0
            if matched_count < min_match:
                total_score = 0.0
        
        if config.coord_factor and total_terms > 0:
            coord_factor = matched_count / total_terms
            total_score *= coord_factor
            rank_details['coord_factor'] = coord_factor
        
        proximity_score = self._calculate_proximity_score(doc_id, query_terms, config)
        total_score += proximity_score
        rank_details['proximity_score'] = proximity_score
        
        rank_details['matched_terms'] = matched_count
        rank_details['total_terms'] = total_terms
        rank_details['final_score'] = total_score
        
        return total_score, rank_details
