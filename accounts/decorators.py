from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def renew_dashboard_access(view_func):
    """Régénère le flag d'accès au dashboard pour les pages de navigation."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated:
            request.session['dashboard_access_granted'] = True
            request.session.modified = True
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def fresh_login_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        # Vérifier le flag et l'invalider après premier accès
        if not request.session.get('dashboard_access_granted', False):
            messages.info(request, 'Veuillez vous reconnecter pour accéder au tableau de bord.')
            # Si c'est un admin, on le redirige vers le login admin
            if request.user.role == 'ADMIN':
                return redirect('admin_login')
            return redirect('login')
        
        # Invalider le flag après accès au dashboard
        request.session['dashboard_access_granted'] = False
        request.session.modified = True

        return view_func(request, *args, **kwargs)
    return _wrapped_view

def role_required(allowed_roles=[], redirect_url='login'):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(redirect_url)
            if request.user.role in allowed_roles or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            
            messages.error(request, "Accès refusé : vous n'avez pas les permissions pour accéder à cette page.")
            return redirect('home')
        return _wrapped_view
    return decorator


def admin_required(view_func):
    return role_required(allowed_roles=['ADMIN'], redirect_url='admin_login')(view_func)

def teacher_required(view_func):
    return role_required(allowed_roles=['ENSEIGNANT'])(view_func)

def student_required(view_func):
    return role_required(allowed_roles=['ETUDIANT'])(view_func)
