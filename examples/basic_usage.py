import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from search_engine import (
    SearchEngine,
    Document,
    SearchQuery,
    RankingConfig,
    SortConfig,
    GroupConfig
)


def main():
    engine = SearchEngine()
    
    engine.synonym_manager.add_synonyms(['python', 'python3', 'python programming'])
    engine.synonym_manager.add_synonyms(['fast', 'quick', 'speedy'])
    engine.synonym_manager.add_synonyms(['search', 'find', 'lookup'])
    
    documents = [
        Document(
            id=1,
            content="Python is a fast and powerful programming language for data science and machine learning",
            fields={
                'category': 'programming',
                'language': 'python',
                'rating': 4.8,
                'year': 2023,
                'author': 'Alice Smith'
            }
        ),
        Document(
            id=2,
            content="Python3 provides modern features for web development and API creation",
            fields={
                'category': 'programming',
                'language': 'python',
                'rating': 4.5,
                'year': 2024,
                'author': 'Bob Johnson'
            }
        ),
        Document(
            id=3,
            content="JavaScript is a quick language for frontend web development and user interfaces",
            fields={
                'category': 'programming',
                'language': 'javascript',
                'rating': 4.2,
                'year': 2023,
                'author': 'Alice Smith'
            }
        ),
        Document(
            id=4,
            content="Learn how to find information efficiently with advanced search techniques",
            fields={
                'category': 'tutorial',
                'language': 'english',
                'rating': 4.9,
                'year': 2024,
                'author': 'Charlie Brown'
            }
        ),
        Document(
            id=5,
            content="Machine learning algorithms help in speedy data processing and pattern recognition",
            fields={
                'category': 'ai',
                'language': 'python',
                'rating': 4.7,
                'year': 2023,
                'author': 'Bob Johnson'
            }
        )
    ]
    
    engine.index_documents(documents)
    print(f"Indexed {len(documents)} documents successfully!")
    print("=" * 60)
    
    print("\n1. Basic Search:")
    result = engine.simple_search("python")
    print(f"Query: 'python'")
    print(f"Total results: {result['total_results']}")
    for r in result['results'][:3]:
        print(f"  - ID: {r.document.id}, Score: {r.score:.4f}")
        print(f"    Content: {r.document.content[:50]}...")
    
    print("\n" + "=" * 60)
    print("\n2. Spell Correction:")
    result = engine.simple_search("pytho")
    print(f"Query: 'pytho' (with typo)")
    print(f"Corrected query: '{result['query']}'")
    print(f"Total results: {result['total_results']}")
    for r in result['results'][:3]:
        print(f"  - ID: {r.document.id}, Score: {r.score:.4f}")
    
    print("\n" + "=" * 60)
    print("\n3. Synonym Search:")
    result = engine.simple_search("quick programming", include_synonyms=True)
    print(f"Query: 'quick programming'")
    print(f"Total results: {result['total_results']}")
    for r in result['results'][:3]:
        print(f"  - ID: {r.document.id}, Score: {r.score:.4f}")
        print(f"    Matched terms: {r.matched_terms}")
    
    print("\n" + "=" * 60)
    print("\n4. Custom Ranking (BM25 with custom weights):")
    custom_config = RankingConfig(
        tf_weight=1.5,
        idf_weight=1.2,
        use_bm25=True,
        bm25_k1=1.5,
        bm25_b=0.5
    )
    
    search_query = SearchQuery(
        query="python development",
        ranking_config=custom_config
    )
    
    result = engine.search(search_query)
    print(f"Query: 'python development'")
    print(f"Total results: {result['total_results']}")
    for r in result['results']:
        print(f"  - ID: {r.document.id}, Score: {r.score:.4f}")
        print(f"    Details: {r.rank_details}")
    
    print("\n" + "=" * 60)
    print("\n5. Dynamic Sorting (by rating descending):")
    result = engine.simple_search(
        query="programming",
        sort_by="rating",
        sort_ascending=False
    )
    print(f"Query: 'programming' sorted by rating")
    print(f"Total results: {result['total_results']}")
    for r in result['results']:
        rating = r.document.fields.get('rating', 'N/A')
        print(f"  - ID: {r.document.id}, Rating: {rating}, Score: {r.score:.4f}")
    
    print("\n" + "=" * 60)
    print("\n6. Grouping Results (by category):")
    result = engine.simple_search(
        query="language",
        group_by="category"
    )
    print(f"Query: 'language' grouped by category")
    print(f"Total results: {result['total_results']}")
    
    if result['groups']:
        for group in result['groups']:
            print(f"\n  Group: '{group.group_key}'")
            print(f"    Count: {group.count}, Max Score: {group.max_score:.4f}, Avg Score: {group.avg_score:.4f}")
            for r in group.results:
                print(f"      - ID: {r.document.id}")
    
    print("\n" + "=" * 60)
    print("\n7. Filtering Results:")
    result = engine.simple_search(
        query="python",
        filters={'year': 2024}
    )
    print(f"Query: 'python' filtered by year=2024")
    print(f"Total results: {result['total_results']}")
    for r in result['results']:
        year = r.document.fields.get('year', 'N/A')
        print(f"  - ID: {r.document.id}, Year: {year}")
    
    print("\n" + "=" * 60)
    print("\n8. Combined Features (All together):")
    complex_query = SearchQuery(
        query="fast devlopment",
        include_synonyms=True,
        spell_correction=True,
        ranking_config=RankingConfig(
            use_bm25=True,
            bm25_k1=1.5,
            bm25_b=0.6
        ),
        sort_config=SortConfig(
            field="rating",
            ascending=False
        ),
        group_config=GroupConfig(
            field="author",
            max_per_group=2
        ),
        filters={'year': [2023, 2024]}
    )
    
    result = engine.search(complex_query)
    print(f"Original query: '{result['original_query']}'")
    print(f"Corrected query: '{result['query']}'")
    print(f"Total results: {result['total_results']}")
    
    if result['groups']:
        for group in result['groups']:
            print(f"\n  Author Group: '{group.group_key}'")
            print(f"    Count: {group.count}")
            for r in group.results:
                rating = r.document.fields.get('rating', 'N/A')
                print(f"      - ID: {r.document.id}, Rating: {rating}, Score: {r.score:.4f}")
    
    print("\n" + "=" * 60)
    print("\nSearch Engine demo completed!")


if __name__ == "__main__":
    main()
