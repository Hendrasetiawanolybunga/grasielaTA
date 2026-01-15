#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# --- PATCH KHUSUS PYTHON 3.14 + DJANGO 4.2 ---
if sys.version_info >= (3, 14):
    try:
        from django.template import context
        
        def fixed_copy(self):
            # Bypass super().__copy__() yang bermasalah di Python 3.14
            new_context = self.__class__()
            if hasattr(self, 'dicts'):
                new_context.dicts = self.dicts[:]
            return new_context

        # Patch kedua kelas context utama Django
        context.BaseContext.__copy__ = fixed_copy
        context.RenderContext.__copy__ = fixed_copy
        print("DEBUG: Python 3.14 Compatibility Patch Applied Successfully")
    except ImportError:
        pass
# ---------------------------------------------


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PasirMas.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()