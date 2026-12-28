from django.urls import path

from . import views

app_name = 'chat'
urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.new_room, name='new_room'),
    path('direct/', views.direct_index, name='direct_index'),
    path('direct/new/', views.new_conversation, name='new_conversation'),
    path(
        'direct/<int:conversation_id>/messages/',
        views.direct_messages,
        name='direct_messages',
    ),
    path(
        'direct/<int:conversation_id>/',
        views.conversation,
        name='conversation',
    ),
    path('<int:room_id>/messages/', views.room_messages, name='room_messages'),
    path('<int:room_id>/', views.room, name='room'),
]
