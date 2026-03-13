"""
core_admin/decorators.py — Décorateurs pour la sécurité renforcée.
"""
import time
from functools import wraps
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

def admin_password_required(view_func):
    """
    Décorateur exigeant une vérification récente du mot de passe admin (ex: 15 min).
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # Vérification standard superuser
        if not request.user.is_authenticated or not request.user.is_superuser:
            return redirect('login') # Ou une page 403
            
        last_verified = request.session.get('admin_last_verified')
        # On définit un timeout de 15 minutes (900 secondes)
        if not last_verified or (time.time() - last_verified > 900):
            # Sauvegarder l'URL actuelle pour rediriger après succès
            request.session['admin_post_verify_url'] = request.get_full_path()
            messages.info(request, "Une re-vérification de votre mot de passe est requise pour cette action sensible.")
            return redirect('core_admin:verify_password')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view
