"""
Tests de sécurité et de validation pour le module TP.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from apps.users.models import CustomUser
from apps.classes.models import Classroom
from .models import Assignment, Submission, Grade
import datetime

class TPSecurityTests(TestCase):
    def setUp(self):
        # Utilisateurs
        self.teacher = CustomUser.objects.create_user(
            email='prof@tp.com', username='prof_tp', password='password', role='teacher'
        )
        self.student = CustomUser.objects.create_user(
            email='eleve@tp.com', username='eleve_tp', password='password', role='student'
        )
        self.other_student = CustomUser.objects.create_user(
            email='other@tp.com', username='other_tp', password='password', role='student'
        )
        
        # Classe
        self.classroom = Classroom.objects.create(name="Classe TP", teacher=self.teacher)
        self.classroom.students.add(self.student)
        
        # TP
        self.tp = Assignment.objects.create(
            title="TP Python",
            description="Faire un script",
            classroom=self.classroom,
            created_by=self.teacher,
            deadline=timezone.now() + datetime.timedelta(days=1)
        )
        
        self.client = Client()

    def test_student_cannot_submit_after_deadline(self):
        """Un étudiant ne peut pas soumettre après la deadline."""
        self.tp.deadline = timezone.now() - datetime.timedelta(days=1)
        self.tp.save()
        
        self.client.login(email='eleve@tp.com', password='password')
        test_file = SimpleUploadedFile("test.txt", b"content")
        
        response = self.client.post(reverse('assignments:tp_submit', kwargs={'tp_id': self.tp.pk}), {
            'file': test_file
        })
        
        self.assertEqual(Submission.objects.count(), 0)

    def test_student_cannot_access_other_submission(self):
        """Un étudiant ne peut pas télécharger le rendu d'un autre."""
        # Création d'une soumission pour l'étudiant 1
        sub = Submission.objects.create(
            assignment=self.tp, student=self.student, file=SimpleUploadedFile("sub.txt", b"data")
        )
        
        # Tentative d'accès par l'étudiant 2
        self.client.login(email='other@tp.com', password='password')
        response = self.client.get(reverse('assignments:tp_download', kwargs={'submission_id': sub.pk}))
        
        self.assertEqual(response.status_code, 403) # PermissionDenied

    def test_teacher_can_grade_submission(self):
        """Le professeur créateur peut noter le TP."""
        sub = Submission.objects.create(
            assignment=self.tp, student=self.student, file=SimpleUploadedFile("sub.txt", b"data")
        )
        
        self.client.login(email='prof@tp.com', password='password')
        response = self.client.post(reverse('assignments:tp_grade', kwargs={'submission_id': sub.pk}), {
            'score': 15,
            'feedback': 'Bon travail'
        })
        
        self.assertEqual(Grade.objects.count(), 1)
        self.assertEqual(Grade.objects.first().score, 15)
