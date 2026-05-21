from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Course, Enrollment, User, Resource, Evaluation

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'input input-bordered w-full'}),
            'last_name': forms.TextInput(attrs={'class': 'input input-bordered w-full'}),
            'email': forms.EmailInput(attrs={'class': 'input input-bordered w-full'}),
        }

class CustomAuthenticationForm(AuthenticationForm):
    role = forms.ChoiceField(
        choices=(
            ('ETUDIANT', 'Étudiant'),
            ('ENSEIGNANT', 'Enseignant'),
            ('ADMIN', 'Administrateur'),
        ),
        widget=forms.Select(attrs={'class': 'floating-input', 'id': 'id_role'}),
        label='Rôle',
    )
    remember_me = forms.BooleanField(required=False, widget=forms.CheckboxInput())

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        user = self.get_user()

        if user and role and user.role != role:
            raise forms.ValidationError(
                'Le rôle choisi ne correspond pas à votre compte.'
            )

        return cleaned_data


class AdminAuthenticationForm(AuthenticationForm):
    remember_me = forms.BooleanField(required=False, widget=forms.CheckboxInput())

    def clean(self):
        cleaned_data = super().clean()
        user = self.get_user()

        if user and user.role != 'ADMIN' and not user.is_superuser:
            raise forms.ValidationError(
                'Cet accès est réservé aux administrateurs.'
            )

        return cleaned_data

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'description', 'teacher', 'capacity']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'input input-bordered w-full bg-white/5 border-white/10 focus:border-primary focus:ring-1 focus:ring-primary transition-all rounded-2xl h-14',
                'placeholder': 'ex: Algorithmique Avancée'
            }),
            'description': forms.Textarea(attrs={
                'class': 'textarea textarea-bordered w-full bg-white/5 border-white/10 focus:border-primary focus:ring-1 focus:ring-primary transition-all rounded-2xl',
                'rows': 5,
                'placeholder': 'Décrivez le contenu du cours...'
            }),
            'teacher': forms.Select(attrs={
                'class': 'select select-bordered w-full bg-white/5 border-white/10 focus:border-primary focus:ring-1 focus:ring-primary transition-all rounded-2xl h-14'
            }),
            'capacity': forms.NumberInput(attrs={
                'class': 'input input-bordered w-full bg-white/5 border-white/10 focus:border-primary focus:ring-1 focus:ring-primary transition-all rounded-2xl h-14',
                'min': '1',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['teacher'].queryset = User.objects.filter(role='ENSEIGNANT')


class EvaluationForm(forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ['title', 'type', 'coefficient']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white',
                'placeholder': 'Ex: Examen Semestre 1',
            }),
            'type': forms.Select(attrs={
                'class': 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white',
            }),
            'coefficient': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white',
                'step': '0.5', 'min': '0.5', 'max': '5',
            }),
        }


class ResourceForm(forms.ModelForm):
    class Meta:
        model = Resource
        fields = ['title', 'file', 'link']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white',
                'placeholder': 'Titre (ex: Support PDF ou Lien Zoom)',
            }),
            'file': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-blue-50 file:text-blue-600 hover:file:bg-blue-100 cursor-pointer',
            }),
            'link': forms.URLInput(attrs={
                'class': 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white',
                'placeholder': 'https://...',
            }),
        }
