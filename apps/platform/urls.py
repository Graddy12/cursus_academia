"""
platform/urls.py — URLs de l'administration globale SaaS (super-admin plateforme).
"""
from django.urls import path
from . import views

app_name = 'platform'

urlpatterns = [
    path('dashboard/', views.platform_dashboard, name='dashboard'),
    path('organizations/', views.organizations_list, name='organizations'),
    path('organizations/<uuid:org_id>/', views.organization_detail, name='organization_detail'),
    path('organizations/<uuid:org_id>/verify/', views.toggle_org_verification, name='toggle_verification'),
    path('organizations/<uuid:org_id>/toggle-active/', views.toggle_org_active, name='toggle_active'),
    path('plans/', views.plans_management, name='plans'),
    path('subscriptions/', views.subscriptions_list, name='subscriptions'),
    path('users/', views.platform_users, name='users'),
]
