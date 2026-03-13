#!/usr/bin/env python
"""Utilitaire en ligne de commandes Django pour les tâches administratives."""
import os
import sys


def main():
    """Exécute les tâches administratives."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Impossible d'importer Django. Vérifie que Django est installé et "
            "disponible sur ton PYTHONPATH. As-tu oublié d'activer un environnement "
            "virtuel ?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
