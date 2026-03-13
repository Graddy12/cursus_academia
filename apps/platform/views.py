"""
platform/views.py — Tableau de bord super-admin SaaS (vue cross-tenant).
Accessible uniquement aux platform admins (is_superuser ou is_platform_admin).
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum, Q
from django.core.paginator import Paginator

from apps.tenants.models import Organization, Plan, Subscription
from apps.users.models import CustomUser
from apps.classes.models import Classroom
from apps.exams.models import Exam
from apps.assignments.models import Assignment
from core_admin.models import AuditLog


def platform_admin_required(function):
    """Décorateur : exige un accès super-admin plateforme."""
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_superuser or u.is_platform_admin)
    )(function)


@login_required
@platform_admin_required
def platform_dashboard(request):
    """
    Dashboard global de la plateforme SaaS.
    Vue d'ensemble cross-tenant avec métriques clés.
    """
    now = timezone.now()
    thirty_days_ago = now - timezone.timedelta(days=30)

    stats = {
        'total_organizations': Organization.objects.filter(is_active=True).count(),
        'total_users': CustomUser.objects.filter(is_active=True).count(),
        'total_teachers': CustomUser.objects.filter(role='teacher', is_active=True).count(),
        'total_students': CustomUser.objects.filter(role='student', is_active=True).count(),
        'total_classes': Classroom.objects.count(),
        'total_exams': Exam.objects.count(),
        'total_assignments': Assignment.objects.count(),
        'new_orgs_30d': Organization.objects.filter(created_at__gte=thirty_days_ago).count(),
        'new_users_30d': CustomUser.objects.filter(date_joined__gte=thirty_days_ago).count(),
        'active_subscriptions': Subscription.objects.filter(status__in=['active', 'trial']).count(),
    }

    # Essais en cours
    stats['trial_subscriptions'] = Subscription.objects.filter(status='trial').count()

    # Dernières organisations inscrites
    recent_orgs = Organization.objects.order_by('-created_at')[:10]

    # Derniers logs d'audit
    recent_logs = AuditLog.objects.order_by('-timestamp')[:10]

    # Répartition par plan
    plan_distribution = Plan.objects.filter(is_active=True).annotate(
        sub_count=Count('subscriptions', filter=Q(subscriptions__status__in=['active', 'trial']))
    )

    return render(request, 'platform/dashboard.html', {
        'stats': stats,
        'recent_orgs': recent_orgs,
        'recent_logs': recent_logs,
        'plan_distribution': plan_distribution,
    })


@login_required
@platform_admin_required
def organizations_list(request):
    """Liste de toutes les organisations avec filtres."""
    orgs = Organization.objects.annotate(
        member_count=Count('members'),
    ).order_by('-created_at')

    # Filtres
    status = request.GET.get('status')
    if status == 'verified':
        orgs = orgs.filter(is_verified=True)
    elif status == 'unverified':
        orgs = orgs.filter(is_verified=False)
    elif status == 'inactive':
        orgs = orgs.filter(is_active=False)

    search = request.GET.get('q', '').strip()
    if search:
        orgs = orgs.filter(Q(name__icontains=search) | Q(email__icontains=search))

    paginator = Paginator(orgs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'platform/organizations_list.html', {
        'page_obj': page_obj,
        'search': search,
        'status': status,
    })


@login_required
@platform_admin_required
def organization_detail(request, org_id):
    """Détail d'une organisation (vue plateforme)."""
    org = get_object_or_404(Organization, pk=org_id)
    members = CustomUser.objects.filter(organization=org)
    subscription = org.active_subscription
    classes = Classroom.objects.filter(teacher__organization=org)

    return render(request, 'platform/organization_detail.html', {
        'org': org,
        'members': members,
        'subscription': subscription,
        'classes': classes,
        'member_count': members.count(),
        'class_count': classes.count(),
    })


@login_required
@platform_admin_required
def toggle_org_verification(request, org_id):
    """Vérifier / dé-vérifier une organisation."""
    if request.method != 'POST':
        return redirect('platform:organization_detail', org_id=org_id)
    org = get_object_or_404(Organization, pk=org_id)
    org.is_verified = not org.is_verified
    org.save()
    status = "vérifiée" if org.is_verified else "non vérifiée"
    messages.success(request, f"Organisation « {org.name} » marquée comme {status}.")
    return redirect('platform:organization_detail', org_id=org_id)


@login_required
@platform_admin_required
def toggle_org_active(request, org_id):
    """Activer / désactiver une organisation."""
    if request.method != 'POST':
        return redirect('platform:organization_detail', org_id=org_id)
    org = get_object_or_404(Organization, pk=org_id)
    org.is_active = not org.is_active
    org.save()
    status = "activée" if org.is_active else "désactivée"
    messages.success(request, f"Organisation « {org.name} » {status}.")
    return redirect('platform:organization_detail', org_id=org_id)


@login_required
@platform_admin_required
def plans_management(request):
    """Gestion des plans d'abonnement."""
    plans = Plan.objects.annotate(
        active_subs=Count('subscriptions', filter=Q(subscriptions__status__in=['active', 'trial']))
    ).order_by('price_monthly')

    return render(request, 'platform/plans_management.html', {
        'plans': plans,
    })


@login_required
@platform_admin_required
def subscriptions_list(request):
    """Liste de tous les abonnements."""
    subs = Subscription.objects.select_related('organization', 'plan').order_by('-created_at')

    status = request.GET.get('status')
    if status:
        subs = subs.filter(status=status)

    paginator = Paginator(subs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'platform/subscriptions_list.html', {
        'page_obj': page_obj,
        'status': status,
    })


@login_required
@platform_admin_required
def platform_users(request):
    """Liste globale de tous les utilisateurs (cross-tenant)."""
    users = CustomUser.objects.select_related('organization').order_by('-date_joined')

    role = request.GET.get('role')
    if role:
        users = users.filter(role=role)

    search = request.GET.get('q', '').strip()
    if search:
        users = users.filter(
            Q(email__icontains=search) | Q(first_name__icontains=search) | Q(last_name__icontains=search)
        )

    paginator = Paginator(users, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'platform/users_list.html', {
        'page_obj': page_obj,
        'search': search,
        'role': role,
    })
