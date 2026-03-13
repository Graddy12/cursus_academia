"""
core/models.py — Modèles utilitaires partagés, y compris le chat privé.
"""
import uuid
from django.db import models
from django.conf import settings

class BaseModel(models.Model):
    """
    Classe de base abstraite pour tous les modèles du projet.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

class Message(BaseModel):
    """
    Modèle pour le chat privé étudiant <-> étudiant.
    """
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name="Expéditeur"
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_messages',
        verbose_name="Destinataire"
    )
    content = models.TextField(verbose_name="Contenu du message")
    is_read = models.BooleanField(default=False, verbose_name="Lu")

    class Meta:
        verbose_name = "Message"
        verbose_name_plural = "Messages"
        ordering = ['created_at']

    def __str__(self):
        return f"De {self.sender} à {self.recipient} ({self.created_at})"

class SystemAnnouncement(BaseModel):
    """Annonces globales diffusées aux utilisateurs (globales ou par organisation)."""
    LEVEL_CHOICES = [
        ('info', 'Information'),
        ('warning', 'Alerte / Rappel'),
        ('danger', 'Urgent / Critique'),
    ]
    TARGET_CHOICES = [
        ('all', 'Tout le monde'),
        ('student', 'Étudiants uniquement'),
        ('teacher', 'Professeurs uniquement'),
    ]
    title = models.CharField(max_length=200)
    content = models.TextField()
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='info')
    target_role = models.CharField(max_length=10, choices=TARGET_CHOICES, default='all')
    is_active = models.BooleanField(default=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    # SaaS : annonce globale (org=null) ou par organisation
    organization = models.ForeignKey(
        'tenants.Organization',
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='announcements',
        verbose_name="Organisation",
        help_text="Laisser vide pour une annonce globale plateforme."
    )

    def __str__(self):
        return self.title

class SystemSettings(models.Model):
    """Paramètres globaux du système (Singleton) ou par organisation."""
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(default="Le système est actuellement en maintenance pour amélioration. Revenez bientôt.")
    
    # SaaS : settings par organisation (null = settings globaux plateforme)
    organization = models.OneToOneField(
        'tenants.Organization',
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='settings',
        verbose_name="Organisation",
    )

    def save(self, *args, **kwargs):
        if not self.organization:
            # Singleton pour les settings globaux
            self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls, organization=None):
        if organization:
            obj, created = cls.objects.get_or_create(organization=organization)
            return obj
        obj, created = cls.objects.get_or_create(pk=1, organization=None)
        return obj

    class Meta:
        verbose_name = "Paramètres Système"
        verbose_name_plural = "Paramètres Système"
