from typing import Dict, List, Set, Optional
from collections import defaultdict


class SynonymManager:
    def __init__(self):
        self.synonym_groups: Dict[str, Set[str]] = defaultdict(set)
        self.word_to_groups: Dict[str, Set[str]] = defaultdict(set)
    
    def add_synonyms(self, words: List[str]):
        if len(words) < 2:
            raise ValueError("At least 2 words are required to create a synonym group")
        
        words = [w.lower() for w in words]
        
        group_key = ','.join(sorted(words))
        
        existing_groups = set()
        for word in words:
            if word in self.word_to_groups:
                existing_groups.update(self.word_to_groups[word])
        
        if existing_groups:
            merged_words = set(words)
            for group in existing_groups:
                merged_words.update(self.synonym_groups[group])
                del self.synonym_groups[group]
            
            merged_words_list = list(merged_words)
            merged_group_key = ','.join(sorted(merged_words_list))
            
            self.synonym_groups[merged_group_key] = set(merged_words_list)
            for word in merged_words_list:
                self.word_to_groups[word] = {merged_group_key}
        else:
            self.synonym_groups[group_key] = set(words)
            for word in words:
                self.word_to_groups[word] = {group_key}
    
    def get_synonyms(self, word: str) -> Set[str]:
        word = word.lower()
        
        if word not in self.word_to_groups:
            return set()
        
        synonyms = set()
        for group_key in self.word_to_groups[word]:
            group_synonyms = self.synonym_groups[group_key].copy()
            group_synonyms.discard(word)
            synonyms.update(group_synonyms)
        
        return synonyms
    
    def has_synonyms(self, word: str) -> bool:
        return word.lower() in self.word_to_groups
    
    def get_all_synonym_groups(self) -> List[Set[str]]:
        return [group.copy() for group in self.synonym_groups.values()]
    
    def remove_synonym(self, word: str):
        word = word.lower()
        
        if word not in self.word_to_groups:
            return
        
        groups_to_update = self.word_to_groups[word].copy()
        
        for group_key in groups_to_update:
            group = self.synonym_groups[group_key]
            group.discard(word)
            
            if len(group) < 2:
                del self.synonym_groups[group_key]
                for w in list(group):
                    self.word_to_groups[w].discard(group_key)
                    if not self.word_to_groups[w]:
                        del self.word_to_groups[w]
            else:
                new_group_key = ','.join(sorted(group))
                if new_group_key != group_key:
                    del self.synonym_groups[group_key]
                    self.synonym_groups[new_group_key] = group
                    for w in group:
                        self.word_to_groups[w].discard(group_key)
                        self.word_to_groups[w].add(new_group_key)
        
        self.word_to_groups[word].clear()
        if not self.word_to_groups[word]:
            del self.word_to_groups[word]
    
    def clear(self):
        self.synonym_groups.clear()
        self.word_to_groups.clear()
