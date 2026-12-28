from django.contrib import admin

from .models import ChatMessage, ChatRoom, DirectConversation, DirectMessage


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'family', 'key', 'created_at')
    list_filter = ('family',)
    search_fields = ('name', 'key')


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('room', 'author', 'created_at')
    list_filter = ('room__family',)
    search_fields = ('body', 'author__username')


@admin.register(DirectConversation)
class DirectConversationAdmin(admin.ModelAdmin):
    list_display = ('family', 'user1', 'user2', 'updated_at')
    list_filter = ('family',)
    search_fields = ('user1__username', 'user2__username')


@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'sender', 'created_at')
    list_filter = ('conversation__family',)
    search_fields = ('body', 'sender__username')
