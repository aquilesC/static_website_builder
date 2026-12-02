import multiprocessing
import unittest
import markdown

from aqui_brain_dump.backlinks_wikilinks import WikiLinkExtension
from aqui_brain_dump.extension_citations import CitationExtension
from aqui_brain_dump.note import fix_markdown_lists


class TestNoteRendering(unittest.TestCase):

    def test_wikilink_literature_cite(self):
        bib = {'dunford2019': {'title': 'Obviously Awesome'}}
        md = markdown.Markdown(extensions=[
            WikiLinkExtension(bibliography_data=bib),
            CitationExtension(bibliography_data=bib)
        ])

        html = self._convert_with_timeout(md, '[[literature/@dunford2019|@dunford2019]]')
        self.assertIn('href="/lit_note/@dunford2019/"', html)
        self.assertIn('class="litnote tooltip"', html)
        self.assertIn('<span class="tooltiptext">Obviously Awesome</span>', html)
        self.assertNotIn('[[', html)
        self.assertNotIn(']]', html)

    def _convert_with_timeout(self, md, text, seconds=5):
        # Convert in a forked child so a hang can be killed and reported as a failure;
        # then convert in-process to get the html and the md.cites / md.links state.
        child = multiprocessing.get_context('fork').Process(target=md.convert, args=(text,))
        child.start()
        child.join(seconds)
        hung = child.is_alive()
        if hung:
            child.kill()
            child.join()
        self.assertFalse(hung, f'Markdown conversion hung on {text!r}')
        return md.convert(text)

    def test_wikilink_cite_inside_sentence_does_not_hang(self):
        # Regression: [[@key]] surrounded by text used to loop forever, because the
        # citation pattern re-matched the text of the link the wikilink created.
        bib = {'doerr2018': {'title': 'Measure what matters'}}
        md = markdown.Markdown(extensions=[
            WikiLinkExtension(bibliography_data=bib),
            CitationExtension(bibliography_data=bib)
        ])
        html = self._convert_with_timeout(
            md, '[[Objectives]] and [[Key Results]] (see: [[@doerr2018]]) are a strategy')
        self.assertEqual(html.count('class="litnote tooltip"'), 1)
        self.assertIn('href="/lit_note/@doerr2018/"', html)
        self.assertIn('href="/objectives/"', html)
        self.assertEqual(md.cites, {'doerr2018'})
        self.assertNotIn('/@doerr2018/', md.links)

    def test_bare_cite_links_to_lit_note(self):
        bib = {'doerr2018': {'title': 'Measure what matters'}}
        md = markdown.Markdown(extensions=[
            WikiLinkExtension(bibliography_data=bib),
            CitationExtension(bibliography_data=bib)
        ])
        html = self._convert_with_timeout(md, 'As shown by @doerr2018 and @unknown2020.')
        self.assertIn('<a class="litnote tooltip" href="/lit_note/@doerr2018/">@doerr2018', html)
        self.assertIn('@unknown2020', html)
        self.assertEqual(md.cites, {'doerr2018', 'unknown2020'})

    def test_fix_markdown_lists(self):
        raw = "Header text:\n- Item 1\n- Item 2"
        processed = fix_markdown_lists(raw)
        self.assertEqual(processed, "Header text:\n\n- Item 1\n- Item 2")

        md = markdown.Markdown()
        html = md.convert(processed)
        self.assertIn('<p>Header text:</p>', html)
        self.assertIn('<ul>', html)
        self.assertIn('<li>Item 1</li>', html)


if __name__ == '__main__':
    unittest.main()
