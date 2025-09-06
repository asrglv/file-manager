from django.contrib import admin
from .models import File


@admin.register(File)
class FileAdmin(admin.ModelAdmin):
    list_display = ['filename', 'file', 'owner', 'size', 'created_at']
    list_filter = ['size', 'created_at']
    search_fields = ['filename', 'size']
