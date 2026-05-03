from typing import List, Any, Optional
from functools import cmp_to_key

from .types import SearchResult, SortConfig


class Sorter:
    def sort(self, results: List[SearchResult], config: SortConfig) -> List[SearchResult]:
        if not results:
            return results
        
        def compare(a: SearchResult, b: SearchResult) -> int:
            a_primary = self._get_field_value(a, config.field)
            b_primary = self._get_field_value(b, config.field)
            
            a_primary_key = self._to_sortable(a_primary, config.missing_last)
            b_primary_key = self._to_sortable(b_primary, config.missing_last)
            
            cmp_result = self._compare_keys(a_primary_key, b_primary_key)
            if cmp_result != 0:
                return cmp_result if config.ascending else -cmp_result
            
            a_secondary = self._get_field_value(a, config.secondary_field)
            b_secondary = self._get_field_value(b, config.secondary_field)
            
            a_secondary_key = self._to_sortable(a_secondary, config.missing_last)
            b_secondary_key = self._to_sortable(b_secondary, config.missing_last)
            
            cmp_result = self._compare_keys(a_secondary_key, b_secondary_key)
            return cmp_result if config.secondary_ascending else -cmp_result
        
        return sorted(results, key=cmp_to_key(compare))
    
    def _compare_keys(self, a: tuple, b: tuple) -> int:
        a_flag, a_value = a
        b_flag, b_value = b
        
        if a_flag != b_flag:
            return -1 if a_flag < b_flag else 1
        
        if a_value is None and b_value is None:
            return 0
        if a_value is None:
            return -1
        if b_value is None:
            return 1
        
        try:
            if a_value < b_value:
                return -1
            elif a_value > b_value:
                return 1
            else:
                return 0
        except TypeError:
            str_a = str(a_value)
            str_b = str(b_value)
            if str_a < str_b:
                return -1
            elif str_a > str_b:
                return 1
            else:
                return 0
    
    def _get_field_value(self, result: SearchResult, field: Optional[str]) -> Any:
        if field is None:
            return result.score
        
        if field == '_score':
            return result.score
        
        if field == '_id':
            return result.document.id
        
        return result.document.fields.get(field)
    
    def _to_sortable(self, value: Any, missing_last: bool) -> tuple:
        if value is None:
            return (1 if missing_last else -1, None)
        
        if isinstance(value, (int, float)):
            return (0, value)
        elif isinstance(value, str):
            return (0, value.lower())
        else:
            return (0, value)
    
    def sort_by_score(self, results: List[SearchResult], ascending: bool = False) -> List[SearchResult]:
        config = SortConfig(ascending=ascending)
        return self.sort(results, config)
    
    def sort_by_field(
        self, 
        results: List[SearchResult], 
        field: str, 
        ascending: bool = False,
        missing_last: bool = True
    ) -> List[SearchResult]:
        config = SortConfig(
            field=field,
            ascending=ascending,
            missing_last=missing_last
        )
        return self.sort(results, config)
    
    def sort_by_multiple(
        self,
        results: List[SearchResult],
        primary_field: str,
        secondary_field: str,
        primary_ascending: bool = False,
        secondary_ascending: bool = False
    ) -> List[SearchResult]:
        config = SortConfig(
            field=primary_field,
            ascending=primary_ascending,
            secondary_field=secondary_field,
            secondary_ascending=secondary_ascending
        )
        return self.sort(results, config)
