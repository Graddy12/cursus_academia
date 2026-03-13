"""
tenants/middleware.py — Résolution automatique du tenant courant.
Attache request.tenant (Organization) basé sur l'utilisateur connecté.
"""
from apps.tenants.models import Organization


class TenantMiddleware:
    """
    Middleware qui résout le tenant (Organisation) pour chaque requête.
    - Utilisateur authentifié : tenant = user.organization
    - Slug dans l'URL (/org/<slug>/) : résolution par slug
    - Sinon : tenant = None (pages publiques, landing, etc.)
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None

        if request.user.is_authenticated and hasattr(request.user, 'organization') and request.user.organization:
            request.tenant = request.user.organization
        else:
            # Tenter de résoudre depuis l'URL /org/<slug>/...
            path_parts = request.path.strip('/').split('/')
            if len(path_parts) >= 2 and path_parts[0] == 'org':
                slug = path_parts[1]
                try:
                    request.tenant = Organization.objects.get(slug=slug, is_active=True)
                except Organization.DoesNotExist:
                    pass

        response = self.get_response(request)
        return response
