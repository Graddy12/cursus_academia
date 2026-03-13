"""
academic/admin.py — Administration avancée de la structure académique.
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Department, Promotion, Semester, Subject, Enrollment, GradingSheet


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'head', 'promo_count')
    search_fields = ('name', 'code')
    list_per_page = 25

    def promo_count(self, obj):
        count = obj.promotions.count()
        return format_html('<span style="background:#e0f2fe;color:#0369a1;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', count)
    promo_count.short_description = 'Promos'


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'level_badge', 'academic_year', 'student_count')
    list_filter = ('department', 'level', 'academic_year')
    search_fields = ('name',)
    list_per_page = 25

    def level_badge(self, obj):
        colors = {'L1': '#059669', 'L2': '#0369a1', 'L3': '#7c3aed', 'M1': '#c2410c', 'M2': '#be123c'}
        color = colors.get(obj.level, '#64748b')
        return format_html('<span style="color:{};font-weight:800;">{}</span>', color, obj.level)
    level_badge.short_description = 'Niveau'
    level_badge.admin_order_field = 'level'

    def student_count(self, obj):
        return obj.students.count()
    student_count.short_description = 'Étudiants'


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('name', 'promotion', 'start_date', 'end_date', 'active_badge')
    list_filter = ('is_active', 'promotion')
    actions = ['activate_semester', 'deactivate_semester']
    list_per_page = 25

    def active_badge(self, obj):
        if obj.is_active:
            return format_html('<span style="color:#10b981;font-weight:700;">&#9679; Actif</span>')
        return format_html('<span style="color:#94a3b8;">&#9679; Inactif</span>')
    active_badge.short_description = 'Statut'
    active_badge.admin_order_field = 'is_active'

    @admin.action(description="Activer les semestres sélectionnés")
    def activate_semester(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Désactiver les semestres sélectionnés")
    def deactivate_semester(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'credits', 'teacher', 'semester')
    list_filter = ('semester', 'credits')
    search_fields = ('name', 'code', 'teacher__first_name', 'teacher__last_name')
    raw_id_fields = ('teacher',)
    list_per_page = 25


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'created_at')
    list_filter = ('subject',)
    search_fields = ('student__email', 'student__first_name', 'subject__name')
    raw_id_fields = ('student', 'subject')
    list_per_page = 25
    date_hierarchy = 'created_at'


@admin.register(GradingSheet)
class GradingSheetAdmin(admin.ModelAdmin):
    list_display = ('classroom', 'teacher', 'status_badge', 'created_at', 'reviewed_by')
    list_filter = ('status', 'created_at')
    search_fields = ('teacher__first_name', 'teacher__last_name', 'classroom__name')
    raw_id_fields = ('teacher', 'classroom', 'reviewed_by')
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 25
    actions = ['approve_sheets', 'reject_sheets']

    def status_badge(self, obj):
        colors = {'draft': ('#94a3b8', '#f1f5f9'), 'submitted': ('#f59e0b', '#fefce8'), 'approved': ('#10b981', '#ecfdf5'), 'rejected': ('#ef4444', '#fef2f2')}
        fg, bg = colors.get(obj.status, ('#666', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', bg, fg, obj.get_status_display())
    status_badge.short_description = 'Statut'

    @admin.action(description="Approuver les fiches sélectionnées")
    def approve_sheets(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='approved', reviewed_by=request.user, reviewed_at=timezone.now())

    @admin.action(description="Rejeter les fiches sélectionnées")
    def reject_sheets(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='rejected', reviewed_by=request.user, reviewed_at=timezone.now())
