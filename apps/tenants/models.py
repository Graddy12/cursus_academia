"""
tenants/models.py — Multi-tenancy SaaS : Organisations, Plans et Abonnements.
Chaque université/faculté est une Organisation (tenant) isolée.
"""
import secrets
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from apps.core.models import BaseModel


class Plan(BaseModel):
    """
    Plan d'abonnement SaaS avec limites de ressources.
    """
    name = models.CharField(max_length=100, unique=True, verbose_name=_("Nom du plan"))
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True, verbose_name=_("Description"))
    price_monthly = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name=_("Prix mensuel (USD)")
    )
    price_yearly = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name=_("Prix annuel (USD)")
    )

    # Limites du plan
    max_users = models.PositiveIntegerField(
        default=50,
        verbose_name=_("Nombre max d'utilisateurs"),
        help_text=_("0 = illimité")
    )
    max_classes = models.PositiveIntegerField(
        default=10,
        verbose_name=_("Nombre max de classes"),
        help_text=_("0 = illimité")
    )
    max_storage_mb = models.PositiveIntegerField(
        default=500,
        verbose_name=_("Stockage max (Mo)"),
        help_text=_("0 = illimité")
    )
    max_exams_per_month = models.PositiveIntegerField(
        default=20,
        verbose_name=_("Examens max par mois"),
        help_text=_("0 = illimité")
    )

    # Fonctionnalités
    has_advanced_analytics = models.BooleanField(default=False, verbose_name=_("Analytiques avancées"))
    has_custom_branding = models.BooleanField(default=False, verbose_name=_("Branding personnalisé"))
    has_api_access = models.BooleanField(default=False, verbose_name=_("Accès API"))
    has_priority_support = models.BooleanField(default=False, verbose_name=_("Support prioritaire"))
    has_export_features = models.BooleanField(default=True, verbose_name=_("Export PDF/Excel"))

    is_active = models.BooleanField(default=True, verbose_name=_("Actif"))
    is_featured = models.BooleanField(default=False, verbose_name=_("Mis en avant"))

    class Meta:
        verbose_name = _("Plan d'abonnement")
        verbose_name_plural = _("Plans d'abonnement")
        ordering = ['max_users']

    def __str__(self):
        return self.name


class Organization(BaseModel):
    """
    Représente une université, faculté ou institution.
    C'est le tenant principal pour l'isolation des données.
    """
    name = models.CharField(max_length=255, verbose_name=_("Nom de l'institution"))
    slug = models.SlugField(
        max_length=100, unique=True,
        verbose_name=_("Identifiant URL"),
        help_text=_("Utilisé dans l'URL : app.cursus.com/org/mon-universite/")
    )
    logo = models.ImageField(
        upload_to='tenants/logos/', null=True, blank=True,
        verbose_name=_("Logo")
    )
    favicon = models.ImageField(
        upload_to='tenants/favicons/', null=True, blank=True,
        verbose_name=_("Favicon")
    )
    description = models.TextField(blank=True, verbose_name=_("Description"))
    website = models.URLField(blank=True, verbose_name=_("Site web"))

    # Contact
    email = models.EmailField(verbose_name=_("Email de contact"))
    phone = models.CharField(max_length=30, blank=True, verbose_name=_("Téléphone"))
    address = models.TextField(blank=True, verbose_name=_("Adresse"))
    country = models.CharField(max_length=100, blank=True, verbose_name=_("Pays"))
    city = models.CharField(max_length=100, blank=True, verbose_name=_("Ville"))

    # Branding personnalisé
    primary_color = models.CharField(
        max_length=7, default='#1a73e8',
        verbose_name=_("Couleur principale"),
        help_text=_("Code hexadécimal, ex: #1a73e8")
    )
    secondary_color = models.CharField(
        max_length=7, default='#34a853',
        verbose_name=_("Couleur secondaire")
    )

    # Propriétaire (celui qui a créé l'organisation)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_organizations',
        verbose_name=_("Propriétaire"),
        null=True, blank=True,
    )

    # Configuration
    timezone = models.CharField(max_length=50, default='Africa/Lagos', verbose_name=_("Fuseau horaire"))
    language = models.CharField(max_length=10, default='fr', verbose_name=_("Langue"))
    academic_year_format = models.CharField(
        max_length=20, default='YYYY-YYYY',
        verbose_name=_("Format année académique")
    )

    is_active = models.BooleanField(default=True, verbose_name=_("Active"))
    is_verified = models.BooleanField(
        default=False,
        verbose_name=_("Vérifiée"),
        help_text=_("L'institution a été vérifiée par l'équipe CURSUS ACADEMIA")
    )

    class Meta:
        verbose_name = _("Organisation")
        verbose_name_plural = _("Organisations")
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
            # Assurer l'unicité
            base_slug = self.slug
            counter = 1
            while Organization.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)

    @property
    def user_count(self):
        return self.members.count()

    @property
    def active_subscription(self):
        return self.subscriptions.filter(status__in=['active', 'trial']).first()

    @property
    def current_plan(self):
        sub = self.active_subscription
        return sub.plan if sub else None

    def can_add_user(self):
        plan = self.current_plan
        if not plan or plan.max_users == 0:
            return True
        return self.user_count < plan.max_users

    def can_add_class(self):
        plan = self.current_plan
        if not plan or plan.max_classes == 0:
            return True
        from apps.classes.models import Classroom
        count = Classroom.objects.filter(teacher__organization=self).count()
        return count < plan.max_classes


