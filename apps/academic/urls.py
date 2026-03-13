"""URLs academic."""
from django.urls import path
from . import views
app_name = 'academic'
urlpatterns = [
    path('', views.index, name='index'),
    path('promotions/', views.promotion_list, name='promotion_list'),
    path('matieres/', views.subject_list, name='subject_list'),
]
