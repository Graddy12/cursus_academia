"""
tenants/admin.py — Administration des organisations et abonnements SaaS.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Organization, Plan, Subscription, OrganizationInvitation


class SubscriptionInline(admin.TabularInline):
    model = Subscription
    extra = 0
    fields = ('plan', 'status', 'billing_cycle', 'current_period_start', 'current_period_end')
    readonly_fields = ('current_period_start',)


class InvitationInline(admin.TabularInline):
    model = OrganizationInvitation
    extra = 0
    fields = ('email', 'role', 'is_accepted', 'invited_by')
    readonly_fields = ('token',)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_badge', 'limits_summary', 'features_icons', 'active_badge', 'featured_badge', 'subscription_count')
    list_filter = ('is_active', 'is_featured', 'has_advanced_analytics', 'has_api_access')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 25
    actions = ['activate_plans', 'deactivate_plans', 'feature_plans', 'unfeature_plans']
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description')}),
        ('Tarification', {'fields': ('price_monthly', 'price_yearly')}),
        ('Limites', {'fields': ('max_users', 'max_classes', 'max_storage_mb', 'max_exams_per_month')}),
        ('Fonctionnalités', {'fields': ('has_advanced_analytics', 'has_custom_branding', 'has_api_access', 'has_priority_support', 'has_export_features')}),
        ('Statut', {'fields': ('is_active', 'is_featured')}),
    )

    def price_badge(self, obj):
        return format_html('<span style="font-weight:800;color:#0f172a;">${}</span><span style="color:#94a3b8;font-size:11px;">/mois</span>', obj.price_monthly)
    price_badge.short_description = 'Prix'
    price_badge.admin_order_field = 'price_monthly'

    def limits_summary(self, obj):
        u = '∞' if obj.max_users == 0 else obj.max_users
        c = '∞' if obj.max_classes == 0 else obj.max_classes
        return format_html('<span style="font-size:11px;"><b>{}</b> users · <b>{}</b> classes</span>', u, c)
    limits_summary.short_description = 'Limites'

    def features_icons(self, obj):
        icons = []
        if obj.has_advanced_analytics:
            icons.append('📊')
        if obj.has_api_access:
            icons.append('🔌')
        if obj.has_priority_support:
            icons.append('⭐')
        if obj.has_custom_branding:
            icons.append('🎨')
        if obj.has_export_features:
            icons.append('📥')
        return ' '.join(icons) if icons else '-'
    features_icons.short_description = 'Features'

    def active_badge(self, obj):
        if obj.is_active:
            return format_html('<span style="color:#10b981;font-weight:700;">&#9679; Actif</span>')
        return format_html('<span style="color:#ef4444;font-weight:700;">&#9679; Inactif</span>')
    active_badge.short_description = 'Statut'
    active_badge.admin_order_field = 'is_active'

    def featured_badge(self, obj):
        if obj.is_featured:
            return format_html('<span style="color:#f59e0b;font-weight:700;">★</span>')
        return ''
    featured_badge.short_description = '★'

    def subscription_count(self, obj):
        count = obj.subscriptions.count()
        return format_html('<span style="background:#f3e8ff;color:#7c3aed;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', count)
    subscription_count.short_description = 'Abonnés'

    @admin.action(description="Activer les plans sélectionnés")
    def activate_plans(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} plan(s) activé(s).")

    @admin.action(description="Désactiver les plans sélectionnés")
    def deactivate_plans(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} plan(s) désactivé(s).")

    @admin.action(description="Mettre en avant")
    def feature_plans(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f"{count} plan(s) mis en avant.")

    @admin.action(description="Retirer de la mise en avant")
    def unfeature_plans(self, request, queryset):
        count = queryset.update(is_featured=False)
        self.message_user(request, f"{count} plan(s) retiré(s) de la mise en avant.")


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'country_display', 'owner', 'active_badge', 'verified_badge', 'user_count_badge', 'plan_display', 'created_at')
    list_filter = ('is_active', 'is_verified', 'country', 'language')
    search_fields = ('name', 'email', 'slug', 'owner__email')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('user_count',)
    raw_id_fields = ('owner',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    inlines = [SubscriptionInline, InvitationInline]
    actions = ['verify_orgs', 'unverify_orgs', 'activate_orgs', 'deactivate_orgs', 'export_orgs_csv']
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'logo', 'favicon')}),
        ('Contact', {'fields': ('email', 'phone', 'website', 'address', 'city', 'country')}),
        ('Branding', {'fields': ('primary_color', 'secondary_color'), 'classes': ('collapse',)}),
        ('Configuration', {'fields': ('owner', 'timezone', 'language', 'academic_year_format')}),
        ('Statut', {'fields': ('is_active', 'is_verified')}),
    )

    def country_display(self, obj):
        return obj.country or '-'
    country_display.short_description = 'Pays'
    country_display.admin_order_field = 'country'

    def active_badge(self, obj):
        if obj.is_active:
            return format_html('<span style="color:#10b981;font-weight:700;">&#9679; Active</span>')
        return format_html('<span style="color:#ef4444;font-weight:700;">&#9679; Inactive</span>')
    active_badge.short_description = 'Statut'
    active_badge.admin_order_field = 'is_active'

    def verified_badge(self, obj):
        if obj.is_verified:
            return format_html('<span style="background:#ecfdf5;color:#059669;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">&#10003; Vérifiée</span>')
        return format_html('<span style="background:#fefce8;color:#d97706;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">En attente</span>')
    verified_badge.short_description = 'Vérification'
    verified_badge.admin_order_field = 'is_verified'

    def user_count_badge(self, obj):
        count = obj.user_count
        return format_html('<span style="background:#eff6ff;color:#2563eb;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', count)
    user_count_badge.short_description = 'Membres'

    def plan_display(self, obj):
        plan = obj.current_plan
        if plan:
            return format_html('<span style="background:#f3e8ff;color:#7c3aed;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', plan.name)
        return format_html('<span style="color:#94a3b8;font-style:italic;">Aucun</span>')
    plan_display.short_description = 'Plan'

    @admin.action(description="Vérifier les organisations sélectionnées")
    def verify_orgs(self, request, queryset):
        count = queryset.update(is_verified=True)
        self.message_user(request, f"{count} organisation(s) vérifiée(s).")

    @admin.action(description="Retirer la vérification")
    def unverify_orgs(self, request, queryset):
        count = queryset.update(is_verified=False)
        self.message_user(request, f"{count} organisation(s) non vérifiée(s).")

    @admin.action(description="Activer les organisations")
    def activate_orgs(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} organisation(s) activée(s).")

    @admin.action(description="Désactiver les organisations")
    def deactivate_orgs(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} organisation(s) désactivée(s).")

    @admin.action(description="Exporter en CSV")
    def export_orgs_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="organisations.csv"'
        writer = csv.writer(response)
        writer.writerow(['Nom', 'Email', 'Pays', 'Ville', 'Propriétaire', 'Membres', 'Vérifié', 'Actif', 'Créé le'])
        for org in queryset:
            writer.writerow([org.name, org.email, org.country, org.city, str(org.owner or '-'), org.user_count, org.is_verified, org.is_active, org.created_at.strftime('%Y-%m-%d')])
        return response


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('organization', 'plan', 'status_badge', 'billing_badge', 'period_display', 'current_period_end')
    list_filter = ('status', 'plan', 'billing_cycle')
    search_fields = ('organization__name', 'plan__name')
    raw_id_fields = ('organization',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    actions = ['activate_subs', 'cancel_subs', 'set_trial']

    def status_badge(self, obj):
        colors = {'active': ('#059669', '#ecfdf5'), 'trial': ('#0369a1', '#e0f2fe'), 'past_due': ('#d97706', '#fefce8'), 'cancelled': ('#94a3b8', '#f1f5f9'), 'expired': ('#dc2626', '#fef2f2')}
        fg, bg = colors.get(obj.status, ('#666', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', bg, fg, obj.get_status_display())
    status_badge.short_description = 'Statut'
    status_badge.admin_order_field = 'status'

    def billing_badge(self, obj):
        if obj.billing_cycle == 'yearly':
            return format_html('<span style="color:#7c3aed;font-weight:700;font-size:11px;">Annuel</span>')
        return format_html('<span style="color:#64748b;font-size:11px;">Mensuel</span>')
    billing_badge.short_description = 'Cycle'

    def period_display(self, obj):
        if obj.current_period_start and obj.current_period_end:
            return format_html('<span style="font-size:11px;">{} → {}</span>', obj.current_period_start.strftime('%d/%m/%y'), obj.current_period_end.strftime('%d/%m/%y'))
        return '-'
    period_display.short_description = 'Période'

    @admin.action(description="Activer les abonnements")
    def activate_subs(self, request, queryset):
        count = queryset.update(status='active')
        self.message_user(request, f"{count} abonnement(s) activé(s).")

    @admin.action(description="Annuler les abonnements")
    def cancel_subs(self, request, queryset):
        count = queryset.update(status='cancelled')
        self.message_user(request, f"{count} abonnement(s) annulé(s).")

    @admin.action(description="Passer en période d'essai")
    def set_trial(self, request, queryset):
        count = queryset.update(status='trial')
        self.message_user(request, f"{count} abonnement(s) passé(s) en essai.")


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = ('email', 'organization', 'role_badge', 'invited_by', 'accepted_badge', 'created_at')
    list_filter = ('role', 'is_accepted', 'organization')
    search_fields = ('email', 'organization__name', 'invited_by__email')
    readonly_fields = ('token',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    actions = ['mark_accepted', 'mark_pending']

    def role_badge(self, obj):
        colors = {'teacher': ('#0369a1', '#e0f2fe'), 'student': ('#059669', '#ecfdf5')}
        fg, bg = colors.get(obj.role, ('#666', '#f1f5f9'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;">{}</span>', bg, fg, obj.get_role_display())
    role_badge.short_description = 'Rôle'

    def accepted_badge(self, obj):
        if obj.is_accepted:
            return format_html('<span style="color:#10b981;font-weight:700;">&#10003; Acceptée</span>')
        return format_html('<span style="color:#f59e0b;font-weight:700;">&#9679; En attente</span>')
    accepted_badge.short_description = 'Statut'

    @admin.action(description="Marquer comme acceptée")
    def mark_accepted(self, request, queryset):
        count = queryset.update(is_accepted=True)
        self.message_user(request, f"{count} invitation(s) marquée(s) acceptée(s).")

    @admin.action(description="Réinitialiser (en attente)")
    def mark_pending(self, request, queryset):
        count = queryset.update(is_accepted=False)
        self.message_user(request, f"{count} invitation(s) réinitialisée(s).")
