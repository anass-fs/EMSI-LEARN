from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django import forms
from django.contrib.auth.views import LoginView
from django.contrib.auth import get_user_model
from django.urls import reverse_lazy
from django.db.models import Avg, Count, Q
from django.http import FileResponse
import os
from .forms import UserUpdateForm, CustomAuthenticationForm, AdminAuthenticationForm, CourseForm, ResourceForm, EvaluationForm
from .decorators import admin_required, teacher_required, student_required, role_required, fresh_login_required, renew_dashboard_access
from .models import Course, Enrollment, Grade, Evaluation, Resource, Notification

User = get_user_model()

@login_required
def home(request):
    if request.user.role == 'ADMIN':
        return redirect('admin_dashboard')
    elif request.user.role == 'ENSEIGNANT':
        return redirect('teacher_dashboard')
    else:
        return redirect('student_dashboard')

@fresh_login_required
@admin_required
def admin_dashboard(request):
    stats = {
        'total_users': User.objects.count(),
        'total_students': User.objects.filter(role='ETUDIANT').count(),
        'total_teachers': User.objects.filter(role='ENSEIGNANT').count(),
        'total_admins': User.objects.filter(role='ADMIN').count(),
        'total_courses': Course.objects.count(),
    }
    recent_users = User.objects.all().order_by('-date_joined')[:5]
    return render(request, 'accounts/dashboards/admin.html', {
        'stats': stats, 
        'recent_users': recent_users
    })

@fresh_login_required
@teacher_required
def teacher_dashboard(request):
    user = request.user
    my_courses = Course.objects.filter(teacher=user).annotate(
        student_count=Count('students', distinct=True),
        eval_count=Count('evaluations', distinct=True)
    )
    
    recent_evaluations = Evaluation.objects.filter(course__teacher=user).order_by('-id')[:5]
    
    stats = {
        'total_my_courses': my_courses.count(),
        'total_my_students': Enrollment.objects.filter(course__teacher=user).values('student').distinct().count(),
        'pending_evaluations': Evaluation.objects.filter(course__teacher=user).count(),
    }
    
    return render(request, 'accounts/dashboards/teacher.html', {
        'stats': stats,
        'my_courses': my_courses,
        'recent_evaluations': recent_evaluations
    })

@fresh_login_required
@student_required
def student_dashboard(request):
    user = request.user
    stats = {
        'enrollments': Enrollment.objects.filter(student=user).select_related('course'),
        'enrollment_count': Enrollment.objects.filter(student=user).count(),
        'average_grade': Grade.objects.filter(student=user).aggregate(Avg('value'))['value__avg'] or 0,
        'recent_grades': Grade.objects.filter(student=user).order_by('-id')[:3],
    }
    return render(request, 'accounts/dashboards/student.html', {'stats': stats})

# Course CRUD Views
@login_required
@renew_dashboard_access
def course_list(request):
    query = request.GET.get('q')
    
    if request.user.role == 'ETUDIANT':
        courses = Course.objects.all().annotate(student_count=Count('students'))
        if query:
            courses = courses.filter(
                Q(title__icontains=query) | 
                Q(description__icontains=query) |
                Q(teacher__first_name__icontains=query) |
                Q(teacher__last_name__icontains=query)
            )
        enrolled_course_ids = Enrollment.objects.filter(student=request.user).values_list('course_id', flat=True)
        return render(request, 'accounts/courses/course_list_student.html', {
            'courses': courses,
            'enrolled_course_ids': enrolled_course_ids,
            'query': query
        })
    elif request.user.role == 'ENSEIGNANT':
        courses = Course.objects.filter(teacher=request.user).annotate(student_count=Count('students'))
        if query:
            courses = courses.filter(
                Q(title__icontains=query) | 
                Q(description__icontains=query)
            )
        return render(request, 'accounts/courses/course_list.html', {'courses': courses, 'query': query})
    else:
        courses = Course.objects.all().annotate(student_count=Count('students'))
        if query:
            courses = courses.filter(
                Q(title__icontains=query) | 
                Q(description__icontains=query) |
                Q(teacher__first_name__icontains=query) |
                Q(teacher__last_name__icontains=query)
            )
        return render(request, 'accounts/courses/course_list.html', {'courses': courses, 'query': query})

