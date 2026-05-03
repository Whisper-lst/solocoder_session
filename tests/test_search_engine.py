import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from search_engine import (
    SearchEngine,
    Document,
    SearchQuery,
    SpellChecker,
    SynonymManager,
    RankingConfig,
    SortConfig,
    GroupConfig,
    GeoPoint,
    GeoCalculator,
    GeoSearchQuery,
    CollectionManager,
    CollectionConfig,
    UnionQuery
)


class TestSpellChecker(unittest.TestCase):
    def setUp(self):
        self.spell_checker = SpellChecker()
        self.spell_checker.add_words(['python', 'programming', 'search', 'engine', 'development'])
    
    def test_correct_spelling(self):
        result = self.spell_checker.correct('pytho')
        self.assertEqual(result, 'python')
    
    def test_correct_word_unchanged(self):
        result = self.spell_checker.correct('python')
        self.assertEqual(result, 'python')
    
    def test_suggestions(self):
        suggestions = self.spell_checker.suggest('pythn', limit=3)
        self.assertIn('python', suggestions)
    
    def test_is_correct(self):
        self.assertTrue(self.spell_checker.is_correct('python'))
        self.assertFalse(self.spell_checker.is_correct('pytho'))


class TestSynonymManager(unittest.TestCase):
    def setUp(self):
        self.synonym_manager = SynonymManager()
        self.synonym_manager.add_synonyms(['python', 'python3', 'python programming'])
        self.synonym_manager.add_synonyms(['fast', 'quick', 'speedy'])
    
    def test_get_synonyms(self):
        synonyms = self.synonym_manager.get_synonyms('python')
        self.assertIn('python3', synonyms)
        self.assertIn('python programming', synonyms)
    
    def test_no_synonyms(self):
        synonyms = self.synonym_manager.get_synonyms('java')
        self.assertEqual(synonyms, set())
    
    def test_has_synonyms(self):
        self.assertTrue(self.synonym_manager.has_synonyms('fast'))
        self.assertFalse(self.synonym_manager.has_synonyms('java'))
    
    def test_merge_synonyms(self):
        self.synonym_manager.add_synonyms(['python3', 'py'])
        synonyms = self.synonym_manager.get_synonyms('python')
        self.assertIn('py', synonyms)
    
    def test_remove_synonym(self):
        self.synonym_manager.remove_synonym('quick')
        synonyms = self.synonym_manager.get_synonyms('fast')
        self.assertNotIn('quick', synonyms)


