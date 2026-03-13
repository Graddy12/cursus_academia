"""
projects/admin.py — Administration avancée des projets.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Project, Like


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'language_tag', 'visibility_badge', 'like_count', 'created_at')
    list_filter = ('visibility', 'language', 'created_at')
    search_fields = ('title', 'author__email', 'author__first_name', 'language')
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('author',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    actions = ['make_public', 'make_private', 'export_projects_csv']

    def language_tag(self, obj):
        if obj.language:
            return format_html('<span style="background:#f1f5f9;color:#475569;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', obj.language)
        return '-'
    language_tag.short_description = 'Langage'

    def visibility_badge(self, obj):
        if obj.visibility == 'public':
            return format_html('<span style="color:#10b981;font-weight:700;">&#127760; Public</span>')
        return format_html('<span style="color:#64748b;font-weight:700;">&#128274; Privé</span>')
    visibility_badge.short_description = 'Visibilité'

    def like_count(self, obj):
        count = obj.likes.count()
        return format_html('<span style="color:#ef4444;font-weight:700;">&#9829; {}</span>', count)
    like_count.short_description = 'Likes'

    @admin.action(description="Rendre public")
    def make_public(self, request, queryset):
        queryset.update(visibility='public')

    @admin.action(description="Rendre privé")
    def make_private(self, request, queryset):
        queryset.update(visibility='private')

    @admin.action(description="Exporter en CSV")
    def export_projects_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="projets.csv"'
        writer = csv.writer(response)
        writer.writerow(['Titre', 'Auteur', 'Langage', 'Visibilité', 'Likes', 'Créé le'])
        for p in queryset.select_related('author'):
            writer.writerow([p.title, str(p.author), p.language or '', p.visibility, p.likes.count(), p.created_at.strftime('%Y-%m-%d')])
        return response


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'project', 'created_at')
    raw_id_fields = ('user', 'project')
    list_per_page = 25
