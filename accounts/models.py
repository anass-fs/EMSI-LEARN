from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings

class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrateur'),
        ('ENSEIGNANT', 'Enseignant'),
        ('ETUDIANT', 'Étudiant'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='ETUDIANT')
    email = models.EmailField(unique=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

class Course(models.Model):
    SEMESTER_CHOICES = (
        (1, 'Semestre 1'),
        (2, 'Semestre 2'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='teaching_courses', limit_choices_to={'role': 'ENSEIGNANT'})
    semester = models.IntegerField(choices=SEMESTER_CHOICES, default=1)
    course_type = models.CharField(max_length=50, default='Technique')
    capacity = models.PositiveIntegerField(default=30, help_text="Nombre maximum d'étudiants")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Enrollment(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments', limit_choices_to={'role': 'ETUDIANT'})
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='students')
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'course')

    def __str__(self):
        return f"{self.student.username} -> {self.course.title}"

class Resource(models.Model):
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='course_resources/', null=True, blank=True)
    link = models.URLField(max_length=500, null=True, blank=True, help_text="Lien vers un live, une vidéo ou un article.")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='resources')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Evaluation(models.Model):
    TYPE_CHOICES = (
        ('EXAM', 'Examen'),
        ('CC', 'Contrôle Continu'),
        ('PROJET', 'Projet'),
    )
    title = models.CharField(max_length=200)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='evaluations')
    coefficient = models.FloatField(default=1.0)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    def __str__(self):
        return f"{self.title} ({self.course.title})"

class Grade(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='grades', limit_choices_to={'role': 'ETUDIANT'})
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name='grades')
    value = models.FloatField()

    def __str__(self):
        return f"{self.student.username} : {self.value} en {self.evaluation.title}"


class Notification(models.Model):
    TYPE_CHOICES = (
        ('GRADE',    'Note publiée'),
        ('RESOURCE', 'Nouveau fichier'),
    )

    recipient  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    type       = models.CharField(max_length=20, choices=TYPE_CHOICES)
    message    = models.CharField(max_length=255)
    course     = models.ForeignKey(Course, on_delete=models.CASCADE, null=True, blank=True)
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.type}] {self.recipient.username} : {self.message}"