class TestSearchEngine(unittest.TestCase):
    def setUp(self):
        self.engine = SearchEngine()
        
        self.engine.synonym_manager.add_synonyms(['python', 'python3'])
        self.engine.synonym_manager.add_synonyms(['fast', 'quick'])
        
        documents = [
            Document(
                id=1,
                content="Python is a fast programming language for data science",
                fields={'category': 'programming', 'rating': 4.8, 'year': 2023}
            ),
            Document(
                id=2,
                content="Python3 is a programming language for web development",
                fields={'category': 'programming', 'rating': 4.5, 'year': 2024}
            ),
            Document(
                id=3,
                content="JavaScript is a quick language for frontend development",
                fields={'category': 'web', 'rating': 4.2, 'year': 2023}
            )
        ]
        
        self.engine.index_documents(documents)
    
    def test_basic_search(self):
        result = self.engine.simple_search('python')
        self.assertEqual(result['total_results'], 2)
        doc_ids = {r.document.id for r in result['results']}
        self.assertIn(1, doc_ids)
        self.assertIn(2, doc_ids)
    
    def test_spell_correction(self):
        result = self.engine.simple_search('pytho')
        self.assertEqual(result['total_results'], 2)
        self.assertEqual(result['query'], 'python')
    
    def test_synonym_search(self):
        result = self.engine.simple_search('quick', include_synonyms=True)
        self.assertEqual(result['total_results'], 2)
        doc_ids = {r.document.id for r in result['results']}
        self.assertIn(1, doc_ids)
        self.assertIn(3, doc_ids)
        self.assertNotIn(2, doc_ids)
    
    def test_no_synonym_search(self):
        result = self.engine.simple_search('quick', include_synonyms=False)
        self.assertEqual(result['total_results'], 1)
        doc_ids = {r.document.id for r in result['results']}
        self.assertIn(3, doc_ids)
        self.assertNotIn(1, doc_ids)
        self.assertNotIn(2, doc_ids)
    
    def test_search_with_filters(self):
        result = self.engine.simple_search('python', filters={'year': 2024})
        self.assertEqual(result['total_results'], 1)
        self.assertEqual(result['results'][0].document.id, 2)
    
    def test_sort_by_field(self):
        result = self.engine.simple_search(
            'programming',
            sort_by='rating',
            sort_ascending=False
        )
        self.assertEqual(result['total_results'], 2)
        self.assertGreater(
            result['results'][0].document.fields['rating'],
            result['results'][1].document.fields['rating']
        )
    
    def test_group_by_field(self):
        result = self.engine.simple_search(
            'language',
            group_by='category'
        )
        self.assertIsNotNone(result['groups'])
        self.assertEqual(len(result['groups']), 2)
        
        groups = {g.group_key: g for g in result['groups']}
        self.assertIn('programming', groups)
        self.assertIn('web', groups)
        self.assertEqual(groups['programming'].count, 2)
        self.assertEqual(groups['web'].count, 1)
    
    def test_custom_ranking(self):
        config = RankingConfig(
            tf_weight=2.0,
            idf_weight=0.5,
            use_bm25=True,
            bm25_k1=2.0,
            bm25_b=0.3
        )
        
        query = SearchQuery(
            query='python development',
            ranking_config=config
        )
        
        result = self.engine.search(query)
        self.assertGreater(result['total_results'], 0)
    
    def test_index_document_twice(self):
        with self.assertRaises(ValueError):
            self.engine.index_document(Document(
                id=1,
                content="Duplicate",
                fields={}
            ))
    
    def test_update_document(self):
        self.engine.update_document(Document(
            id=1,
            content="Updated content about machine learning",
            fields={'category': 'ai', 'rating': 5.0, 'year': 2024}
        ))
        
        result = self.engine.simple_search('machine learning')
        self.assertEqual(result['total_results'], 1)
        self.assertEqual(result['results'][0].document.fields['category'], 'ai')
    
    def test_delete_document(self):
        self.engine.delete_document(1)
        result = self.engine.simple_search('python')
        self.assertEqual(result['total_results'], 1)
    
    def test_delete_nonexistent(self):
        with self.assertRaises(ValueError):
            self.engine.delete_document(999)
    
    def test_rank_details(self):
        result = self.engine.simple_search('python')
        self.assertGreater(result['total_results'], 0)
        
        for r in result['results']:
            self.assertIn('final_score', r.rank_details)
            self.assertIn('matched_terms', r.rank_details)
            self.assertGreater(r.rank_details['final_score'], 0)


class TestAdvancedFeatures(unittest.TestCase):
    def setUp(self):
        self.engine = SearchEngine()
        
        documents = [
            Document(
                id=1,
                content="Python programming for data science and machine learning",
                fields={'author': 'Alice', 'category': 'programming', 'views': 1000}
            ),
            Document(
                id=2,
                content="Python web development with Django framework",
                fields={'author': 'Alice', 'category': 'web', 'views': 500}
            ),
            Document(
                id=3,
                content="JavaScript programming for frontend development",
                fields={'author': 'Bob', 'category': 'web', 'views': 800}
            ),
            Document(
                id=4,
                content="Machine learning algorithms and data analysis",
                fields={'author': 'Bob', 'category': 'ai', 'views': 1200}
            )
        ]
        
        self.engine.index_documents(documents)
    
    def test_distinct_grouping(self):
        config = GroupConfig(
            field='author',
            distinct=True,
            distinct_fields=['author']
        )
        
        query = SearchQuery(
            query='programming',
            group_config=config
        )
        
        result = self.engine.search(query)
        self.assertIsNotNone(result['groups'])
    
    def test_multiple_sort(self):
        config = SortConfig(
            field='views',
            ascending=False,
            secondary_field='author',
            secondary_ascending=True
        )
        
        query = SearchQuery(
            query='development',
            sort_config=config
        )
        
        result = self.engine.search(query)
        self.assertGreater(result['total_results'], 0)
        
        if len(result['results']) > 1:
            views_first = result['results'][0].document.fields['views']
            views_second = result['results'][1].document.fields['views']
            self.assertGreaterEqual(views_first, views_second)
    
    def test_coord_factor(self):
        config = RankingConfig(
            coord_factor=True,
            minimum_should_match=0.5
        )
        
        query = SearchQuery(
            query='python programming web',
            ranking_config=config
        )
        
        result = self.engine.search(query)
        self.assertGreater(result['total_results'], 0)
        
        for r in result['results']:
            self.assertIn('coord_factor', r.rank_details)


