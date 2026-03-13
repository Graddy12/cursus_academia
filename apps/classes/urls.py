"""
classes/urls.py — Routes pour la gestion des classes.
"""
from django.urls import path
from . import views

app_name = 'classes'

urlpatterns = [
    path('', views.class_list, name='class_list'),
    path('create/', views.class_create, name='create'),
    path('<uuid:pk>/', views.class_detail, name='detail'),
    path('join/', views.class_join, name='join'),
    path('<uuid:pk>/leave/', views.class_leave, name='leave'),
    
    # Gestion de contenu
    path('<uuid:pk>/add-module/', views.add_module, name='add_module'),
    path('module/<uuid:module_id>/add-resource/', views.add_resource, name='add_resource'),
    path('<uuid:pk>/add-announcement/', views.add_announcement, name='add_announcement'),
    path('<uuid:pk>/attendance/', views.take_attendance, name='take_attendance'),
    
    # Forum
    path('<uuid:pk>/forum/', views.forum_list, name='forum_list'),
    path('forum/topic/<uuid:topic_id>/', views.topic_detail, name='topic_detail'),
    path('<uuid:pk>/forum/new/', views.create_topic, name='create_topic'),
    path('forum/topic/<uuid:topic_id>/post/', views.add_post, name='add_post'),
    
    # Gradebook
    path('<uuid:pk>/export-gradebook/', views.export_gradebook, name='export_gradebook'),

    # Settings
    path('<uuid:pk>/regenerate-code/', views.regenerate_code, name='regenerate_code'),
    path('<uuid:pk>/archive/', views.archive_class, name='archive_class'),
    path('<uuid:pk>/delete/', views.delete_class, name='delete_class'),
    path('<uuid:pk>/submit-grading-sheet/', views.submit_grading_sheet, name='submit_grading_sheet'),
]
