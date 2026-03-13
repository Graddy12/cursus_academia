"""
exams/models.py — Système d'évaluation expert.
"""
import uuid
import random
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.core.models import BaseModel

class Exam(BaseModel):
    """
    Examen structuré avec durée et options de randomisation.
    """
    title = models.CharField(max_length=300, verbose_name=_("Titre de l'examen"))
    description = models.TextField(blank=True, verbose_name=_("Description / Consignes"))
    
    classroom = models.ForeignKey(
        'classes.Classroom',
        on_delete=models.CASCADE,
        related_name='exams',
        verbose_name=_("Classe concernée"),
        null=True, blank=True
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exams_created',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_("Enseignant"),
        null=True, blank=True
    )
    
    total_duration = models.PositiveIntegerField(
        help_text=_("Durée totale en minutes"),
        verbose_name=_("Durée totale"),
        null=True, blank=True
    )
    
    is_randomized = models.BooleanField(
        default=True,
        verbose_name=_("Questions aléatoires")
    )
    
    passing_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=50.00,
        verbose_name=_("Score de réussite (%)")
    )
    
    is_published = models.BooleanField(default=False, verbose_name=_("Publié"))
    
    # Programmation de l'évaluation
    available_from = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_("Disponible à partir de"),
        help_text=_("Date et heure de démarrage de l'évaluation")
    )
    
    available_until = models.DateTimeField(
        null=True, blank=True,
        verbose_name=_("Disponible jusqu'à"),
        help_text=_("Date et heure de fin de l'évaluation")
    )
    
    TIME_PER_QUESTION_CHOICES = [
        (None, _("Durée totale de l'évaluation")),
        (20, _("20 secondes par question")),
        (30, _("30 secondes par question")),
        (60, _("1 minute par question")),
        (90, _("1 minute 30 par question")),
        (120, _("2 minutes par question")),
        (180, _("3 minutes par question")),
    ]
    
    time_per_question = models.PositiveIntegerField(
        null=True, blank=True,
        choices=TIME_PER_QUESTION_CHOICES,
        verbose_name=_("Temps par question (secondes)"),
        help_text=_("Temps de réflexion par question (optionnel)")
    )

    # Fonctionnalités avancées
    shuffle_choices = models.BooleanField(default=True, verbose_name=_("Mélanger les réponses"))
    secure_mode = models.BooleanField(default=False, verbose_name=_("Mode examen sécurisé (Anti-triche)"))
    max_attempts = models.PositiveIntegerField(default=1, verbose_name=_("Tentatives maximales"))
    show_feedback_immediately = models.BooleanField(default=False, verbose_name=_("Feedback automatique immédiat"))

    class Meta:
        verbose_name = _("Évaluation")
        verbose_name_plural = _("Évaluations")

    def __str__(self):
        return self.title

class QuestionBank(BaseModel):
    """Banque de questions réutilisables par sujet ou département."""
    title = models.CharField(max_length=200)
    subject = models.ForeignKey('academic.Subject', on_delete=models.SET_NULL, null=True, blank=True)
    department = models.ForeignKey('academic.Department', on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # ─── Rattachement SaaS ────────────────────────────────────────────────────
    organization = models.ForeignKey(
        'tenants.Organization',
        on_delete=models.CASCADE,
        related_name='question_banks',
        verbose_name=_("Organisation"),
        null=True, blank=True,
    )
    
    class Meta:
        verbose_name = _("Banque de questions")
        verbose_name_plural = _("Banques de questions")

    def __str__(self):
        return self.title
    
    def is_available_now(self):
        """Vérifie si l'évaluation est disponible actuellement."""
        now = timezone.now()
        
        # Si disponible_from est défini, l'éval n'a pas commencé
        if self.available_from and now < self.available_from:
            return False
        
        # Si disponible_until est défini, l'éval est terminée
        if self.available_until and now > self.available_until:
            return False
        
        return True
    
    def get_availability_status(self):
        """Retourne le statut de disponibilité (texte)."""
        now = timezone.now()
        
        if self.available_from and now < self.available_from:
            return "not_started"
        if self.available_until and now > self.available_until:
            return "ended"
        
        return "available"

class Question(BaseModel):
    """
    Question supportant différents types : QCM, Texte, Code.
    """
    TYPES = [
        ('mcq', _('QCM')),
        ('text', _('Texte ouvert')),
        ('code', _('Code informatique')),
    ]
    
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField(verbose_name=_("Énoncé"))
    question_type = models.CharField(max_length=10, choices=TYPES, verbose_name=_("Type"))
    points = models.DecimalField(max_digits=5, decimal_places=2, default=1.00)
    
    duration_limit = models.PositiveIntegerField(
        null=True, blank=True,
        help_text=_("Secondes max pour cette question (optionnel)")
    )
    
    correct_solution = models.TextField(
        blank=True, help_text=_("La bonne réponse pour le texte ou le code (pour référence)")
    )

    class Meta:
        verbose_name = _("Question")
        verbose_name_plural = _("Questions")
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.get_question_type_display()}] {self.text[:50]}"

class Choice(BaseModel):
    """Options pour les QCM."""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

class ExamAttempt(BaseModel):
    """
    Session d'examen d'un étudiant. Gère le timer et empêche la triche.
    """
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)
    is_submitted = models.BooleanField(default=False)
    
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    
    class Meta:
        ordering = ['-start_time']

    @property
    def time_remaining(self):
        """Calcul du temps restant côté serveur."""
        if self.is_submitted:
            return 0
        expiry = self.start_time + timezone.timedelta(minutes=self.exam.total_duration)
        remaining = (expiry - timezone.now()).total_seconds()
        return max(0, int(remaining))

    def is_expired(self):
        return self.time_remaining <= 0

class Answer(BaseModel):
    """Réponse d'un étudiant à une question spécifique."""
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    
    # Pour QCM
    selected_choice = models.ForeignKey(Choice, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Pour Texte / Code
    text_content = models.TextField(blank=True)
    
    score_earned = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)

    def auto_grade(self):
        """Correction automatique pour QCM."""
        if self.question.question_type == 'mcq':
            if self.selected_choice and self.selected_choice.is_correct:
                self.score_earned = self.question.points
            else:
                self.score_earned = 0
        self.save()
