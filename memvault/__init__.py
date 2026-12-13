"""File-based long-term memory for coding agents."""
from .links import LinkGraph, extract_links
from .note import Note, NoteError, parse_note, render_note
from .search import SearchIndex, search
from .store import Vault