class Subscription(BaseModel):
    """
    Abonnement d'une organisation à un plan.
    """
    STATUS_CHOICES = [
        ('active', _('Actif')),
        ('trial', _('Période d\'essai')),
        ('past_due', _('Paiement en retard')),
        ('cancelled', _('Annulé')),
        ('expired', _('Expiré')),
    ]
    BILLING_CHOICES = [
        ('monthly', _('Mensuel')),
        ('yearly', _('Annuel')),
    ]

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE,
        related_name='subscriptions',
        verbose_name=_("Organisation")
    )
    plan = models.ForeignKey(
        Plan, on_delete=models.PROTECT,
        related_name='subscriptions',
        verbose_name=_("Plan")
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='trial',
        verbose_name=_("Statut")
    )
    billing_cycle = models.CharField(
        max_length=10, choices=BILLING_CHOICES, default='monthly',
        verbose_name=_("Cycle de facturation")
    )
    trial_ends_at = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_("Fin de la période d'essai")
    )
    current_period_start = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_("Début de la période en cours")
    )
    current_period_end = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_("Fin de la période en cours")
    )

    class Meta:
        verbose_name = _("Abonnement")
        verbose_name_plural = _("Abonnements")
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.organization.name} — {self.plan.name} ({self.get_status_display()})"

    @property
    def is_valid(self):
        from django.utils import timezone
        if self.status == 'active':
            return True
        if self.status == 'trial' and self.trial_ends_at:
            return timezone.now() < self.trial_ends_at
        return False


class OrganizationInvitation(BaseModel):
    """
    Invitation pour rejoindre une organisation.
    Utilisée par les admins d'org pour inviter professeurs et étudiants.
    """
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE,
        related_name='invitations',
        verbose_name=_("Organisation")
    )
    email = models.EmailField(verbose_name=_("Email invité"))
    role = models.CharField(
        max_length=10,
        choices=[('teacher', 'Professeur'), ('student', 'Étudiant')],
        verbose_name=_("Rôle attribué")
    )
    token = models.CharField(max_length=64, unique=True, verbose_name=_("Token"))
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, verbose_name=_("Invité par")
    )
    is_accepted = models.BooleanField(default=False, verbose_name=_("Acceptée"))

    class Meta:
        verbose_name = _("Invitation")
        verbose_name_plural = _("Invitations")

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = secrets.token_urlsafe(48)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Invitation {self.email} → {self.organization.name}"
