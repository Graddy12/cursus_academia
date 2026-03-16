"""
core/views.py — Vues utilitaires partagées : dashboard et page d'accueil.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone

def landing_page(request):
    """Page de présentation publique."""
    return render(request, 'core/landing.html')

@login_required
def dashboard_dispatcher(request):
    """Redirige l'utilisateur vers son dashboard spécifique selon son rôle."""
    user = request.user
    if user.is_superuser:
        return redirect('core_admin:dashboard')
    elif user.is_admin:
        return redirect('core_admin:dashboard')
    elif user.is_teacher:
        return redirect('core:teacher_dashboard')
    elif getattr(user, 'is_researcher', False):
        return redirect('core:dashboard_researcher')
    return redirect('core:dashboard_student')

@login_required
def dashboard_student(request):
    """Tableau de bord spécifique pour les étudiants."""
    user = request.user
    if not user.is_student:
        return redirect('core:dashboard_dispatcher')
        
    from apps.classes.models import Classroom
    from apps.assignments.models import Assignment, Grade
    from apps.exams.models import Exam, ExamAttempt
    from apps.projects.models import Project
    
    # Notes récentes
    recent_grades = Grade.objects.filter(submission__student=user).select_related('submission__assignment').order_by('-created_at')[:5]
    
    # Mes projets publiés
    my_projects = Project.objects.filter(author=user).order_by('-created_at')[:5]
    my_projects_count = Project.objects.filter(author=user).count()
    
    # Récupérer les examens avec l'info s'ils sont déjà faits
    from django.db.models import Exists, OuterRef
    pending_exams = Exam.objects.filter(
        classroom__students=user,
        is_published=True
    ).annotate(
        has_submitted=Exists(ExamAttempt.objects.filter(student=user, exam=OuterRef('pk'), is_submitted=True))
    ).select_related('classroom').order_by('created_at')[:5]

    # Récupérer les annonces des classes de l'étudiant
    from apps.classes.models import Announcement, Resource
    announcements = Announcement.objects.filter(
        classroom__students=user
    ).select_related('classroom', 'author').order_by('-is_pinned', '-created_at')[:3]

    # Ressources récentes
    recent_resources = Resource.objects.filter(
        module__classroom__students=user
    ).select_related('module__classroom').order_by('-created_at')[:4]
    
    # Calcul des présences
    from apps.classes.models import Attendance
    total_sessions = Attendance.objects.filter(classroom__students=user).count()
    my_presence = Attendance.objects.filter(students_present=user).count()
    
    if total_sessions > 0:
        attendance_percentage = round((my_presence / total_sessions) * 100)
    else:
        attendance_percentage = 100 # Par défaut si pas encore de sessions
        
    # Offset pour le cercle SVG (226 * (1 - percentage/100))
    attendance_offset = round(226 * (1 - attendance_percentage / 100))

    # Emploi du temps du jour
    from apps.classes.models import Schedule
    import calendar
    days_map = {
        0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 4: 'FRI', 5: 'SAT', 6: 'SUN'
    }
    today_code = days_map[timezone.now().weekday()]
    today_schedule = Schedule.objects.filter(
        classroom__students=user,
        day=today_code
    ).select_related('classroom').order_by('start_time')

    # Annonces Système (globales + celles de l'org)
    from django.db.models import Q
    from apps.core.models import SystemAnnouncement
    org = getattr(user, 'organization', None)
    ann_filter = Q(target_role='all') | Q(target_role='student')
    ann_filter &= Q(organization__isnull=True) | Q(organization=org)
    system_announcements = SystemAnnouncement.objects.filter(
        ann_filter,
        is_active=True
    ).order_by('-created_at')

    context = {
        'user': user,
        'my_classes': Classroom.objects.filter(students=user).select_related('teacher'),
        'pending_tps': Assignment.objects.filter(
            classroom__students=user,
            deadline__gte=timezone.now()
        ).exclude(
            submissions__student=user,
            submissions__is_latest=True
        ).select_related('classroom').order_by('deadline')[:5],
        'pending_exams': pending_exams,
        'recent_grades': recent_grades,
        'my_projects': my_projects,
        'my_projects_count': my_projects_count,
        'announcements': announcements,
        'system_announcements': system_announcements,
        'recent_resources': recent_resources,
        'attendance_percentage': attendance_percentage,
        'attendance_offset': attendance_offset,
        'today_schedule': today_schedule,
    }
    return render(request, 'dashboard/student.html', context)

