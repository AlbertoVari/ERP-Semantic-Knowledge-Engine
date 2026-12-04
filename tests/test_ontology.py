import sqlite3
import unittest
from semantic_index import index
from ontology_engine import build_ontology, checked, NS

class OntologyTests(unittest.TestCase):
    def test_materialization_and_candidates(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE facts(id TEXT, text TEXT)')
            db.execute('INSERT INTO facts VALUES (?,?)',('F1','Fatturazione richiede prima nota.'))
            index(db)
            build_ontology(db)
            self.assertGreater(db.execute('SELECT count(*) FROM rdf_triples WHERE inferred=1').fetchone()[0],0)
            self.assertGreater(db.execute('SELECT count(*) FROM relation_candidates WHERE status=?',('pending_review',)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM rdf_triples WHERE predicate=?',('<'+NS+'requires>',)).fetchone()[0],0)
    def test_reject_unsupported_candidate(self):
        self.assertIsNone(checked(dict(subject='ERP',predicate='requires',object='X',subject_type='Concept',object_type='Concept',evidence='ERP requires X'),'ERP only'))
