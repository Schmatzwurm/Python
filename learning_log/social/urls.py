from django.urls import path

from . import views

app_name = 'social'
urlpatterns = [
    path('', views.feed, name='feed'),
    path('new/', views.new_post, name='new_post'),
    path('<int:post_id>/', views.post_detail, name='post_detail'),
    path('<int:post_id>/comments/', views.add_comment, name='add_comment'),
]
