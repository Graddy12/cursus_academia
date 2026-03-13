"""
core_admin/models.py — Journalisation de sécurité et audit.
"""
from django.db import models
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

class AuditLog(models.Model):
    """
    Journalise toutes les actions sensibles effectuées dans l'administration avancée.
    """
    ACTION_TYPES = [
        ('USER_SUSPEND', 'Suspension Utilisateur'),
        ('USER_ACTIVATE', 'Activation Utilisateur'),
        ('DELETE_CLASS', 'Suppression Classe'),
        ('DELETE_EXAM', 'Suppression Examen'),
        ('BACKUP_DB', 'Sauvegarde Base de Données'),
        ('CRITICAL_CONFIG', 'Changement Configuration Critique'),
        ('ORG_CREATED', 'Création Organisation'),
        ('PLAN_CHANGED', 'Changement de Plan'),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='admin_actions_performed'
    )
    action_type = models.CharField(max_length=50, choices=ACTION_TYPES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # SaaS : scope par organisation
    organization = models.ForeignKey(
        'tenants.Organization',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='audit_logs',
        verbose_name="Organisation",
    )
    
    # Pour lier à n'importe quel objet (User, Exam, etc.)
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True)
    object_id = models.CharField(max_length=255, null=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Log d'Audit"
        verbose_name_plural = "Logs d'Audit"

    def __str__(self):
        return f"{self.actor} - {self.action_type} - {self.timestamp}"
