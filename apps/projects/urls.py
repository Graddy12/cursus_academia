"""
projects/urls.py — Routes pour la galerie de projets.
"""
from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.project_list, name='project_list'),
    path('nouveau/', views.project_create, name='create'),
    path('<uuid:project_id>/', views.project_detail, name='detail'),
    path('<uuid:project_id>/like/', views.project_like, name='like'),
    path('<uuid:project_id>/comment/', views.project_comment, name='comment'),
    path('<uuid:project_id>/download/', views.project_download, name='download'),
]
