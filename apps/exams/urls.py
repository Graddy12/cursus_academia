"""
exams/urls.py — Routes pour le module Examens.
"""
from django.urls import path
from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.exam_list, name='exam_list'),
    path('class/<uuid:class_id>/create/', views.exam_create, name='exam_create'),
    path('<uuid:exam_id>/add-questions/', views.add_questions, name='add_questions'),
    path('<uuid:exam_id>/start/', views.exam_start, name='start'),
    path('attempt/<uuid:attempt_id>/', views.exam_taking, name='taking'),
    path('attempt/<uuid:attempt_id>/result/', views.exam_result, name='result'),
    path('<uuid:exam_id>/stats/', views.exam_stats, name='stats'),
    path('<uuid:exam_id>/toggle-status/', views.toggle_exam_status, name='toggle_status'),
    path('question/<uuid:question_id>/delete/', views.delete_question, name='delete_question'),
]
