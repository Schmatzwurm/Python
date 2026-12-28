from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'family', 'uploaded_by', 'created_at')
    list_filter = ('family', 'created_at')
    search_fields = ('title', 'description', 'file', 'uploaded_by__username')
