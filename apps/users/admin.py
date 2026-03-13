"""
users/admin.py — Administration avancée des utilisateurs.
"""
import csv
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import CustomUser, StudentProfile, TeacherProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('avatar_tag', 'email', 'get_full_name', 'role_badge', 'is_active_icon', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser', 'date_joined')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    list_per_page = 25
    list_display_links = ('email', 'get_full_name')
    date_hierarchy = 'date_joined'
    actions = ['activate_users', 'deactivate_users', 'set_role_student', 'set_role_teacher', 'promote_to_staff', 'export_users_csv']

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Informations personnelles'), {'fields': ('username', 'first_name', 'last_name', 'avatar', 'bio', 'phone', 'website', 'linkedin', 'github')}),
        (_('Rôle & Organisation'), {'fields': ('role', 'organization', 'is_platform_admin')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'), 'classes': ('collapse',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'first_name', 'last_name', 'role', 'password1', 'password2'),
        }),
    )

    def avatar_tag(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" style="width:32px;height:32px;border-radius:50%;object-fit:cover;"/>', obj.avatar.url)
        initials = f"{obj.first_name[:1]}{obj.last_name[:1]}".upper()
        return format_html('<span style="display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#e2e8f0;font-size:11px;font-weight:800;color:#475569;">{}</span>', initials)
    avatar_tag.short_description = ''

    def role_badge(self, obj):
        colors = {'admin': ('#7c3aed', '#f3e8ff'), 'teacher': ('#0369a1', '#e0f2fe'), 'student': ('#059669', '#ecfdf5')}
        fg, bg = colors.get(obj.role, ('#666', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', bg, fg, obj.get_role_display())
    role_badge.short_description = 'Rôle'
    role_badge.admin_order_field = 'role'

    def is_active_icon(self, obj):
        if obj.is_active:
            return format_html('<span style="color:#10b981;" title="Actif">&#9679;</span>')
        return format_html('<span style="color:#ef4444;" title="Inactif">&#9679;</span>')
    is_active_icon.short_description = 'Actif'
    is_active_icon.admin_order_field = 'is_active'

    @admin.action(description="Activer les utilisateurs sélectionnés")
    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} utilisateur(s) activé(s).")

    @admin.action(description="Désactiver les utilisateurs sélectionnés")
    def deactivate_users(self, request, queryset):
        queryset = queryset.exclude(pk=request.user.pk)
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} utilisateur(s) désactivé(s).")

    @admin.action(description="Passer en rôle Étudiant")
    def set_role_student(self, request, queryset):
        count = queryset.update(role='student')
        self.message_user(request, f"{count} utilisateur(s) passé(s) en Étudiant.")

    @admin.action(description="Passer en rôle Professeur")
    def set_role_teacher(self, request, queryset):
        count = queryset.update(role='teacher')
        self.message_user(request, f"{count} utilisateur(s) passé(s) en Professeur.")

    @admin.action(description="Promouvoir en Staff")
    def promote_to_staff(self, request, queryset):
        count = queryset.update(is_staff=True)
        self.message_user(request, f"{count} utilisateur(s) promu(s) Staff.")

    @admin.action(description="Exporter en CSV")
    def export_users_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="utilisateurs.csv"'
        writer = csv.writer(response)
        writer.writerow(['Email', 'Prénom', 'Nom', 'Rôle', 'Actif', 'Staff', 'Organisation', 'Inscrit le'])
        for u in queryset.select_related('organization'):
            writer.writerow([u.email, u.first_name, u.last_name, u.get_role_display(), u.is_active, u.is_staff, str(u.organization or ''), u.date_joined.strftime('%Y-%m-%d')])
        return response


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'student_id', 'promotion', 'enrollment_year')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'student_id')
    list_filter = ('promotion', 'enrollment_year')
    raw_id_fields = ('user',)
    list_per_page = 25


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'teacher_id', 'department', 'specialization')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'teacher_id', 'specialization')
    list_filter = ('department',)
    raw_id_fields = ('user',)
    list_per_page = 25
