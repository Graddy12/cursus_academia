"""
users/models.py — Modèles d'authentification et profils utilisateurs.
CustomUser : login par email, rôle (admin/teacher/student/researcher)
StudentProfile / TeacherProfile / ResearcherProfile : informations spécifiques à chaque rôle
"""
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from apps.core.models import BaseModel
from .managers import CustomUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    Utilisateur custom avec login par email et système de rôles.
    Chaque utilisateur est rattaché à une Organisation (tenant SaaS).
    """
    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('teacher', 'Professeur'),
        ('student', 'Étudiant'),
        ('researcher', 'Chercheur'),
    ]

    email = models.EmailField(unique=True, verbose_name="Adresse email")
    username = models.CharField(max_length=50, unique=True, verbose_name="Nom d'utilisateur")
    first_name = models.CharField(max_length=100, verbose_name="Prénom")
    last_name = models.CharField(max_length=100, verbose_name="Nom")
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        verbose_name="Rôle",
    )

    # ─── Rattachement SaaS ────────────────────────────────────────────
    organization = models.ForeignKey(
        'tenants.Organization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members',
        verbose_name="Organisation",
    )
    is_platform_admin = models.BooleanField(
        default=False,
        verbose_name="Admin plateforme SaaS",
        help_text="Accès à l'administration globale de la plateforme (cross-tenant)."
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        null=True,
        blank=True,
        verbose_name="Photo de profil",
    )
    bio = models.TextField(blank=True, verbose_name="Biographie")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    website = models.URLField(blank=True, verbose_name="Site web")
    linkedin = models.URLField(blank=True, verbose_name="LinkedIn")
    github = models.URLField(blank=True, verbose_name="GitHub")

    is_active = models.BooleanField(default=True, verbose_name="Actif")
    is_staff = models.BooleanField(default=False, verbose_name="Staff")
    date_joined = models.DateTimeField(auto_now_add=True, verbose_name="Date d'inscription")

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name', 'role']

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_teacher(self):
        return self.role == 'teacher'

    @property
    def is_student(self):
        return self.role == 'student'

    @property
    def is_researcher(self):
        return self.role == 'researcher'

    @property
    def is_org_admin(self):
        """Est administrateur de son organisation."""
        if not self.organization:
            return False
        return self.role == 'admin' or self.organization.owner_id == self.pk


class StudentProfile(BaseModel):
    """
    Profil étendu pour les étudiants.
    Lié à CustomUser via OneToOneField.
    """
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='student_profile',
        verbose_name="Utilisateur",
    )
    student_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Matricule",
    )
    promotion = models.ForeignKey(
        'academic.Promotion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students',
        verbose_name="Promotion",
    )
    enrollment_year = models.PositiveIntegerField(verbose_name="Année d'entrée")

    class Meta:
        verbose_name = "Profil étudiant"
        verbose_name_plural = "Profils étudiants"

    def __str__(self):
        return f"Étudiant : {self.user.get_full_name()} ({self.student_id})"


class TeacherProfile(BaseModel):
    """
    Profil étendu pour les professeurs.
    Lié à CustomUser via OneToOneField.
    """
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='teacher_profile',
        verbose_name="Utilisateur",
    )
    teacher_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Identifiant enseignant",
    )
    grade = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Grade académique",
    )
    department = models.ForeignKey(
        'academic.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teachers',
        verbose_name="Département",
    )
    specialization = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Domaine d'enseignement",
    )

    class Meta:
        verbose_name = "Profil professeur"
        verbose_name_plural = "Profils professeurs"

    def __str__(self):
        return f"Prof : {self.user.get_full_name()} — {self.specialization}"


class ResearcherProfile(BaseModel):
    """
    Profil étendu pour les chercheurs.
    Lié à CustomUser via OneToOneField.
    """
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='researcher_profile',
        verbose_name="Utilisateur",
    )
    research_field = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Domaine de recherche",
    )

    class Meta:
        verbose_name = "Profil chercheur"
        verbose_name_plural = "Profils chercheurs"

    def __str__(self):
        return f"Chercheur : {self.user.get_full_name()} — {self.research_field}"
