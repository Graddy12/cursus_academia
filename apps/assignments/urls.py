"""
assignments/urls.py — Routes pour le module TP.
"""
from django.urls import path
from . import views

app_name = 'assignments'

urlpatterns = [
    # Vues Professeur
    path('class/<uuid:class_id>/create/', views.tp_create, name='tp_create'),
    path('tp/<uuid:tp_id>/submissions/', views.tp_submissions_list, name='tp_submissions'),
    path('submission/<uuid:submission_id>/grade/', views.tp_grade_submission, name='tp_grade'),
    
    # Vues Étudiant
    path('mes-tp/', views.tp_list, name='tp_list'),
    path('tp/<uuid:tp_id>/submit/', views.tp_submit, name='tp_submit'),
    
    # Vues Communes
    path('tp/<uuid:tp_id>/', views.tp_detail, name='tp_detail'),
    path('submission/<uuid:submission_id>/download/', views.download_submission, name='tp_download'),
]
