from typing import Dict, List, Any, Optional, Set
from collections import defaultdict

from .types import SearchResult, GroupConfig, GroupResult


class Grouper:
    def group(self, results: List[SearchResult], config: GroupConfig) -> List[GroupResult]:
        if not results:
            return []
        
        if config.should_distinct():
            results = self._apply_distinct(results, config)
        
        groups: Dict[Any, List[SearchResult]] = defaultdict(list)
        
        for result in results:
            group_key = self._get_group_key(result, config)
            groups[group_key].append(result)
        
        if config.max_per_group:
            for key in groups:
                groups[key] = groups[key][:config.max_per_group]
        
        group_results: List[GroupResult] = []
        for key, group_items in groups.items():
            if not group_items:
                continue
            
            scores = [item.score for item in group_items]
            max_score = max(scores) if scores else 0.0
            avg_score = sum(scores) / len(scores) if scores else 0.0
            
            group_result = GroupResult(
                group_key=key,
                results=group_items,
                count=len(group_items),
                max_score=max_score,
                avg_score=avg_score
            )
            group_results.append(group_result)
        
        group_results = self._sort_groups(group_results, config)
        
        return group_results
    
    def _get_group_key(self, result: SearchResult, config: GroupConfig) -> Any:
        field = config.field
        
        if field == '_score':
            score = result.score
            return round(score, 1)
        
        if field == '_id':
            return result.document.id
        
        if field in result.document.fields:
            return result.document.fields[field]
        
        if config.include_missing:
            return config.missing_group_name
        
        return None
    
    def _apply_distinct(self, results: List[SearchResult], config: GroupConfig) -> List[SearchResult]:
        if not config.distinct_fields:
            return results
        
        seen = set()
        distinct_results = []
        
        for result in results:
            key_parts = []
            for field in config.distinct_fields:
                if field == '_id':
                    key_parts.append(str(result.document.id))
                elif field == '_score':
                    key_parts.append(str(round(result.score, 6)))
                else:
                    key_parts.append(str(result.document.fields.get(field, '')))
            
            key = tuple(key_parts)
            
            if key not in seen:
                seen.add(key)
                distinct_results.append(result)
        
        return distinct_results
    
    def _sort_groups(self, groups: List[GroupResult], config: GroupConfig) -> List[GroupResult]:
        sort_by = config.sort_groups_by
        
        def sort_key(group: GroupResult) -> tuple:
            if sort_by == 'count':
                return group.count
            elif sort_by == 'max_score':
                return group.max_score
            elif sort_by == 'avg_score':
                return group.avg_score
            elif sort_by == 'key':
                if isinstance(group.group_key, str):
                    return group.group_key.lower()
                return group.group_key
            else:
                return group.count
        
        reverse = not config.sort_groups_ascending
        return sorted(groups, key=sort_key, reverse=reverse)
    
    def get_distinct_values(
        self, 
        results: List[SearchResult], 
        field: str
    ) -> Dict[Any, int]:
        value_counts: Dict[Any, int] = defaultdict(int)
        
        for result in results:
            if field == '_score':
                value = round(result.score, 1)
            elif field == '_id':
                value = result.document.id
            else:
                value = result.document.fields.get(field)
            
            value_counts[value] += 1
        
        return dict(value_counts)
