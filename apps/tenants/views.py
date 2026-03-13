"""
tenants/views.py — Vues pour l'onboarding SaaS, gestion des organisations et abonnements.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.text import slugify
from django.db import transaction

from .models import Organization, Plan, Subscription, OrganizationInvitation
from .decorators import org_admin_required
from apps.users.models import CustomUser


# ─── Pages publiques SaaS ────────────────────────────────────────────────────

def saas_landing(request):
    """Page d'accueil SaaS : présentation de la plateforme multi-tenant."""
    plans = Plan.objects.filter(is_active=True).order_by('max_users')
    stats = {
        'total_organizations': Organization.objects.filter(is_active=True).count(),
        'total_users': CustomUser.objects.filter(is_active=True).count(),
    }
    return render(request, 'tenants/landing.html', {
        'plans': plans,
        'stats': stats,
    })


def pricing(request):
    """Page de tarification."""
    plans = Plan.objects.filter(is_active=True).order_by('max_users')
    return render(request, 'tenants/pricing.html', {'plans': plans})


# ─── Onboarding : Création d'organisation ─────────────────────────────────────

def register_organization(request):
    """
    Inscription SaaS : créer une organisation + compte administrateur.
    Étape unique pour démarrer immédiatement.
    """
    plans = Plan.objects.filter(is_active=True).order_by('max_users')

    if request.method == 'POST':
        # Données organisation
        org_name = request.POST.get('org_name', '').strip()
        org_email = request.POST.get('org_email', '').strip()
        org_country = request.POST.get('org_country', '').strip()
        org_city = request.POST.get('org_city', '').strip()
        plan_id = request.POST.get('plan')

        # Données admin
        admin_email = request.POST.get('admin_email', '').strip()
        admin_first_name = request.POST.get('admin_first_name', '').strip()
        admin_last_name = request.POST.get('admin_last_name', '').strip()
        admin_password = request.POST.get('admin_password', '')

        # Validation basique
        errors = []
        if not org_name:
            errors.append("Le nom de l'institution est requis.")
        if not admin_email:
            errors.append("L'email de l'administrateur est requis.")
        if not admin_password or len(admin_password) < 8:
            errors.append("Le mot de passe doit contenir au moins 8 caractères.")
        if CustomUser.objects.filter(email=admin_email).exists():
            errors.append("Cet email est déjà utilisé.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'tenants/register_organization.html', {
                'plans': plans,
                'form_data': request.POST,
            })

        with transaction.atomic():
            # Créer l'organisation
            slug = slugify(org_name)
            base_slug = slug
            counter = 1
            while Organization.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            org = Organization.objects.create(
                name=org_name,
                slug=slug,
                email=org_email or admin_email,
                country=org_country,
                city=org_city,
            )

            # Créer le compte admin
            base_username = admin_email.split('@')[0]
            username = base_username
            cnt = 1
            while CustomUser.objects.filter(username=username).exists():
                username = f"{base_username}{cnt}"
                cnt += 1

            admin_user = CustomUser.objects.create_user(
                email=admin_email,
                username=username,
                password=admin_password,
                first_name=admin_first_name,
                last_name=admin_last_name,
                role='admin',
                organization=org,
            )
            org.owner = admin_user
            org.save()

            # Créer l'abonnement (essai gratuit par défaut)
            plan = None
            if plan_id:
                try:
                    plan = Plan.objects.get(id=plan_id, is_active=True)
                except (Plan.DoesNotExist, ValueError):
                    pass
            if not plan:
                plan = Plan.objects.filter(is_active=True).order_by('max_users').first()

            if plan:
                Subscription.objects.create(
                    organization=org,
                    plan=plan,
                    status='trial',
                    trial_ends_at=timezone.now() + timezone.timedelta(days=30),
                    current_period_start=timezone.now(),
                    current_period_end=timezone.now() + timezone.timedelta(days=30),
                )

            login(request, admin_user)
            messages.success(request, f"🎉 Bienvenue ! L'organisation « {org.name} » a été créée avec succès.")
            return redirect('core:dashboard')

    return render(request, 'tenants/register_organization.html', {
        'plans': plans,
    })


# ─── Sélection / Rejoindre une organisation ──────────────────────────────────

