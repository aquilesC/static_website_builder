"""
Statistics generator for digital garden notes.
Collects metrics about notes and saves them to track evolution over time.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

from aqui_brain_dump import content_path
from aqui_brain_dump.note import Note
from aqui_brain_dump.util import is_literature_note, is_private_path, unique_notes

logger = logging.getLogger(__name__)



def count_words(content):
    """Count words in HTML content (rough estimate)"""
    if not content:
        return 0
    # Simple word count - strip HTML tags and count
    import re
    text = re.sub(r'<[^>]+>', '', content)
    words = text.split()
    return len(words)


def generate_statistics(output_file='stats/garden_stats.json', parse_git=True):
    """
    Generate comprehensive statistics about the digital garden.
    
    Args:
        output_file: Path to save statistics JSON file
        parse_git: Whether to parse git information for dates
    
    Returns:
        dict: Statistics dictionary
    """
    logger.info('Generating digital garden statistics')
    
    if parse_git:
        Note.preload_git_info(content_path.parent)

    # Parse all notes
    import os
    f_walk = os.walk(content_path)
    for root, dirs, files in f_walk:
        dirs[:] = [d for d in dirs if d != '_private' and d != 'templates' and not d.startswith('.')]
        if is_private_path(root):
            continue
        cur_dir = root
        sub_dir = Path(cur_dir).absolute()
        
        for file in files:
            if not file.endswith('.md'):
                continue
            if file.startswith('@'):
                continue
            filepath = Path(cur_dir) / file
            if is_private_path(filepath):
                continue
            logger.debug(f'Creating note for statistics: {filepath}')
            Note.create_from_path(filepath, parse_git=parse_git)
    
    # Wait for all parsing to complete
    import time
    while len([f for f in Note.futures_executor if f.running()]):
        time.sleep(.01)
    Note.note_executor.shutdown(wait=True)
    
    # Build backlinks to get complete network data
    Note.build_backlinks()

    # Each note once, without the Obsidian-generated literature notes (@citekey)
    garden_notes = [n for n in unique_notes(Note.notes) if not is_literature_note(n)]
    note_urls = {n.url for n in garden_notes}
    
    # Collect statistics
    stats = {
        'timestamp': datetime.now(tz=timezone.utc).isoformat(),
        'total_notes': 0,
        'notes_with_content': 0,
        'total_words': 0,
        'total_links': 0,
        'total_backlinks': 0,
        'total_tags': len(Note.tags_dict),
        'total_citations': len(Note.lit_notes),
        'longest_note': {'title': None, 'words': 0, 'path': None},
        'shortest_note': {'title': None, 'words': float('inf'), 'path': None},
        'most_connected_note': {'title': None, 'connections': 0, 'path': None},
        'most_linked_note': {'title': None, 'backlinks': 0, 'path': None},
        'orphaned_notes': [],
        'notes_without_links': [],
        'tag_distribution': {},
        'notes_by_date': {},
    }
    
    for note in garden_notes:
        # Skip auto-generated notes without content
        if note.content is None or note.content == '':
            stats['total_notes'] += 1
            continue
        
        stats['total_notes'] += 1
        stats['notes_with_content'] += 1
        
        # Word count
        word_count = count_words(note.content)
        stats['total_words'] += word_count
        
        # Longest note
        if word_count > stats['longest_note']['words']:
            stats['longest_note'] = {
                'title': note.title,
                'words': word_count,
                'path': str(note.path),
                'url': note.url
            }
        
        # Shortest note (only count notes with content)
        if word_count > 0 and word_count < stats['shortest_note']['words']:
            stats['shortest_note'] = {
                'title': note.title,
                'words': word_count,
                'path': str(note.path),
                'url': note.url
            }
        
        # Link statistics
        num_links = len(note.links) if hasattr(note, 'links') else 0
        num_backlinks = len(note.backlinks) if hasattr(note, 'backlinks') else 0
        stats['total_links'] += num_links
        stats['total_backlinks'] += num_backlinks
        
        total_connections = num_links + num_backlinks
        
        # Most connected note
        if total_connections > stats['most_connected_note']['connections']:
            stats['most_connected_note'] = {
                'title': note.title,
                'connections': total_connections,
                'links': num_links,
                'backlinks': num_backlinks,
                'path': str(note.path),
                'url': note.url
            }
        
        # Most linked note (most backlinks)
        if num_backlinks > stats['most_linked_note']['backlinks']:
            stats['most_linked_note'] = {
                'title': note.title,
                'backlinks': num_backlinks,
                'path': str(note.path),
                'url': note.url
            }
        
        # Orphaned notes (no backlinks)
        if num_backlinks == 0:
            stats['orphaned_notes'].append({
                'title': note.title,
                'path': str(note.path),
                'url': note.url
            })
        
        # Notes without outgoing links
        if num_links == 0:
            stats['notes_without_links'].append({
                'title': note.title,
                'path': str(note.path),
                'url': note.url
            })
        
        # Track notes by creation date
        if hasattr(note, 'creation_date') and note.creation_date:
            date_str = str(note.creation_date)[:10]  # YYYY-MM-DD
            if date_str not in stats['notes_by_date']:
                stats['notes_by_date'][date_str] = 0
            stats['notes_by_date'][date_str] += 1
    
    # Tag distribution
    for tag, notes in Note.tags_dict.items():
        stats['tag_distribution'][tag] = len(notes)
    
    # Generate graph
    graph = {
        'nodes': [],
        'links': []
    }
    
    added_nodes = set()
    
    for note in garden_notes:
        # Determine group
        group = 'note'
        is_tag = False
        
        if note.url.startswith('/tags/'):
            group = 'tag'
            is_tag = True
        elif hasattr(note, 'tags') and note.tags:
            group = list(note.tags)[0].lower()
            
        # A note is considered to "exist" if it has content AND it's not simply an auto-generated tag page
        exists = note.content is not None and note.content != ''
        if is_tag:
            exists = True # We consider tags to always exist for coloring purposes as requested
            
        graph['nodes'].append({
            'id': note.url,
            'title': note.title,
            'group': group,
            'exists': exists,
            'is_tag': is_tag,
            'word_count': count_words(note.content),
            'connections': len(getattr(note, 'links', [])) + len(getattr(note, 'backlinks', []))
        })
        added_nodes.add(note.url)
        
    for note in garden_notes:
        for link in getattr(note, 'links', []):
            linked_note = Note.notes.get(link)
            if linked_note and linked_note.url in note_urls:
                graph['links'].append({
                    'source': note.url,
                    'target': linked_note.url
                })
    
    # Calculate averages
    if stats['notes_with_content'] > 0:
        stats['avg_words_per_note'] = round(stats['total_words'] / stats['notes_with_content'], 2)
        stats['avg_links_per_note'] = round(stats['total_links'] / stats['notes_with_content'], 2)
        stats['avg_backlinks_per_note'] = round(stats['total_backlinks'] / stats['notes_with_content'], 2)
    else:
        stats['avg_words_per_note'] = 0
        stats['avg_links_per_note'] = 0
        stats['avg_backlinks_per_note'] = 0
    
    # Clean up shortest note if no notes were found
    if stats['shortest_note']['words'] == float('inf'):
        stats['shortest_note']['words'] = 0
    
    # Save to file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    
    logger.info(f'Statistics saved to {output_path}')
    
    # Save graph
    graph_path = output_path.parent / 'garden_graph.json'
    with open(graph_path, 'w', encoding='utf-8') as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
        
    logger.info(f'Graph saved to {graph_path}')
    
    # Also save a timestamped version for historical tracking
    timestamp = datetime.now(tz=timezone.utc).strftime('%Y%m%d_%H%M%S')
    historical_path = output_path.parent / f'garden_stats_{timestamp}.json'
    with open(historical_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    
    historical_graph_path = output_path.parent / f'garden_graph_{timestamp}.json'
    with open(historical_graph_path, 'w', encoding='utf-8') as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    
    logger.info(f'Historical snapshot saved to {historical_path} and {historical_graph_path}')
    
    return stats


def print_statistics_summary(stats):
    """Print a human-readable summary of statistics"""
    print('\n' + '='*60)
    print('DIGITAL GARDEN STATISTICS')
    print('='*60)
    print(f'\nGenerated: {stats["timestamp"]}')
    print(f'\n📊 OVERVIEW')
    print(f'  Total notes: {stats["total_notes"]}')
    print(f'  Notes with content: {stats["notes_with_content"]}')
    print(f'  Total words: {stats["total_words"]:,}')
    print(f'  Average words per note: {stats["avg_words_per_note"]}')
    
    print(f'\n🔗 CONNECTIONS')
    print(f'  Total links: {stats["total_links"]}')
    print(f'  Total backlinks: {stats["total_backlinks"]}')
    print(f'  Average links per note: {stats["avg_links_per_note"]}')
    print(f'  Average backlinks per note: {stats["avg_backlinks_per_note"]}')
    
    print(f'\n🏆 RECORDS')
    if stats['longest_note']['title']:
        print(f'  Longest note: "{stats["longest_note"]["title"]}" ({stats["longest_note"]["words"]:,} words)')
    if stats['shortest_note']['title']:
        print(f'  Shortest note: "{stats["shortest_note"]["title"]}" ({stats["shortest_note"]["words"]} words)')
    if stats['most_connected_note']['title']:
        print(f'  Most connected: "{stats["most_connected_note"]["title"]}" ({stats["most_connected_note"]["connections"]} connections)')
    if stats['most_linked_note']['title']:
        print(f'  Most linked: "{stats["most_linked_note"]["title"]}" ({stats["most_linked_note"]["backlinks"]} backlinks)')
    
    print(f'\n🏷️  TAGS & CITATIONS')
    print(f'  Total tags: {stats["total_tags"]}')
    print(f'  Total citations: {stats["total_citations"]}')
    
    print(f'\n⚠️  POTENTIAL ISSUES')
    print(f'  Orphaned notes (no backlinks): {len(stats["orphaned_notes"])}')
    print(f'  Notes without outgoing links: {len(stats["notes_without_links"])}')
    
    # Top 10 tags
    if stats['tag_distribution']:
        print(f'\n🔝 TOP 10 TAGS')
        sorted_tags = sorted(stats['tag_distribution'].items(), key=lambda x: x[1], reverse=True)[:10]
        for tag, count in sorted_tags:
            print(f'  #{tag}: {count} notes')
    
    print('\n' + '='*60 + '\n')


if __name__ == '__main__':
    import logging
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    stats = generate_statistics(parse_git=False)
    print_statistics_summary(stats)

