"""
Tests de sécurité pour le module Classes.
"""
from django.test import TestCase, Client
from django.urls import reverse
from apps.users.models import CustomUser
from .models import Classroom

class ClassSecurityTests(TestCase):
    def setUp(self):
        # Création des utilisateurs
        self.teacher = CustomUser.objects.create_user(
            email='prof@test.com', username='prof', password='password', role='teacher'
        )
        self.other_teacher = CustomUser.objects.create_user(
            email='other_prof@test.com', username='other_prof', password='password', role='teacher'
        )
        self.student = CustomUser.objects.create_user(
            email='student@test.com', username='student', password='password', role='student'
        )
        
        # Création d'une classe
        self.classroom = Classroom.objects.create(
            name="Classe Test",
            teacher=self.teacher
        )
        
        self.client = Client()

    def test_teacher_can_create_class(self):
        """Un professeur peut créer une classe."""
        self.client.login(email='prof@test.com', password='password')
        response = self.client.post(reverse('classes:create'), {'name': 'Nouvelle Classe'})
        self.assertEqual(Classroom.objects.count(), 2)

    def test_student_cannot_create_class(self):
        """Un étudiant ne peut PAS créer de classe."""
        self.client.login(email='student@test.com', password='password')
        response = self.client.post(reverse('classes:create'), {'name': 'Classe Interdite'})
        # Redirigé par user_passes_test car role != teacher
        self.assertEqual(Classroom.objects.count(), 1)

    def test_student_can_join_with_code(self):
        """Un étudiant peut rejoindre avec le bon code."""
        self.client.login(email='student@test.com', password='password')
        code = self.classroom.invitation_code
        response = self.client.post(reverse('classes:join'), {'code': code})
        self.assertTrue(self.classroom.students.filter(id=self.student.id).exists())

    def test_security_access_other_teacher_class(self):
        """Un prof ne peut pas voir le détail d'une classe qui n'est pas la sienne."""
        self.client.login(email='other_prof@test.com', password='password')
        response = self.client.get(reverse('classes:detail', kwargs={'pk': self.classroom.pk}))
        self.assertEqual(response.status_code, 302) # Redirection car accès refusé

    def test_student_can_leave_class(self):
        """Un étudiant peut quitter la classe."""
        self.classroom.students.add(self.student)
        self.client.login(email='student@test.com', password='password')
        response = self.client.post(reverse('classes:leave', kwargs={'pk': self.classroom.pk}))
        self.assertFalse(self.classroom.students.filter(id=self.student.id).exists())
