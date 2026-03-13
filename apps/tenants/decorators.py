"""
tenants/decorators.py — Décorateurs pour la vérification du tenant.
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def tenant_required(view_func):
    """Exige que l'utilisateur appartienne à une organisation."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        if not getattr(request.user, 'organization', None):
            messages.warning(request, "Vous devez rejoindre ou créer une organisation pour accéder à cette page.")
            return redirect('tenants:select_organization')
        return view_func(request, *args, **kwargs)
    return _wrapped


def org_admin_required(view_func):
    """Exige que l'utilisateur soit admin de son organisation."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        org = getattr(request.user, 'organization', None)
        if not org:
            return redirect('tenants:select_organization')
        if request.user.role != 'admin' and org.owner != request.user:
            messages.error(request, "Vous n'avez pas les droits d'administration pour cette organisation.")
            return redirect('core:dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped
