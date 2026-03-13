"""
core_admin/middleware.py — Sécurité renforcée pour l'administration.
"""
import time
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

class AdminSecurityMiddleware:
    """
    Exige une re-vérification du mot de passe pour les actions critiques
    si la dernière vérification date de plus de 15 minutes.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/core-admin/') and not request.path.startswith('/core-admin/verify-password/'):
            # Vérifier si l'utilisateur est authentifié et est superadmin
            if not (request.user.is_authenticated and request.user.is_superuser):
                return redirect('core:dashboard')

            last_verified = request.session.get('admin_last_verified')
            # 15 minutes = 900 secondes
            if not last_verified or (time.time() - last_verified > 900):
                request.session['admin_post_verify_url'] = request.get_full_path()
                return redirect('core_admin:verify_password')

        response = self.get_response(request)
        return response

class MaintenanceModeMiddleware:
    """Empêche l'accès à la plateforme sauf pour les administrateurs en mode maintenance."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from apps.core.models import SystemSettings
        
        # Charger les paramètres globaux ou ceux de l'organisation
        org = getattr(request, 'tenant', None)
        settings = SystemSettings.load(organization=org)
        
        if settings.maintenance_mode:
            # Autoriser seulement les administrateurs et la page d'administration elle-même
            is_admin_path = request.path.startswith('/admin/') or request.path.startswith('/core-admin/')
            is_login_path = request.path.startswith('/users/login/')
            
            if not (request.user.is_authenticated and request.user.is_staff) and not is_admin_path and not is_login_path:
                from django.http import HttpResponse
                from django.template import loader
                
                template = loader.get_template('maintenance.html')
                return HttpResponse(template.render({'message': settings.maintenance_message}, request), status=503)

        return self.get_response(request)
