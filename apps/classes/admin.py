"""
classes/admin.py — Administration avancée des classes.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Classroom, Module, Resource, Attendance, Announcement


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 0
    fields = ('title', 'order')


class AnnouncementInline(admin.StackedInline):
    model = Announcement
    extra = 0
    fields = ('content',)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ('name', 'teacher', 'invitation_code', 'student_count', 'active_badge', 'created_at')
    list_filter = ('is_active', 'academic_year', 'teacher')
    search_fields = ('name', 'invitation_code', 'teacher__first_name', 'teacher__last_name')
    filter_horizontal = ('students', 'co_teachers')
    readonly_fields = ('invitation_code',)
    raw_id_fields = ('teacher',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    inlines = [ModuleInline, AnnouncementInline]
    actions = ['activate_classes', 'deactivate_classes', 'export_classes_csv']

    def student_count(self, obj):
        count = obj.students.count()
        return format_html('<span style="background:#ecfdf5;color:#059669;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', count)
    student_count.short_description = 'Étudiants'

    def active_badge(self, obj):
        if obj.is_active:
            return format_html('<span style="color:#10b981;">&#9679; Active</span>')
        return format_html('<span style="color:#94a3b8;">&#9679; Inactive</span>')
    active_badge.short_description = 'Statut'

    @admin.action(description="Activer les classes sélectionnées")
    def activate_classes(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Désactiver les classes sélectionnées")
    def deactivate_classes(self, request, queryset):
        queryset.update(is_active=False)

    @admin.action(description="Exporter en CSV")
    def export_classes_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="classes.csv"'
        writer = csv.writer(response)
        writer.writerow(['Nom', 'Enseignant', 'Code', 'Année', 'Étudiants', 'Active', 'Créée le'])
        for c in queryset.select_related('teacher'):
            writer.writerow([c.name, str(c.teacher), c.invitation_code, c.academic_year, c.students.count(), c.is_active, c.created_at.strftime('%Y-%m-%d')])
        return response


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'classroom', 'order')
    list_filter = ('classroom',)
    search_fields = ('title', 'classroom__name')
    list_per_page = 25


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'resource_type', 'created_at')
    list_filter = ('resource_type',)
    search_fields = ('title',)
    list_per_page = 25


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('classroom', 'date', 'notes')
    list_filter = ('date', 'classroom')
    search_fields = ('classroom__name', 'notes')
    date_hierarchy = 'date'
    list_per_page = 25


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('classroom', 'author', 'content_preview', 'created_at')
    search_fields = ('content', 'classroom__name')
    list_per_page = 25

    def content_preview(self, obj):
        return obj.content[:80] + '...' if len(obj.content) > 80 else obj.content
    content_preview.short_description = 'Contenu'