class TestUnicodeSorting(unittest.TestCase):
    def setUp(self):
        self.engine = SearchEngine()
        
        documents = [
            Document(
                id=1,
                content="中文文档 document",
                fields={'name': '张三', 'value': 10}
            ),
            Document(
                id=2,
                content="日本語ドキュメント document",
                fields={'name': '山田', 'value': 20}
            ),
            Document(
                id=3,
                content="한국어 문서 document",
                fields={'name': '김씨', 'value': 30}
            ),
            Document(
                id=4,
                content="Arabic document",
                fields={'name': 'أحمد', 'value': 40}
            ),
            Document(
                id=5,
                content="Emoji document",
                fields={'name': '🎉', 'value': 50}
            )
        ]
        
        self.engine.index_documents(documents)
    
    def test_unicode_ascending_sort(self):
        result = self.engine.simple_search(
            query='document',
            sort_by='name',
            sort_ascending=True
        )
        
        self.assertEqual(result['total_results'], 5)
        names = [r.document.fields['name'] for r in result['results']]
        self.assertEqual(len(names), 5)
    
    def test_unicode_descending_sort(self):
        result = self.engine.simple_search(
            query='document',
            sort_by='name',
            sort_ascending=False
        )
        
        self.assertEqual(result['total_results'], 5)
        names_asc = [r.document.fields['name'] for r in result['results']]
        
        result2 = self.engine.simple_search(
            query='document',
            sort_by='name',
            sort_ascending=True
        )
        names_desc = [r.document.fields['name'] for r in result2['results']]
        
        self.assertEqual(names_asc, list(reversed(names_desc)))
    
    def test_unicode_mixed_sort(self):
        result = self.engine.simple_search(
            query='document',
            sort_by='value',
            sort_ascending=False
        )
        
        self.assertEqual(result['total_results'], 5)
        values = [r.document.fields['value'] for r in result['results']]
        
        for i in range(len(values) - 1):
            self.assertGreaterEqual(values[i], values[i + 1])
    
    def test_chinese_sorting(self):
        engine = SearchEngine()
        docs = [
            Document(id=1, content="文档1 test", fields={'name': '李四'}),
            Document(id=2, content="文档2 test", fields={'name': '张三'}),
            Document(id=3, content="文档3 test", fields={'name': '王五'}),
        ]
        engine.index_documents(docs)
        
        result = engine.simple_search(
            query='test',
            sort_by='name',
            sort_ascending=True
        )
        
        self.assertEqual(result['total_results'], 3)
        names = [r.document.fields['name'] for r in result['results']]
        
        result_desc = engine.simple_search(
            query='test',
            sort_by='name',
            sort_ascending=False
        )
        names_desc = [r.document.fields['name'] for r in result_desc['results']]
        
        self.assertEqual(names, list(reversed(names_desc)))


class TestGeoPoint(unittest.TestCase):
    def test_valid_geopoint(self):
        point = GeoPoint(40.7128, -74.0060)
        self.assertEqual(point.latitude, 40.7128)
        self.assertEqual(point.longitude, -74.0060)
    
    def test_invalid_latitude(self):
        with self.assertRaises(ValueError):
            GeoPoint(100, 0)
        with self.assertRaises(ValueError):
            GeoPoint(-100, 0)
    
    def test_invalid_longitude(self):
        with self.assertRaises(ValueError):
            GeoPoint(0, 200)
        with self.assertRaises(ValueError):
            GeoPoint(0, -200)
    
    def test_to_tuple(self):
        point = GeoPoint(40.7128, -74.0060)
        self.assertEqual(point.to_tuple(), (40.7128, -74.0060))
    
    def test_from_tuple(self):
        point = GeoPoint.from_tuple((40.7128, -74.0060))
        self.assertEqual(point.latitude, 40.7128)
        self.assertEqual(point.longitude, -74.0060)