@login_required
@renew_dashboard_access
def course_detail(request, pk):
    course = get_object_or_404(Course, pk=pk)
    is_enrolled = False
    if request.user.role == 'ETUDIANT':
        is_enrolled = Enrollment.objects.filter(student=request.user, course=course).exists()

    resources = course.resources.all().order_by('-uploaded_at')

    can_manage = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    resource_form = ResourceForm() if can_manage else None

    return render(request, 'accounts/courses/course_detail.html', {
        'course': course,
        'is_enrolled': is_enrolled,
        'resources': resources,
        'resource_form': resource_form,
        'can_manage': can_manage,
    })

@role_required(allowed_roles=['ADMIN', 'ENSEIGNANT'])
def course_create(request):
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            # Si c'est un enseignant, on lui attribue d'office le cours
            if request.user.role == 'ENSEIGNANT':
                course.teacher = request.user
            course.save()
            messages.success(request, f"Le cours '{course.title}' a été créé.")
            return redirect('course_list')
    else:
        form = CourseForm()
        if request.user.role == 'ENSEIGNANT':
            # On pré-remplit l'enseignant et on cache le champ
            form.fields['teacher'].initial = request.user
            form.fields['teacher'].widget = forms.HiddenInput()
            
    return render(request, 'accounts/courses/course_form.html', {'form': form, 'title': 'Créer un cours'})

@role_required(allowed_roles=['ADMIN', 'ENSEIGNANT'])
def course_update(request, pk):
    course = get_object_or_404(Course, pk=pk)
    
    # Sécurité : un enseignant ne peut modifier que SES cours
    if request.user.role == 'ENSEIGNANT' and course.teacher != request.user:
        messages.error(request, "Accès refusé : ce n'est pas votre cours.")
        return redirect('course_list')

    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, f"Le cours '{course.title}' a été mis à jour.")
            return redirect('course_list')
    else:
        form = CourseForm(instance=course)
        if request.user.role == 'ENSEIGNANT':
            form.fields['teacher'].widget = forms.HiddenInput()

    return render(request, 'accounts/courses/course_form.html', {'form': form, 'title': 'Modifier le cours', 'course': course})

@role_required(allowed_roles=['ADMIN', 'ENSEIGNANT'])
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    
    # Sécurité : un enseignant ne peut supprimer que SES cours
    if request.user.role == 'ENSEIGNANT' and course.teacher != request.user:
        messages.error(request, "Accès refusé : ce n'est pas votre cours.")
        return redirect('course_list')

    if request.method == 'POST':
        course.delete()
        messages.success(request, "Le cours a été supprimé.")
        return redirect('course_list')
    
    return render(request, 'accounts/courses/course_confirm_delete.html', {'course': course})

# Resource Views
@login_required
def resource_upload(request, pk):
    course = get_object_or_404(Course, pk=pk)

    can_upload = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    if not can_upload:
        messages.error(request, "Accès refusé.")
        return redirect('course_detail', pk=pk)

    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES)
        if form.is_valid():
            resource = form.save(commit=False)
            resource.course = course
            resource.save()
            messages.success(request, f"La ressource « {resource.title} » a été ajoutée.")
        else:
            messages.error(request, "Erreur lors de l'upload. Vérifiez le formulaire.")

    return redirect('course_detail', pk=pk)


@login_required
def resource_download(request, resource_pk):
    resource = get_object_or_404(Resource, pk=resource_pk)
    course = resource.course

    if request.user.role == 'ETUDIANT':
        if not Enrollment.objects.filter(student=request.user, course=course).exists():
            messages.error(request, "Vous devez être inscrit au cours pour télécharger cette ressource.")
            return redirect('course_detail', pk=course.pk)
    elif request.user.role == 'ENSEIGNANT':
        if course.teacher != request.user:
            messages.error(request, "Accès refusé.")
            return redirect('course_detail', pk=course.pk)

    filename = os.path.basename(resource.file.name)
    return FileResponse(resource.file.open('rb'), as_attachment=True, filename=filename)


