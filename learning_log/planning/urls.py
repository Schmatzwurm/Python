from django.urls import path

from . import views

app_name = 'planning'
urlpatterns = [
    path('calendar/', views.calendar, name='calendar'),
    path('calendar/new/', views.new_event, name='new_event'),
    path('calendar/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('calendar/<int:event_id>/delete/', views.delete_event, name='delete_event'),
    path('tasks/', views.tasks, name='tasks'),
    path('tasks/new/', views.new_task, name='new_task'),
    path('tasks/<int:task_id>/edit/', views.edit_task, name='edit_task'),
    path('tasks/<int:task_id>/toggle/', views.toggle_task, name='toggle_task'),
    path('tasks/<int:task_id>/delete/', views.delete_task, name='delete_task'),
]
