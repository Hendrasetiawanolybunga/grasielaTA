import sys

# Perbaikan kompatibilitas Django 4.2 + Python 3.14
if sys.version_info >= (3, 14):
    from django.template.context import RenderContext
    
    def fixed_copy(self):
        # Membuat instance baru secara manual untuk menghindari masalah super().__copy__() di Python 3.14
        new_context = RenderContext()
        new_context.dicts = self.dicts[:]
        return new_context

    RenderContext.__copy__ = fixed_copy