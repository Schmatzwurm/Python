from django.urls import path

from . import views

app_name = 'documents'
urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.new_document, name='new'),
    path('<int:document_id>/download/', views.download, name='download'),
    path('<int:document_id>/delete/', views.delete_document, name='delete'),
]
