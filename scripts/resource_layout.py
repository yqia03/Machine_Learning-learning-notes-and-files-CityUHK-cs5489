"""Map repository resource categories onto stable, previously published Pages paths."""
from pathlib import PurePosixPath

ARCHIVE_PREVIEWS = {
    '.pdf', '.html', '.htm', '.png', '.jpg', '.jpeg', '.gif', '.webp',
    '.svg', '.tex', '.txt', '.md', '.wav', '.css', '.js', '.woff', '.woff2',
}
# Retain the site's existing rule for deciding which items link to previews.
LINKED_PREVIEWS = {'.pdf', '.html', '.htm', '.png', '.jpg', '.jpeg', '.svg', '.tex', '.txt'}
RESOURCE_DIRS = ('materials', 'Assignment', 'Project', 'Tutorials')


def pages_file_path(repo_path):
    """Return the path below /files/; repository moves do not break old URLs."""
    root, subpath = repo_path.split('/', 1)
    if root == 'materials':
        return subpath
    if root == 'Assignment':
        return 'assignments/' + subpath
    if root == 'Project':
        return 'project/' + subpath
    if root == 'Tutorials':
        tutorial, filename = subpath.split('/', 1)
        if not tutorial.startswith('tutorial-') or not tutorial[9:].isdigit():
            raise ValueError(f'Expected a numbered tutorial directory: {repo_path}')
        return f'lecture-{tutorial[9:]}/tutorial/{filename}'
    raise ValueError(f'Not a recognized resource directory: {repo_path}')


def is_preview(repo_path):
    return PurePosixPath(repo_path).suffix.lower() in ARCHIVE_PREVIEWS
