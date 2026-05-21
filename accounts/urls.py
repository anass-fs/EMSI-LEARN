from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('profile/', views.profile, name='profile'),
    path('password_change/', auth_views.PasswordChangeView.as_view(
        template_name='accounts/password_change.html',
        success_url=reverse_lazy('password_change_done')
    ), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='accounts/password_change_done.html'
    ), name='password_change_done'),

    # Course URLs
    path('courses/', views.course_list, name='course_list'),
    path('courses/create/', views.course_create, name='course_create'),
    path('courses/<int:pk>/', views.course_detail, name='course_detail'),
    path('courses/<int:pk>/update/', views.course_update, name='course_update'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),

    # Enrollment URLs
    path('courses/<int:pk>/enroll/', views.enroll_course, name='enroll_course'),
    path('courses/<int:pk>/unenroll/', views.unenroll_course, name='unenroll_course'),

    # Resource URLs
    path('courses/<int:pk>/resources/upload/', views.resource_upload, name='resource_upload'),
    path('resources/<int:resource_pk>/download/', views.resource_download, name='resource_download'),
    path('resources/<int:resource_pk>/delete/', views.resource_delete, name='resource_delete'),

    # Evaluation & Grade URLs
    path('evaluations/', views.evaluation_course_list, name='evaluation_course_list'),
    path('courses/<int:course_pk>/evaluations/', views.evaluation_list, name='evaluation_list'),
    path('evaluations/<int:pk>/delete/', views.evaluation_delete, name='evaluation_delete'),
    path('evaluations/<int:evaluation_pk>/grades/', views.grade_edit, name='grade_edit'),

    # Student grades
    path('mes-notes/', views.my_grades, name='my_grades'),

    # Notifications
    path('notifications/', views.notification_list, name='notification_list'),
]
