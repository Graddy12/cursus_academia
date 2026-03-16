"""
core/urls.py — Routes principales pour le dashboard et la vitrine.
"""
from django.urls import path
from . import views, teacher_views

app_name = 'core'

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('tableau-de-bord/', views.dashboard_dispatcher, name='dashboard'),
    path('tableau-de-bord/etudiant/', views.dashboard_student, name='dashboard_student'),
    path('tableau-de-bord/professeur/', views.dashboard_teacher, name='dashboard_teacher'),
    path('tableau-de-bord/chercheur/', views.dashboard_researcher, name='dashboard_researcher'),
    path('chat/', views.chat_list, name='chat_list'),
    path('chat/<uuid:student_id>/', views.chat_detail, name='chat_detail'),
    
    # --- Interface Professeur Avancée ---
    path('professeur/accueil/', teacher_views.teacher_dashboard, name='teacher_dashboard'),
    path('professeur/classes/', teacher_views.classes_management, name='classes_mgt'),
    path('professeur/classes/<uuid:class_id>/supprimer/', teacher_views.delete_classroom, name='delete_class'),
    path('professeur/tp/', teacher_views.tp_management, name='tp_mgt'),
    path('professeur/evaluations/', teacher_views.exams_management, name='exams_mgt'),
    path('professeur/projets/', teacher_views.projects_review, name='projects_mgt'),
    path('professeur/corrections/', teacher_views.submissions_to_grade, name='submissions_mgt'),
    path('professeur/evaluation/<uuid:class_id>/creer/', teacher_views.exam_create_view, name='exam_create'),
    path('professeur/evaluation/<uuid:exam_id>/questions/', teacher_views.exam_questions_management, name='exam_questions'),
]

