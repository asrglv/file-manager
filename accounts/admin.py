from django.contrib import admin
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'id', 'is_staff', 'is_superuser',
                    'created_at', 'updated_at', 'is_active']
    list_filter = ['is_staff', 'is_superuser', 'is_active',
                   'created_at', 'updated_at']
    search_fields = ['email', 'id', 'created_at', 'updated_at']
    exclude = ['password']