@login_required
def chat_list(request):
    """Liste des conversations du chat privé."""
    from apps.core.models import Message
    from django.db.models import Q
    from apps.users.models import CustomUser

    # Récupérer tous les étudiants de la même organisation
    org = getattr(request.user, 'organization', None)
    student_qs = CustomUser.objects.filter(role='student').exclude(id=request.user.id)
    if org:
        student_qs = student_qs.filter(organization=org)
    students = student_qs
    
    # Récupérer les derniers messages reçus par l'utilisateur
    conversations = Message.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).order_by('-created_at')

    return render(request, 'core/chat_list.html', {
        'students': students,
        'conversations': conversations,
    })

@login_required
def chat_detail(request, student_id):
    """Détail d'une conversation avec un autre étudiant."""
    from apps.core.models import Message
    from apps.users.models import CustomUser
    from django.db.models import Q

    recipient = get_object_or_404(CustomUser, id=student_id, role='student')
    
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Message.objects.create(
                sender=request.user,
                recipient=recipient,
                content=content
            )
            return redirect('core:chat_detail', student_id=student_id)

    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(recipient=recipient)) |
        (Q(sender=recipient) & Q(recipient=request.user))
    ).order_by('created_at')

    # Marquer comme lu
    Message.objects.filter(sender=recipient, recipient=request.user, is_read=False).update(is_read=True)

    return render(request, 'core/chat_detail.html', {
        'recipient': recipient,
        'chat_messages': messages,
    })

@login_required
def dashboard_teacher(request):
    """Tableau de bord spécifique pour les professeurs."""
    user = request.user
    if not user.is_teacher:
        return redirect('core:dashboard_dispatcher')
        
    from apps.classes.models import Classroom
    from apps.assignments.models import Assignment, Submission
    from apps.exams.models import Exam
    
    from django.db.models import Q
    from apps.core.models import SystemAnnouncement
    org = getattr(user, 'organization', None)
    ann_filter = Q(target_role='all') | Q(target_role='teacher')
    ann_filter &= Q(organization__isnull=True) | Q(organization=org)
    system_announcements = SystemAnnouncement.objects.filter(
        ann_filter,
        is_active=True
    ).order_by('-created_at')
    
    context = {
        'user': user,
        'my_classes': Classroom.objects.filter(teacher=user),
        'my_tps': Assignment.objects.filter(created_by=user).select_related('classroom').order_by('-created_at')[:5],
        'my_exams': Exam.objects.filter(created_by=user).select_related('classroom').order_by('-created_at')[:5],
        'to_grade_count': Submission.objects.filter(
            assignment__created_by=user,
            is_latest=True,
            evaluation__isnull=True
        ).count(),
        'system_announcements': system_announcements,
    }
    return render(request, 'dashboard/teacher.html', context)

@login_required
def dashboard_researcher(request):
    """Tableau de bord spécifique pour les chercheurs."""
    user = request.user
    if not getattr(user, 'is_researcher', False):
        return redirect('core:dashboard_dispatcher')
        
    from apps.projects.models import Project
    from apps.core.models import SystemAnnouncement
    from django.db.models import Q
    
    # Projets récemment publiés sur la plateforme (pour la veille technologique)
    recent_projects = Project.objects.all().order_by('-created_at')[:6]
    my_projects = Project.objects.filter(author=user).order_by('-created_at')[:5]
    my_projects_count = Project.objects.filter(author=user).count()
    
    org = getattr(user, 'organization', None)
    ann_filter = Q(target_role='all') | Q(target_role='researcher')
    ann_filter &= Q(organization__isnull=True) | Q(organization=org)
    system_announcements = SystemAnnouncement.objects.filter(
        ann_filter,
        is_active=True
    ).order_by('-created_at')
    
    profile = getattr(user, 'researcher_profile', None)
    
    context = {
        'user': user,
        'recent_projects': recent_projects,
        'my_projects': my_projects,
        'my_projects_count': my_projects_count,
        'system_announcements': system_announcements,
        'profile': profile
    }
    return render(request, 'dashboard/researcher.html', context)
