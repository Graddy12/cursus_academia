"""
tenants/urls.py — URLs pour la gestion multi-tenant SaaS.
"""
from django.urls import path
from . import views

app_name = 'tenants'

urlpatterns = [
    # Pages publiques SaaS
    path('', views.saas_landing, name='saas_landing'),
    path('pricing/', views.pricing, name='pricing'),
    path('register/', views.register_organization, name='register_organization'),

    # Rejoindre une organisation
    path('select/', views.select_organization, name='select_organization'),
    path('invitation/<str:token>/', views.join_by_invitation, name='join_invitation'),
    path('invitation/<str:token>/accept/', views.accept_invitation, name='accept_invitation'),

    # Gestion de l'organisation (admin org)
    path('settings/', views.org_settings, name='org_settings'),
    path('members/', views.org_members, name='org_members'),
    path('members/invite/', views.invite_member, name='invite_member'),
    path('subscription/', views.org_subscription, name='org_subscription'),
]
