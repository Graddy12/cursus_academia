"""
core_admin/admin.py — Configuration admin pour les logs d'audit.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action_badge', 'actor_display', 'description_preview', 'organization', 'ip_address', 'timestamp')
    list_filter = ('action_type', 'timestamp', 'organization')
    search_fields = ('description', 'actor__email', 'actor__first_name', 'actor__last_name', 'ip_address')
    readonly_fields = ('actor', 'action_type', 'description', 'ip_address', 'timestamp', 'content_type', 'object_id', 'organization')
    list_per_page = 30
    date_hierarchy = 'timestamp'
    actions = ['export_logs_csv']

    def action_badge(self, obj):
        colors = {
            'USER_SUSPEND': ('#dc2626', '#fef2f2'),
            'USER_ACTIVATE': ('#059669', '#ecfdf5'),
            'DELETE_CLASS': ('#ef4444', '#fff1f2'),
            'DELETE_EXAM': ('#ef4444', '#fff1f2'),
            'BACKUP_DB': ('#0369a1', '#e0f2fe'),
            'CRITICAL_CONFIG': ('#d97706', '#fefce8'),
            'ORG_CREATED': ('#7c3aed', '#f3e8ff'),
            'PLAN_CHANGED': ('#c026d3', '#fdf4ff'),
        }
        fg, bg = colors.get(obj.action_type, ('#64748b', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;white-space:nowrap;">{}</span>', bg, fg, obj.get_action_type_display())
    action_badge.short_description = 'Action'
    action_badge.admin_order_field = 'action_type'

    def actor_display(self, obj):
        if obj.actor:
            return format_html('<span style="font-weight:600;">{}</span>', obj.actor.get_full_name() or obj.actor.email)
        return format_html('<span style="color:#94a3b8;font-style:italic;">Système</span>')
    actor_display.short_description = 'Auteur'

    def description_preview(self, obj):
        if len(obj.description) > 80:
            return obj.description[:80] + '...'
        return obj.description
    description_preview.short_description = 'Description'

    @admin.action(description="Exporter les logs en CSV")
    def export_logs_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
        writer = csv.writer(response)
        writer.writerow(['Action', 'Auteur', 'Description', 'IP', 'Organisation', 'Date'])
        for log in queryset.select_related('actor', 'organization'):
            writer.writerow([
                log.get_action_type_display(),
                str(log.actor or 'Système'),
                log.description,
                log.ip_address or '',
                str(log.organization or ''),
                log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            ])
        return response

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
