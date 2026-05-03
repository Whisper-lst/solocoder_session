from typing import Dict, List, Set, Optional
from collections import defaultdict


class SpellChecker:
    def __init__(self, max_edit_distance: int = 2):
        self.max_edit_distance = max_edit_distance
        self.word_freq: Dict[str, int] = defaultdict(int)
        self.total_words: int = 0
    
    def add_word(self, word: str, count: int = 1):
        word = word.lower()
        self.word_freq[word] += count
        self.total_words += count
    
    def add_words(self, words: List[str]):
        for word in words:
            self.add_word(word)
    
    def _edits1(self, word: str) -> Set[str]:
        letters = 'abcdefghijklmnopqrstuvwxyz'
        splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        deletes = [L + R[1:] for L, R in splits if R]
        transposes = [L + R[1] + R[0] + R[2:] for L, R in splits if len(R) > 1]
        replaces = [L + c + R[1:] for L, R in splits if R for c in letters]
        inserts = [L + c + R for L, R in splits for c in letters]
        return set(deletes + transposes + replaces + inserts)
    
    def _edits2(self, word: str) -> Set[str]:
        return set(e2 for e1 in self._edits1(word) for e2 in self._edits1(e1))
    
    def _known(self, words: Set[str]) -> Set[str]:
        return set(w for w in words if w in self.word_freq)
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def candidates(self, word: str) -> List[str]:
        word = word.lower()
        
        if word in self.word_freq:
            return [word]
        
        candidates_set = set()
        
        edits1 = self._edits1(word)
        known_edits1 = self._known(edits1)
        if known_edits1:
            candidates_set.update(known_edits1)
        
        if self.max_edit_distance >= 2 and not candidates_set:
            edits2 = self._edits2(word)
            known_edits2 = self._known(edits2)
            if known_edits2:
                candidates_set.update(known_edits2)
        
        candidates_list = list(candidates_set)
        candidates_list.sort(key=lambda w: (
            self._levenshtein_distance(word, w),
            -self.word_freq[w]
        ))
        
        return candidates_list
    
    def correct(self, word: str) -> str:
        candidates = self.candidates(word)
        return candidates[0] if candidates else word
    
    def suggest(self, word: str, limit: int = 5) -> List[str]:
        candidates = self.candidates(word)
        return candidates[:limit]
    
    def is_correct(self, word: str) -> bool:
        return word.lower() in self.word_freq