@login_required
def resource_delete(request, resource_pk):
    resource = get_object_or_404(Resource, pk=resource_pk)
    course = resource.course

    can_delete = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    if not can_delete:
        messages.error(request, "Accès refusé.")
        return redirect('course_detail', pk=course.pk)

    if request.method == 'POST':
        resource.file.delete(save=False)
        resource.delete()
        messages.success(request, "La ressource a été supprimée.")

    return redirect('course_detail', pk=course.pk)


# Enrollment Views
@student_required
def enroll_course(request, pk):
    course = get_object_or_404(Course, pk=pk)
    
    # 1. Vérifier si l'étudiant est déjà inscrit
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.info(request, f"Vous êtes déjà inscrit au cours '{course.title}'.")
        return redirect('course_list')
    
    # 2. Vérifier la capacité (Logique du diagramme de séquence)
    student_count = course.students.count()
    if student_count >= course.capacity:
        messages.error(request, f"Désolé, le cours '{course.title}' est complet (Maximum {course.capacity} places).")
        return redirect('course_list')

    # 3. Créer l'inscription
    Enrollment.objects.create(student=request.user, course=course)
    messages.success(request, f"Vous vous êtes inscrit au cours '{course.title}'.")
    return redirect('course_list')

@student_required
def unenroll_course(request, pk):
    course = get_object_or_404(Course, pk=pk)
    enrollment = Enrollment.objects.filter(student=request.user, course=course)
    if enrollment.exists():
        enrollment.delete()
        messages.success(request, f"Vous vous êtes désinscrit du cours '{course.title}'.")
    else:
        messages.error(request, "Vous n'êtes pas inscrit à ce cours.")
    return redirect('course_list')

class CustomLoginView(LoginView):
    authentication_form = CustomAuthenticationForm
    template_name = 'accounts/login.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['show_role_selector'] = True
        context['login_title'] = 'Bienvenue'
        context['login_description'] = 'Choisissez votre rôle, puis connectez-vous avec vos identifiants personnels.'
        context['login_action_url'] = 'login'
        return context

    def get_success_url(self):
        user = self.request.user
        if user.role == 'ADMIN':
            return reverse_lazy('admin_dashboard')
        elif user.role == 'ENSEIGNANT':
            return reverse_lazy('teacher_dashboard')
        else:
            return reverse_lazy('student_dashboard')

    def form_valid(self, form):
        remember_me = form.cleaned_data.get('remember_me')
        if not remember_me:
            self.request.session.set_expiry(0)
            self.request.session.modified = True
        else:
            self.request.session.set_expiry(1209600)
        self.request.session['dashboard_access_granted'] = True
        return super().form_valid(form)

# Evaluation & Grade Views

@login_required
@renew_dashboard_access
def evaluation_list(request, course_pk):
    course = get_object_or_404(Course, pk=course_pk)

    can_manage = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    if not can_manage:
        messages.error(request, "Accès refusé.")
        return redirect('course_list')

    evaluations = course.evaluations.annotate(grade_count=Count('grades'))

    if request.method == 'POST':
        form = EvaluationForm(request.POST)
        if form.is_valid():
            evaluation = form.save(commit=False)
            evaluation.course = course
            evaluation.save()
            messages.success(request, f"Évaluation « {evaluation.title} » créée.")
            return redirect('evaluation_list', course_pk=course.pk)
    else:
        form = EvaluationForm()

    return render(request, 'accounts/evaluations/evaluation_list.html', {
        'course': course,
        'evaluations': evaluations,
        'form': form,
    })

@role_required(allowed_roles=['ADMIN', 'ENSEIGNANT'])
@renew_dashboard_access
def evaluation_course_list(request):
    """Overview page to select a course before managing its evaluations."""
    if request.user.role == 'ENSEIGNANT':
        courses = Course.objects.filter(teacher=request.user)
    else:
        courses = Course.objects.all()

    courses = courses.select_related('teacher').annotate(
        student_count=Count('students', distinct=True),
        evaluation_count=Count('evaluations', distinct=True),
    ).order_by('title')

    return render(request, 'accounts/evaluations/evaluation_course_list.html', {
        'courses': courses,
    })


