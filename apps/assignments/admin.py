"""
assignments/admin.py — Administration avancée des Travaux Pratiques.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from django.utils import timezone
from .models import Assignment, Submission, Grade


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'classroom', 'created_by', 'deadline', 'deadline_status', 'max_grade', 'submission_count')
    list_filter = ('classroom', 'created_by', 'deadline')
    search_fields = ('title', 'description', 'classroom__name')
    date_hierarchy = 'deadline'
    raw_id_fields = ('created_by', 'classroom')
    list_per_page = 25
    actions = ['export_assignments_csv']

    def deadline_status(self, obj):
        if obj.deadline and obj.deadline < timezone.now():
            return format_html('<span style="color:#ef4444;font-weight:700;font-size:11px;">Expiré</span>')
        return format_html('<span style="color:#10b981;font-weight:700;font-size:11px;">Ouvert</span>')
    deadline_status.short_description = 'Statut'

    def submission_count(self, obj):
        count = obj.submissions.filter(is_latest=True).count()
        return format_html('<span style="background:#e0f2fe;color:#0369a1;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', count)
    submission_count.short_description = 'Rendus'

    @admin.action(description="Exporter en CSV")
    def export_assignments_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="devoirs.csv"'
        writer = csv.writer(response)
        writer.writerow(['Titre', 'Classe', 'Créé par', 'Deadline', 'Note max', 'Rendus'])
        for a in queryset.select_related('classroom', 'created_by'):
            writer.writerow([a.title, str(a.classroom), str(a.created_by), a.deadline.strftime('%Y-%m-%d %H:%M') if a.deadline else '', a.max_grade, a.submissions.filter(is_latest=True).count()])
        return response


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'student', 'is_latest', 'grade_display', 'created_at')
    list_filter = ('is_latest', 'assignment__classroom')
    search_fields = ('student__email', 'student__first_name', 'student__last_name', 'assignment__title')
    raw_id_fields = ('student', 'assignment')
    list_per_page = 25
    date_hierarchy = 'created_at'

    def grade_display(self, obj):
        grade = obj.grades.first()
        if grade:
            return format_html('<span style="font-weight:700;">{}/{}</span>', grade.score, obj.assignment.max_grade)
        return format_html('<span style="color:#94a3b8;font-style:italic;">Non noté</span>')
    grade_display.short_description = 'Note'


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('submission', 'graded_by', 'score', 'created_at')
    search_fields = ('submission__student__email', 'graded_by__first_name')
    raw_id_fields = ('submission', 'graded_by')
    list_per_page = 25
    date_hierarchy = 'created_at'
