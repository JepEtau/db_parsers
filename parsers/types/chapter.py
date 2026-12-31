from __future__ import annotations
from typing import Literal, get_args


Chapter = Literal[
    'prec',
    'episode',
    'g_asuivre',
    'asuivre',
    'g_doc',
    'doc',
    'g_debut',
    'g_fin',
]
CHAPTERS: tuple[Chapter, ...] = get_args(Chapter)


# Génériques de début et de fin, traités à part des épisodes
OP_ED_CHAPTERS: tuple[Chapter, ...] = ('g_debut', 'g_fin')


# Chapitres propres à chaque épisode
EPISODE_CHAPTERS: tuple[Chapter, ...] = tuple(
    c for c in CHAPTERS if c not in OP_ED_CHAPTERS
)

# Tous les génériques (préfixe 'g_')
CREDIT_CHAPTERS: tuple[Chapter, ...] = tuple(
    c for c in CHAPTERS if c.startswith('g_')
)

# Tout sauf les génériques
NON_CREDIT_CHAPTERS: tuple[Chapter, ...] = tuple(
    c for c in CHAPTERS if c not in CREDIT_CHAPTERS
)



