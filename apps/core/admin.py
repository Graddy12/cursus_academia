"""
core/admin.py — Administration des messages, annonces et paramètres système.
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Message, SystemAnnouncement, SystemSettings



@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'content_preview', 'is_read_icon', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender__first_name', 'recipient__first_name', 'content')
    raw_id_fields = ('sender', 'recipient')
    list_per_page = 25
    date_hierarchy = 'created_at'
    actions = ['mark_as_read', 'mark_as_unread']

    def content_preview(self, obj):
        return obj.content[:60] + '...' if len(obj.content) > 60 else obj.content
    content_preview.short_description = 'Message'

    def is_read_icon(self, obj):
        if obj.is_read:
            return format_html('<span style="color:#10b981;" title="Lu">&#10003;&#10003;</span>')
        return format_html('<span style="color:#94a3b8;" title="Non lu">&#10003;</span>')
    is_read_icon.short_description = 'Lu'

    @admin.action(description="Marquer comme lu")
    def mark_as_read(self, request, queryset):
        count = queryset.update(is_read=True)
        self.message_user(request, f"{count} message(s) marqué(s) comme lu(s).")

    @admin.action(description="Marquer comme non lu")
    def mark_as_unread(self, request, queryset):
        count = queryset.update(is_read=False)
        self.message_user(request, f"{count} message(s) marqué(s) comme non lu(s).")


@admin.register(SystemAnnouncement)
class SystemAnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'level_badge', 'target_role', 'is_active', 'author', 'created_at')
    list_filter = ('level', 'target_role', 'is_active')
    search_fields = ('title', 'content')
    list_per_page = 25
    actions = ['activate_announcements', 'deactivate_announcements']

    def level_badge(self, obj):
        colors = {'info': ('#0369a1', '#e0f2fe'), 'warning': ('#d97706', '#fefce8'), 'danger': ('#dc2626', '#fef2f2')}
        fg, bg = colors.get(obj.level, ('#666', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', bg, fg, obj.get_level_display())
    level_badge.short_description = 'Niveau'

    @admin.action(description="Activer les annonces")
    def activate_announcements(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Désactiver les annonces")
    def deactivate_announcements(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'maintenance_badge')

    def maintenance_badge(self, obj):
        if obj.maintenance_mode:
            return format_html('<span style="background:#fef2f2;color:#dc2626;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">&#9888; MAINTENANCE</span>')
        return format_html('<span style="background:#ecfdf5;color:#059669;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">&#10003; Opérationnel</span>')
    maintenance_badge.short_description = 'Statut'

    def has_add_permission(self, request):
        return not SystemSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
