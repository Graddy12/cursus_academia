from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
import random
from .models import Exam, Question, Choice, ExamAttempt, Answer
from apps.classes.models import Classroom

def teacher_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.role == 'teacher')(function)

@login_required
@teacher_required
def exam_create(request, class_id):
    """Créer un examen pour une classe."""
    classroom = get_object_or_404(Classroom, pk=class_id, teacher=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        duration = request.POST.get('total_duration')
        passing_score = request.POST.get('passing_score', 50)
        max_attempts = request.POST.get('max_attempts', 1)
        time_per_question = request.POST.get('time_per_question')
        available_from = request.POST.get('available_from')
        available_until = request.POST.get('available_until')
        is_randomized = request.POST.get('is_randomized') == 'on'
        shuffle_choices = request.POST.get('shuffle_choices') == 'on'
        secure_mode = request.POST.get('secure_mode') == 'on'
        
        if title and duration:
            exam = Exam.objects.create(
                title=title,
                description=description,
                classroom=classroom,
                created_by=request.user,
                total_duration=duration,
                passing_score=passing_score,
                max_attempts=max_attempts,
                time_per_question=time_per_question if time_per_question else None,
                available_from=available_from if available_from else None,
                available_until=available_until if available_until else None,
                is_randomized=is_randomized,
                shuffle_choices=shuffle_choices,
                secure_mode=secure_mode,
                is_published=True
            )
            messages.success(request, f"L'examen '{exam.title}' a été créé. Vous pouvez maintenant ajouter des questions.")
            return redirect('exams:add_questions', exam_id=exam.pk)
            
    return render(request, 'exams/exam_form.html', {'classroom': classroom})

@login_required
@teacher_required
def add_questions(request, exam_id):
    """Interface pour ajouter des questions à un examen."""
    exam = get_object_or_404(Exam, pk=exam_id, created_by=request.user)
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_type = request.POST.get('question_type', 'mcq')
        points = request.POST.get('points', 1)
        
        if question_text:
            question = Question.objects.create(
                exam=exam,
                text=question_text,
                question_type=question_type,
                points=points
            )
            
            # Si c'est un QCM, on ajoute les choix
            if question_type == 'mcq':
                choices = request.POST.getlist('choices[]')
                correct_index = int(request.POST.get('correct_choice', 0))
                
                for i, choice_text in enumerate(choices):
                    if choice_text.strip():
                        Choice.objects.create(
                            question=question,
                            text=choice_text,
                            is_correct=(i == correct_index)
                        )
            
            messages.success(request, "Question ajoutée avec succès.")
            return redirect('exams:add_questions', exam_id=exam_id)
            
    questions = exam.questions.all().prefetch_related('choices')
    return render(request, 'exams/add_questions.html', {
        'exam': exam,
        'questions': questions
    })

@login_required
def exam_list(request):
    """Liste des examens disponibles pour la classe de l'étudiant."""
    if request.user.role == 'student':
        exams = Exam.objects.filter(classroom__students=request.user, is_published=True)
    else:
        exams = Exam.objects.filter(created_by=request.user)
    return render(request, 'exams/exam_list.html', {'exams': exams})

@login_required
def exam_start(request, exam_id):
    """Initialise ou reprend une tentative d'examen."""
    exam = get_object_or_404(Exam, pk=exam_id, is_published=True)
    # Récupérer toutes les tentatives de l'étudiant pour cet examen
    all_attempts = ExamAttempt.objects.filter(student=request.user, exam=exam)
    total_attempts_count = all_attempts.count()
    
    # Chercher une tentative active (non soumise et non expirée)
    active_attempt = all_attempts.filter(is_submitted=False).first()
    
    if active_attempt:
        if active_attempt.is_expired():
            active_attempt.is_submitted = True
            active_attempt.save()
            # On continue pour voir si une nouvelle tentative est possible
        else:
            return redirect('exams:taking', attempt_id=active_attempt.id)
    
    # Re-compter après avoir potentiellement fermé une tentative expirée
    # Mais ici on veut le nombre total de tentatives ENTAMÉES
    if total_attempts_count >= exam.max_attempts:
        # Si on a déjà tout fait, on redirige vers le résultat de la dernière tentative
        last_submitted = all_attempts.filter(is_submitted=True).order_by('-end_time').first()
        if last_submitted:
            messages.info(request, "Nombre maximal de tentatives atteint. Voici votre dernier résultat.")
            return redirect('exams:result', attempt_id=last_submitted.id)
        else:
            messages.error(request, f"Vous avez déjà épuisé vos {exam.max_attempts} tentative(s).")
            return redirect('exams:exam_list')
        
    # Créer une nouvelle tentative
    attempt = ExamAttempt.objects.create(
        student=request.user,
        exam=exam,
        start_time=timezone.now()
    )
    
    return redirect('exams:taking', attempt_id=attempt.id)

@login_required
@teacher_required
def toggle_exam_status(request, exam_id):
    """Publie ou dépublie un examen."""
    exam = get_object_or_404(Exam, pk=exam_id, created_by=request.user)
    exam.is_published = not exam.is_published
    exam.save()
    status = "publié" if exam.is_published else "dépublié"
    messages.success(request, f"L'examen '{exam.title}' est maintenant {status}.")
    return redirect('exams:exam_list')

@login_required
@teacher_required
def delete_question(request, question_id):
    """Supprime une question d'un examen."""
    question = get_object_or_404(Question, pk=question_id, exam__created_by=request.user)
    exam_id = question.exam.pk
    question.delete()
    messages.success(request, "La question a été supprimée.")
    return redirect('exams:add_questions', exam_id=exam_id)

@login_required
def exam_taking(request, attempt_id):
    """Interface de passage d'examen avec wizard et timer."""
    attempt = get_object_or_404(ExamAttempt, pk=attempt_id, student=request.user)
    
    if attempt.is_submitted or attempt.is_expired():
        if not attempt.is_submitted:
            attempt.is_submitted = True
            attempt.save()
        return redirect('exams:result', attempt_id=attempt.id)

    questions = attempt.exam.questions.all().prefetch_related('choices')
    if attempt.exam.is_randomized:
        questions = list(questions)
        random_gen = random.Random(attempt.id.int)
        random_gen.shuffle(questions)

    total_attempts = ExamAttempt.objects.filter(student=request.user, exam=attempt.exam).count()

    if request.method == 'POST':
        with transaction.atomic():
            total_earned = 0
            for question in questions:
                if question.question_type == 'mcq':
                    choice_id = request.POST.get(f'q_{question.id}')
                    if choice_id:
                        selected_choice = Choice.objects.filter(id=choice_id).first()
                        answer, _ = Answer.objects.get_or_create(attempt=attempt, question=question)
                        answer.selected_choice = selected_choice
                        answer.auto_grade()
                        total_earned += answer.score_earned
                else:
                    text_ans = request.POST.get(f'q_{question.id}', '')
                    answer, _ = Answer.objects.get_or_create(attempt=attempt, question=question)
                    answer.text_content = text_ans
                    answer.save()
                    # Les questions ouvertes/code nécessitent une correction manuelle ou restent à 0
            
            attempt.is_submitted = True
            attempt.end_time = timezone.now()
            attempt.score = total_earned
            attempt.save()
            return redirect('exams:result', attempt_id=attempt.id)

    return render(request, 'exams/exam_taking.html', {
        'attempt': attempt,
        'questions': questions,
        'time_left': attempt.time_remaining,
        'total_attempts': total_attempts
    })

@login_required
def exam_result(request, attempt_id):
    """Affiche le score final et la correction MCQ."""
    attempt = get_object_or_404(ExamAttempt, pk=attempt_id, student=request.user)
    
    if not attempt.is_submitted:
        return redirect('exams:taking', attempt_id=attempt.id)
        
    answers = attempt.answers.select_related('question', 'selected_choice')
    total_score = sum(a.score_earned for a in answers)
    max_possible = sum(q.points for q in attempt.exam.questions.all())
    
    percent = (total_score / max_possible * 100) if max_possible > 0 else 0
    is_passed = percent >= attempt.exam.passing_score

    return render(request, 'exams/exam_result.html', {
        'attempt': attempt,
        'answers': answers,
        'total_score': total_score,
        'max_possible': max_possible,
        'percent': percent,
        'is_passed': is_passed
    })

@login_required
@teacher_required
def exam_stats(request, exam_id):
    """Calcule des statistiques avancées pour un examen."""
    exam = get_object_or_404(Exam, pk=exam_id, created_by=request.user)
    attempts = ExamAttempt.objects.filter(exam=exam, is_submitted=True).select_related('student')
    
    # Calcul manuel des scores pour éviter trop de requêtes complexes
    results = []
    total_percent = 0
    pass_count = 0
    scores = []
    
    max_possible = sum(q.points for q in exam.questions.all())
    
    for attempt in attempts:
        answers = attempt.answers.all()
        total_score = sum(a.score_earned for a in answers)
        percent = (total_score / max_possible * 100) if max_possible > 0 else 0
        is_passed = percent >= exam.passing_score
        
        results.append({
            'student': attempt.student,
            'total_score': total_score,
            'percent': percent,
            'is_passed': is_passed,
            'start_time': attempt.start_time,
            'end_time': attempt.end_time
        })
        
        total_percent += percent
        scores.append(percent)
        if is_passed:
            pass_count += 1

    total_attempts = len(attempts)
    avg_score = total_percent / total_attempts if total_attempts > 0 else 0
    pass_percentage = (pass_count / total_attempts * 100) if total_attempts > 0 else 0
    
    context = {
        'exam': exam,
        'results': results,
        'total_attempts': total_attempts,
        'avg_score': avg_score,
        'pass_count': pass_count,
        'fail_count': total_attempts - pass_count,
        'pass_percentage': pass_percentage,
        'max_score': max(scores) if scores else 0,
        'min_score': min(scores) if scores else 0,
    }
    
    return render(request, 'exams/exam_stats.html', context)