@login_required
@renew_dashboard_access
def grade_edit(request, evaluation_pk):
    evaluation = get_object_or_404(Evaluation, pk=evaluation_pk)
    course = evaluation.course

    can_manage = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    if not can_manage:
        messages.error(request, "Accès refusé.")
        return redirect('course_list')

    enrolled_students = Enrollment.objects.filter(course=course).select_related('student').order_by('student__last_name')
    existing_grades = {g.student_id: g for g in Grade.objects.filter(evaluation=evaluation)}

    if request.method == 'POST':
        for enrollment in enrolled_students:
            student = enrollment.student
            value_str = request.POST.get(f'grade_{student.pk}', '').strip()
            if value_str:
                try:
                    value = float(value_str.replace(',', '.'))
                    if 0 <= value <= 20:
                        Grade.objects.update_or_create(
                            student=student,
                            evaluation=evaluation,
                            defaults={'value': value}
                        )
                except ValueError:
                    pass
        messages.success(request, f"Notes de « {evaluation.title} » enregistrées.")
        return redirect('grade_edit', evaluation_pk=evaluation.pk)

    students_with_grades = [
        {'student': e.student, 'grade': existing_grades.get(e.student_id)}
        for e in enrolled_students
    ]

    return render(request, 'accounts/evaluations/grade_edit.html', {
        'evaluation': evaluation,
        'course': course,
        'students_with_grades': students_with_grades,
    })


@login_required
def evaluation_delete(request, pk):
    evaluation = get_object_or_404(Evaluation, pk=pk)
    course = evaluation.course

    can_manage = (
        request.user.role == 'ADMIN' or
        (request.user.role == 'ENSEIGNANT' and course.teacher == request.user)
    )
    if not can_manage:
        messages.error(request, "Accès refusé.")
        return redirect('course_list')

    if request.method == 'POST':
        evaluation.delete()
        messages.success(request, "Évaluation supprimée.")

    return redirect('evaluation_list', course_pk=course.pk)


@student_required
@renew_dashboard_access
def my_grades(request):
    user = request.user
    enrollments = Enrollment.objects.filter(student=user).select_related('course', 'course__teacher')
    all_grades = {g.evaluation_id: g for g in Grade.objects.filter(student=user).select_related('evaluation')}

    courses_data = []
    overall_weighted_sum = 0
    overall_total_coeff = 0

    for enrollment in enrollments:
        course = enrollment.course
        evaluations = course.evaluations.all().order_by('type')
        course_grades = []
        weighted_sum = 0
        total_coeff = 0

        for evaluation in evaluations:
            grade = all_grades.get(evaluation.pk)
            if grade:
                weighted_sum += grade.value * evaluation.coefficient
                total_coeff += evaluation.coefficient
            course_grades.append({'evaluation': evaluation, 'grade': grade})

        overall_weighted_sum += weighted_sum
        overall_total_coeff += total_coeff

        courses_data.append({
            'course': course,
            'grades': course_grades,
            'average': round(weighted_sum / total_coeff, 2) if total_coeff > 0 else None,
        })

    overall_average = round(overall_weighted_sum / overall_total_coeff, 2) if overall_total_coeff > 0 else None

    return render(request, 'accounts/grades/my_grades.html', {
        'courses_data': courses_data,
        'overall_average': overall_average,
    })


# Notification Views

@login_required
@renew_dashboard_access
def notification_list(request):
    notifications = Notification.objects.filter(recipient=request.user)
    unread_count = notifications.filter(is_read=False).count()
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'accounts/notifications/notification_list.html', {
        'notifications': notifications,
        'unread_count': unread_count,
    })


@login_required
@renew_dashboard_access
def profile(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Votre profil a été mis à jour avec succès !')
            return redirect('profile')
        else:
            messages.error(request, 'Erreur lors de la mise à jour du profil. Veuillez vérifier les champs.')
    else:
        form = UserUpdateForm(instance=request.user)
    
    return render(request, 'accounts/profile.html', {'form': form})
