from django.urls import path

from . import views

app_name = 'quiz'
urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.new_match, name='new_match'),
    path('questions/', views.question_library, name='questions'),
    path('questions/new/', views.new_question, name='new_question'),
    path('<int:match_id>/', views.match_detail, name='match'),
    path(
        '<int:match_id>/<int:match_question_id>/answer/',
        views.answer,
        name='answer',
    ),
]