class TestGeoCalculator(unittest.TestCase):
    def test_distance_km(self):
        new_york = GeoPoint(40.7128, -74.0060)
        london = GeoPoint(51.5074, -0.1278)
        
        distance = GeoCalculator.haversine_distance(new_york, london)
        self.assertGreater(distance, 5500)
        self.assertLess(distance, 5600)
    
    def test_distance_miles(self):
        new_york = GeoPoint(40.7128, -74.0060)
        london = GeoPoint(51.5074, -0.1278)
        
        distance_km = GeoCalculator.haversine_distance(new_york, london)
        distance_mi = GeoCalculator.haversine_distance(new_york, london, 'mi')
        
        self.assertAlmostEqual(distance_km, distance_mi * 1.60934, delta=1)
    
    def test_is_within_radius(self):
        center = GeoPoint(40.7128, -74.0060)
        near = GeoPoint(40.7138, -74.0070)
        far = GeoPoint(51.5074, -0.1278)
        
        self.assertTrue(GeoCalculator.is_within_radius(center, near, 10, 'km'))
        self.assertFalse(GeoCalculator.is_within_radius(center, far, 100, 'km'))
    
    def test_bounding_box(self):
        center = GeoPoint(40.7128, -74.0060)
        bbox = GeoCalculator.get_bounding_box(center, 10, 'km')
        
        min_lat, min_lon, max_lat, max_lon = bbox
        
        self.assertLess(min_lat, center.latitude)
        self.assertGreater(max_lat, center.latitude)
        self.assertLess(min_lon, center.longitude)
        self.assertGreater(max_lon, center.longitude)


class TestGeoSearch(unittest.TestCase):
    def setUp(self):
        self.manager = CollectionManager()
        
        config = CollectionConfig(
            name='stores',
            enable_geo_search=True,
            geo_field='location'
        )
        self.collection = self.manager.create_collection(config)
        
        docs = [
            Document(
                id=1,
                content="New York Store electronics and gadgets",
                fields={'name': 'NY Store', 'type': 'electronics'}
            ),
            Document(
                id=2,
                content="Boston Store clothing and fashion",
                fields={'name': 'Boston Store', 'type': 'clothing'}
            ),
            Document(
                id=3,
                content="Chicago Store books and media",
                fields={'name': 'Chicago Store', 'type': 'books'}
            )
        ]
        
        locations = {
            1: GeoPoint(40.7128, -74.0060),
            2: GeoPoint(42.3601, -71.0589),
            3: GeoPoint(41.8781, -87.6298)
        }
        
        for doc in docs:
            self.collection.index_document(doc, locations[doc.id])
    
    def test_geo_search_within_radius(self):
        center = GeoPoint(40.7128, -74.0060)
        
        geo_query = GeoSearchQuery(
            center=center,
            radius=200,
            unit='km'
        )
        
        result = self.collection.geo_search(geo_query)
        
        self.assertEqual(result.total_results, 1)
        self.assertEqual(result.geo_results[0].document.id, 1)
    
    def test_geo_search_large_radius(self):
        center = GeoPoint(40.7128, -74.0060)
        
        geo_query = GeoSearchQuery(
            center=center,
            radius=500,
            unit='km'
        )
        
        result = self.collection.geo_search(geo_query)
        
        self.assertEqual(result.total_results, 2)
        doc_ids = {gr.document.id for gr in result.geo_results}
        self.assertIn(1, doc_ids)
        self.assertIn(2, doc_ids)
        self.assertNotIn(3, doc_ids)
    
    def test_geo_search_sorted_by_distance(self):
        center = GeoPoint(41.0, -75.0)
        
        geo_query = GeoSearchQuery(
            center=center,
            radius=1000,
            unit='km',
            sort_by_distance=True,
            ascending=True
        )
        
        result = self.collection.geo_search(geo_query)
        
        self.assertGreaterEqual(result.total_results, 2)
        
        for i in range(len(result.geo_results) - 1):
            self.assertLessEqual(
                result.geo_results[i].distance,
                result.geo_results[i + 1].distance
            )
    
    def test_geo_search_with_text_filter(self):
        center = GeoPoint(40.7128, -74.0060)
        
        geo_query = GeoSearchQuery(
            center=center,
            radius=1000,
            unit='km'
        )
        
        from search_engine import SearchQuery
        text_query = SearchQuery(
            query='electronics',
            spell_correction=False
        )
        
        result = self.collection.geo_search(geo_query, text_query)
        
        self.assertEqual(result.total_results, 1)
        self.assertEqual(result.geo_results[0].document.id, 1)
    
    def test_geo_search_with_min_distance(self):
        center = GeoPoint(40.7128, -74.0060)
        
        geo_query = GeoSearchQuery(
            center=center,
            radius=500,
            unit='km',
            min_distance=100
        )
        
        result = self.collection.geo_search(geo_query)
        
        for gr in result.geo_results:
            self.assertGreaterEqual(gr.distance, 100)
        
        doc_ids = {gr.document.id for gr in result.geo_results}
        self.assertNotIn(1, doc_ids)
        self.assertIn(2, doc_ids)