@login_required
def select_organization(request):
    """Permet à un utilisateur sans organisation d'en rejoindre une via invitation."""
    pending_invitations = OrganizationInvitation.objects.filter(
        email=request.user.email,
        is_accepted=False,
    ).select_related('organization')
    return render(request, 'tenants/select_organization.html', {
        'invitations': pending_invitations,
    })


@login_required
def accept_invitation(request, token):
    """Accepter une invitation à rejoindre une organisation."""
    invitation = get_object_or_404(
        OrganizationInvitation,
        token=token,
        email=request.user.email,
        is_accepted=False,
    )
    request.user.organization = invitation.organization
    request.user.role = invitation.role
    request.user.save()

    invitation.is_accepted = True
    invitation.save()

    messages.success(request, f"Vous avez rejoint « {invitation.organization.name} » en tant que {invitation.get_role_display()}.")
    return redirect('core:dashboard')


def join_by_invitation(request, token):
    """
    Lien d'invitation publique : si l'utilisateur n'est pas connecté,
    on le redirige vers l'inscription avec le token pré-rempli.
    """
    invitation = get_object_or_404(OrganizationInvitation, token=token, is_accepted=False)

    if request.user.is_authenticated:
        if request.user.email == invitation.email:
            return accept_invitation(request, token)
        messages.error(request, "Cette invitation est destinée à une autre adresse email.")
        return redirect('core:landing')

    # Rediriger vers inscription avec contexte
    return render(request, 'tenants/join_invitation.html', {
        'invitation': invitation,
    })


# ─── Gestion de l'organisation (admin org) ───────────────────────────────────

@login_required
@org_admin_required
def org_settings(request):
    """Paramètres de l'organisation."""
    org = request.user.organization

    if request.method == 'POST':
        org.name = request.POST.get('name', org.name)
        org.description = request.POST.get('description', org.description)
        org.email = request.POST.get('email', org.email)
        org.phone = request.POST.get('phone', org.phone)
        org.address = request.POST.get('address', org.address)
        org.website = request.POST.get('website', org.website)
        org.primary_color = request.POST.get('primary_color', org.primary_color)
        org.secondary_color = request.POST.get('secondary_color', org.secondary_color)

        if 'logo' in request.FILES:
            org.logo = request.FILES['logo']
        if 'favicon' in request.FILES:
            org.favicon = request.FILES['favicon']

        org.save()
        messages.success(request, "Paramètres de l'organisation mis à jour.")
        return redirect('tenants:org_settings')

    subscription = org.active_subscription
    return render(request, 'tenants/org_settings.html', {
        'org': org,
        'subscription': subscription,
    })


@login_required
@org_admin_required
def org_members(request):
    """Liste et gestion des membres de l'organisation."""
    org = request.user.organization
    members = CustomUser.objects.filter(organization=org).order_by('role', 'last_name')
    invitations = OrganizationInvitation.objects.filter(organization=org, is_accepted=False)
    return render(request, 'tenants/org_members.html', {
        'org': org,
        'members': members,
        'invitations': invitations,
    })


@login_required
@org_admin_required
def invite_member(request):
    """Inviter un nouveau membre dans l'organisation."""
    org = request.user.organization

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        role = request.POST.get('role', 'student')

        if not email:
            messages.error(request, "L'email est requis.")
        elif OrganizationInvitation.objects.filter(organization=org, email=email, is_accepted=False).exists():
            messages.warning(request, "Une invitation est déjà en attente pour cet email.")
        elif not org.can_add_user():
            messages.error(request, "Vous avez atteint la limite d'utilisateurs de votre plan. Passez à un plan supérieur.")
        else:
            OrganizationInvitation.objects.create(
                organization=org,
                email=email,
                role=role,
                invited_by=request.user,
            )
            messages.success(request, f"Invitation envoyée à {email}.")

        return redirect('tenants:org_members')

    return redirect('tenants:org_members')


@login_required
@org_admin_required
def org_subscription(request):
    """Affichage et gestion de l'abonnement."""
    org = request.user.organization
    subscription = org.active_subscription
    plans = Plan.objects.filter(is_active=True).order_by('price_monthly')
    return render(request, 'tenants/org_subscription.html', {
        'org': org,
        'subscription': subscription,
        'plans': plans,
    })
