"""Vues academic."""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Promotion, Subject


@login_required
def index(request):
    return render(request, 'academic/index.html')


@login_required
def promotion_list(request):
    promotions = Promotion.objects.select_related('department').all()
    return render(request, 'academic/promotion_list.html', {'promotions': promotions})


@login_required
def subject_list(request):
    subjects = Subject.objects.select_related('teacher', 'semester').all()
    return render(request, 'academic/subject_list.html', {'subjects': subjects})