class TestUnionSearch(unittest.TestCase):
    def setUp(self):
        self.manager = CollectionManager()
        
        config1 = CollectionConfig(
            name='products',
            collection_weight=1.0
        )
        config2 = CollectionConfig(
            name='articles',
            collection_weight=0.8
        )
        
        self.products = self.manager.create_collection(config1)
        self.articles = self.manager.create_collection(config2)
        
        products = [
            Document(
                id=1,
                content="Python programming book for beginners",
                fields={'category': 'books', 'price': 29.99}
            ),
            Document(
                id=2,
                content="JavaScript programming course",
                fields={'category': 'courses', 'price': 99.99}
            )
        ]
        
        articles = [
            Document(
                id=101,
                content="Python programming best practices guide",
                fields={'author': 'John', 'views': 1000}
            ),
            Document(
                id=102,
                content="Machine learning with Python tutorial",
                fields={'author': 'Jane', 'views': 2000}
            ),
            Document(
                id=103,
                content="Java programming basics",
                fields={'author': 'Bob', 'views': 500}
            )
        ]
        
        self.products.index_documents(products)
        self.articles.index_documents(articles)
    
    def test_list_collections(self):
        collections = self.manager.list_collections()
        self.assertIn('products', collections)
        self.assertIn('articles', collections)
        self.assertEqual(len(collections), 2)
    
    def test_get_collection(self):
        collection = self.manager.get_collection('products')
        self.assertEqual(collection.name, 'products')
    
    def test_get_nonexistent_collection(self):
        with self.assertRaises(ValueError):
            self.manager.get_collection('nonexistent')
    
    def test_union_search_across_collections(self):
        union_query = UnionQuery(
            text_query='python programming'
        )
        
        result = self.manager.union_search(union_query)
        
        self.assertGreater(result.total_results, 0)
        self.assertIn('products', result.collections)
        self.assertIn('articles', result.collections)
        
        self.assertGreater(len(result.merged_results), 0)
    
    def test_union_search_specific_collections(self):
        union_query = UnionQuery(
            text_query='python',
            collections=['articles']
        )
        
        result = self.manager.union_search(union_query)
        
        self.assertIn('articles', result.collections)
        self.assertNotIn('products', result.collections)
    
    def test_union_search_with_limits(self):
        union_query = UnionQuery(
            text_query='python',
            max_results_per_collection=1,
            max_total_results=2
        )
        
        result = self.manager.union_search(union_query)
        
        self.assertLessEqual(len(result.merged_results), 2)
    
    def test_create_duplicate_collection(self):
        with self.assertRaises(ValueError):
            self.manager.create_collection(CollectionConfig(name='products'))
    
    def test_delete_collection(self):
        self.manager.delete_collection('articles')
        
        collections = self.manager.list_collections()
        self.assertNotIn('articles', collections)
        self.assertIn('products', collections)


class TestCollectionWeight(unittest.TestCase):
    def test_collection_weights(self):
        manager = CollectionManager()
        
        config1 = CollectionConfig(name='high_weight', collection_weight=2.0)
        config2 = CollectionConfig(name='low_weight', collection_weight=0.5)
        
        col1 = manager.create_collection(config1)
        col2 = manager.create_collection(config2)
        
        doc1 = Document(id=1, content="test document", fields={})
        doc2 = Document(id=2, content="test document", fields={})
        
        col1.index_document(doc1)
        col2.index_document(doc2)
        
        union_query = UnionQuery(
            text_query='test',
            apply_collection_weights=True
        )
        
        result = manager.union_search(union_query)
        
        col1_score = result.collections['high_weight'].results[0].score
        col2_score = result.collections['low_weight'].results[0].score
        
        self.assertGreater(col1_score, col2_score)


if __name__ == '__main__':
    unittest.main(verbosity=2)
