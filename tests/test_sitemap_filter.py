import unittest
from pathlib import Path

from aqui_brain_dump.util import is_literature_note, sitemap_notes, text_length, unique_notes


class DummyNote:
    def __init__(self, url, content, file_path=None):
        self.url = url
        self.content = content
        self.file_path = Path(file_path) if file_path else None


LONG = '<p>' + 'word ' * 200 + '</p>'


class TestSitemapFilter(unittest.TestCase):

    def test_text_length_ignores_tags(self):
        self.assertEqual(text_length('<p>a &amp; b</p>\n<p>c</p>'), 7)
        self.assertEqual(text_length(None), 0)
        self.assertEqual(text_length({'title': 'biblio dict'}), 0)

    def test_is_literature_note(self):
        self.assertTrue(is_literature_note(DummyNote('/literature/@taylor2019/', LONG)))
        self.assertTrue(is_literature_note(DummyNote('/lit_note/@taylor2019/', {})))
        self.assertTrue(is_literature_note(DummyNote('/x/', LONG, '/c/literature/@x.md')))
        self.assertFalse(is_literature_note(DummyNote('/notes/email/', LONG, '/c/notes/email.md')))

    def test_sitemap_excludes_literature_short_and_duplicates(self):
        good = DummyNote('/good/', LONG, '/c/good.md')
        notes = {
            '/good/': good,
            '/c/good.md': good,  # same note under its file path
            '/literature/@a/': DummyNote('/literature/@a/', LONG, '/c/literature/@a.md'),
            '/lit_note/@a/': DummyNote('/lit_note/@a/', {'title': 'A'}),
            '/short/': DummyNote('/short/', '<p>' + 'x' * 499 + '</p>'),
            '/tags/foo/': DummyNote('/tags/foo/', None),
            '/empty/': DummyNote('/empty/', ''),
        }
        self.assertEqual(len(unique_notes(notes)), 6)
        self.assertEqual(list(sitemap_notes(notes)), ['/good/'])


if __name__ == '__main__':
    unittest.main()
