from pathlib import Path

INVALID_FILENAME_CHARS = set('<>:"|?*')

def has_invalid_filename_chars(name: str):
    """Returns True and the set of invalid characters if the name contains any invalid Windows filename characters."""
    found = set(name) & INVALID_FILENAME_CHARS
    return bool(found), found


def path_to_url(filename: Path, content_dir: Path = None) -> str:
    """Transforms a file path to a URL by following some simple rules such as transforming spaces to _ and setting all the characters to lowercase."""
    if content_dir is not None:
        rel_name = filename.absolute().relative_to(content_dir.absolute())
    else:
        rel_name = filename
    base = str(rel_name.parent).strip('.')
    file = str(rel_name.stem).lower().replace(' ', '_')
    if file == 'index':
        url = base
    else:
        url = base + '/' + file

    if not url.startswith('/'):
        url = '/' + url
    if not url.endswith('/'):
        url += '/'
    return url


def is_literature_note(note) -> bool:
    """Returns True for Obsidian-generated literature notes (``@citekey.md``) and
    the auto-generated ``/lit_note/@citekey/`` pages. They only hold metadata."""
    url = getattr(note, 'url', '') or ''
    if any(part.startswith('@') for part in url.split('/')):
        return True
    file_path = getattr(note, 'file_path', None)
    return bool(file_path) and Path(file_path).name.startswith('@')


def unique_notes(notes: dict) -> list:
    """``Note.notes`` stores each note under its URL and its file path; return each note once."""
    return list({id(n): n for n in notes.values()}.values())


def text_length(html) -> int:
    """Length of the visible text of an HTML string (whitespace collapsed)."""
    if not html or not isinstance(html, str):
        return 0
    import html as html_lib
    import re
    text = html_lib.unescape(re.sub(r'<[^>]+>', ' ', html))
    return len(' '.join(text.split()))


def sitemap_notes(notes: dict, min_chars: int = 500) -> dict:
    """Notes worth listing in the sitemap, keyed by URL: no literature notes,
    and only notes whose rendered text has at least ``min_chars`` characters."""
    selected = {}
    for note in unique_notes(notes):
        if is_literature_note(note) or is_private_path(getattr(note, 'file_path', None)):
            continue
        if text_length(note.content) < min_chars:
            continue
        selected[note.url] = note
    return dict(sorted(selected.items()))


def is_private_path(path) -> bool:
    """Returns True if any directory component in the path is named '_private'."""
    if not path:
        return False
    return '_private' in Path(path).parts


