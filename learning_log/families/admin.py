from django.contrib import admin

from .models import Family, Membership


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ('name', 'invite_code', 'created_at')
    search_fields = ('name', 'invite_code')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('family', 'user', 'role', 'joined_at')
    list_filter = ('role', 'family')
    search_fields = ('user__username', 'family__name')
