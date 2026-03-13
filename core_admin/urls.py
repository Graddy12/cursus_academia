"""
core_admin/urls.py — Routes de l'administration avancée.
"""
from django.urls import path
from . import views

app_name = 'core_admin'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.admin_dashboard, name='dashboard'),
    path('verify-password/', views.verify_password, name='verify_password'),
    
    # Utilisateurs
    path('users/', views.admin_users, name='admin_users'),
    path('user/<str:user_id>/activity/', views.user_activity, name='user_activity'),
    path('user/<str:user_id>/suspend/', views.suspend_user, name='suspend_user'),
    
    # Classes
    path('classes/', views.admin_classes, name='admin_classes'),
    path('class/<str:class_id>/detail/', views.admin_class_detail, name='admin_class_detail'),
    
    # Examens
    path('exams/', views.admin_exams, name='admin_exams'),
    path('exam/<str:exam_id>/force-stop/', views.force_stop_exam, name='force_stop_exam'),
    path('exam/<str:exam_id>/preview/', views.admin_exam_preview, name='admin_exam_preview'),
    
    # Logs
    path('logs/', views.admin_logs, name='admin_logs'),

    # Academia & Cotations
    path('academic/', views.admin_academic, name='admin_academic'),
    
    # Exports Experts
    path('export/users/<str:role_filter>/', views.admin_export_users, name='export_users'),
    path('export/classes/pdf/', views.admin_export_classes_pdf, name='export_classes_pdf'),
    
    # Actions critiques (Suppression)
    path('delete/<str:model_type>/<str:object_id>/', views.delete_critical_object, name='delete_critical'),
    
    # Nouveaux outils
    path('broadcast/', views.admin_broadcast, name='admin_broadcast'),
    path('broadcast/<str:announcement_id>/delete/', views.delete_announcement, name='delete_announcement'),
    path('toggle-maintenance/', views.toggle_maintenance, name='toggle_maintenance'),
    path('search/', views.admin_search, name='admin_search'),
]
