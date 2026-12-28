from django.contrib import admin

from .models import Event, Task


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'family', 'start_at', 'location', 'created_by')
    list_filter = ('family', 'start_at')
    search_fields = ('title', 'description', 'location')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'family', 'assignee', 'due_date', 'is_done')
    list_filter = ('family', 'is_done', 'due_date')
    search_fields = ('title', 'description', 'assignee__username')
