import sqlite3
import unittest
from semantic_index import concepts, index, rank
from security import privacy_reason

class SemanticTests(unittest.TestCase):
    def test_concepts(self):
        self.assertIn('prima nota', concepts('Registrazione in prima nota'))
    def test_graph(self):
        with sqlite3.connect(':memory:') as db:
            db.row_factory = sqlite3.Row
            db.execute('CREATE TABLE facts(id TEXT, text TEXT)')
            db.executemany('INSERT INTO facts VALUES (?,?)',[('a','Fatturazione e prima nota'),('b','Prima nota e IVA')])
            index(db)
            rows = [dict(r) for r in db.execute('SELECT * FROM facts')]
            self.assertEqual(len(rank(db,rows,'Fatturazione')),2)
            self.assertEqual(db.execute('SELECT count(*) FROM relationships').fetchone()[0],2)
    def test_document_policy(self):
        self.assertIsNone(privacy_reason('Il campo password è opzionale'))
        self.assertIsNotNone(privacy_reason('password=secret123'))
        self.assertIsNotNone(privacy_reason('C:/private/manual.pdf'))
