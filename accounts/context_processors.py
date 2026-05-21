"""
accounts/context_processors.py
────────────────────────────────
Un "context processor" est une fonction qui reçoit la requête HTTP et retourne
un dictionnaire de variables automatiquement injectées dans TOUS les templates.

C'est le mécanisme de Django pour partager des données globales (ex: compteur
de notifications) sans les passer manuellement dans chaque vue.

Enregistrement : voir settings.py → TEMPLATES → OPTIONS → context_processors
"""

from .models import Notification


def notifications(request):
    """
    Injecte le nombre de notifications non lues dans le contexte global.

    Variable disponible dans tous les templates :
      {{ unread_notifications_count }}  → entier (0 si aucune ou non connecté)
    """
    if not request.user.is_authenticated:
        return {'unread_notifications_count': 0}

    count = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()

    return {'unread_notifications_count': count}
