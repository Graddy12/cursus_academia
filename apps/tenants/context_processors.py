"""
tenants/context_processors.py — Rend le tenant et le plan disponibles dans tous les templates.
"""


def tenant_context(request):
    """Injecte le tenant courant et ses infos dans le contexte des templates."""
    tenant = getattr(request, 'tenant', None)
    ctx = {
        'current_tenant': tenant,
        'tenant_plan': None,
        'is_saas_admin': False,
    }
    if tenant:
        ctx['tenant_plan'] = tenant.current_plan
    if request.user.is_authenticated:
        ctx['is_saas_admin'] = request.user.is_superuser or getattr(request.user, 'is_platform_admin', False)
    return ctx
