import tempfile
import unittest
from pathlib import Path
from pdf_ingestion import chunks, build_from_config

class IngestionTests(unittest.TestCase):
    def test_chunks(self):
        text = 'ERP contabilità ' * 500
        parts = list(chunks(text))
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= 1600 for p in parts))

    def test_no_pdfs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'documenti').mkdir()
            cfg = root / 'config.local.yaml'
            cfg.write_text('documents:\n  folder: documenti\nknowledge_base:\n  output: kb/demo.db\n')
            with self.assertRaises(ValueError):
                build_from_config(cfg)
            self.assertFalse((root / 'kb/demo.db').exists())

    def test_pdf_snapshot(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from explorer import retrieve
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'documenti').mkdir()
            (root / 'documenti/private.pdf').write_bytes(b'synthetic PDF fixture')
            cfg = root / 'config.local.yaml'
            cfg.write_text('documents:\n  folder: documenti\nknowledge_base:\n  output: kb/demo.db\n')
            page = SimpleNamespace(extract_text=lambda: 'La causale contabile ERP dimostrativa è DEMO-900.')
            with patch('pypdf.PdfReader', return_value=SimpleNamespace(pages=[page])):
                build_from_config(cfg)
            db = root / 'kb/demo.db'
            rows = retrieve(db, 'Quale causale ERP?')
            self.assertEqual(rows[0]['source'], 'DOC-0001-P0001')
            self.assertNotIn('private.pdf', str(rows))
            with self.assertRaises(FileExistsError):
                build_from_config(cfg)
