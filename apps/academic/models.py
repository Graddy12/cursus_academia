"""
academic/models.py — Gestion de la structure académique.
Department, Promotion, Semester, Subject, Enrollment.
"""
from django.db import models
from apps.core.models import BaseModel


class Department(BaseModel):
    """Département / Filière de l'université."""
    name = models.CharField(max_length=200, verbose_name="Nom")
    code = models.CharField(max_length=10, verbose_name="Code")
    description = models.TextField(blank=True, verbose_name="Description")

    # ─── Rattachement SaaS ────────────────────────────────────────────────────
    organization = models.ForeignKey(
        'tenants.Organization',
        on_delete=models.CASCADE,
        related_name='departments',
        verbose_name="Organisation",
        null=True, blank=True,
    )

    head = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='headed_departments',
        verbose_name="Chef de département",
    )

    class Meta:
        verbose_name = "Département"
        verbose_name_plural = "Départements"
        ordering = ['name']
        unique_together = ('organization', 'code')

    def __str__(self):
        return f"{self.code} — {self.name}"


class Promotion(BaseModel):
    """
    Groupe d'étudiants d'une même année et filière.
    Ex : L3 Informatique 2024-2025
    """
    LEVEL_CHOICES = [
        ('L1', 'Licence 1'),
        ('L2', 'Licence 2'),
        ('L3', 'Licence 3'),
        ('M1', 'Master 1'),
        ('M2', 'Master 2'),
    ]
    name = models.CharField(max_length=200, verbose_name="Nom de la promotion")
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='promotions',
        verbose_name="Département",
    )
    level = models.CharField(
        max_length=5,
        choices=LEVEL_CHOICES,
        verbose_name="Niveau",
    )
    academic_year = models.CharField(
        max_length=9,
        verbose_name="Année académique",
        help_text="Format : 2024-2025",
    )

    class Meta:
        verbose_name = "Promotion"
        verbose_name_plural = "Promotions"
        unique_together = ('department', 'level', 'academic_year')
        ordering = ['academic_year', 'level']

    def __str__(self):
        return f"{self.name} — {self.academic_year}"


class Semester(BaseModel):
    """Semestre rattaché à une promotion."""
    name = models.CharField(max_length=50, verbose_name="Nom")
    promotion = models.ForeignKey(
        Promotion,
        on_delete=models.CASCADE,
        related_name='semesters',
        verbose_name="Promotion",
    )
    start_date = models.DateField(verbose_name="Date de début")
    end_date = models.DateField(verbose_name="Date de fin")
    is_active = models.BooleanField(default=False, verbose_name="En cours")

    class Meta:
        verbose_name = "Semestre"
        verbose_name_plural = "Semestres"
        ordering = ['start_date']

    def __str__(self):
        return f"{self.name} — {self.promotion}"


class Subject(BaseModel):
    """Matière / Unité d'Enseignement (UE)."""
    name = models.CharField(max_length=200, verbose_name="Intitulé")
    code = models.CharField(max_length=20, verbose_name="Code UE")
    credits = models.PositiveIntegerField(default=3, verbose_name="Crédits ECTS")
    description = models.TextField(blank=True, verbose_name="Description")
    teacher = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='taught_subjects',
        verbose_name="Enseignant",
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name='subjects',
        verbose_name="Semestre",
    )

    class Meta:
        verbose_name = "Matière"
        verbose_name_plural = "Matières"
        ordering = ['semester', 'name']

    def __str__(self):
        return f"[{self.code}] {self.name}"


class Enrollment(BaseModel):
    """Inscription d'un étudiant à une matière."""
    student = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name="Étudiant",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name="Matière",
    )

    class Meta:
        verbose_name = "Inscription"
        verbose_name_plural = "Inscriptions"
        unique_together = ('student', 'subject')

    def __str__(self):
        return f"{self.student} inscrit à {self.subject}"


class GradingSheet(BaseModel):
    """
    Fiche de cotation centralisée soumise par les professeurs pour une classe.
    Contient les notes finales pour validation administrative.
    """
    STATUS_CHOICES = [
        ('draft', 'Brouillon'),
        ('submitted', 'Soumis'),
        ('approved', 'Approuvé'),
        ('rejected', 'Rejeté'),
    ]
    
    teacher = models.ForeignKey(
        'users.CustomUser', 
        on_delete=models.CASCADE, 
        related_name='grading_sheets',
        verbose_name="Enseignant"
    )
    classroom = models.ForeignKey(
        'classes.Classroom', 
        on_delete=models.CASCADE, 
        related_name='grading_sheets',
        verbose_name="Classe"
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='grading_sheets',
        verbose_name="Semestre"
    )
    file = models.FileField(
        upload_to='grading_sheets/', 
        verbose_name="Fichier de cotation (PDF/Excel)"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='submitted',
        verbose_name="Statut"
    )
    reviewed_by = models.ForeignKey(
        'users.CustomUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='reviewed_sheets',
        verbose_name="Révisé par"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="Date de révision")
    rejection_reason = models.TextField(blank=True, verbose_name="Motif de rejet")

    class Meta:
        verbose_name = "Fiche de Cotation"
        verbose_name_plural = "Fiches de Cotation"
        ordering = ['-created_at']

    def __str__(self):
        return f"Cotation {self.classroom.name} — {self.teacher.get_full_name()}"
