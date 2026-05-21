"""
accounts/signals.py
────────────────────────────────────────────────────────────────────────────────
Les "Signals" Django implémentent le patron de conception "Observateur" (Observer).

CONCEPT :
  L'application est divisée en deux parties qui ne se connaissent pas :
    • L'émetteur  (sender)   : le modèle qui déclenche l'événement — ex: Grade
    • Le récepteur (receiver) : la fonction qui réagit à cet événement

  Quand Django sauvegarde un objet Grade, il émet automatiquement le signal
  post_save. Notre receiver est "branché" sur ce signal via le décorateur
  @receiver — Django l'appelle sans que le code de Grade ne le sache.

AVANTAGES pour l'architecture :
  • Découplage : models.py ne contient aucune logique de notification
  • Extensibilité : ajouter un nouveau type de notification = ajouter un receiver
  • Testabilité : les signals peuvent être désactivés ou simulés en test
  • Lisibilité : la logique métier "qui notifie qui" est centralisée ici

ENREGISTREMENT :
  Les signals sont importés dans AccountsConfig.ready() (voir apps.py).
  Cette méthode est appelée une seule fois au démarrage de Django,
  après le chargement de toutes les applications.
────────────────────────────────────────────────────────────────────────────────
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Enrollment, Grade, Notification, Resource


# ── Signal 1 : Note publiée ───────────────────────────────────────────────────

@receiver(post_save, sender=Grade)
def notify_student_on_grade(sender, instance, created, **kwargs):
    """
    Déclenché automatiquement après chaque CREATE ou UPDATE sur un objet Grade.

    Paramètres injectés par Django :
      sender   → la classe qui a émis le signal (Grade)
      instance → l'objet Grade qui vient d'être sauvegardé
      created  → True si INSERT, False si UPDATE
      **kwargs → champs supplémentaires (update_fields, raw, using…)

    Comportement :
      - Création de note  → message "publiée"
      - Modification note → message "mise à jour" (ex: correction par prof)
    """
    action = "publiée" if created else "mise à jour"

    Notification.objects.create(
        recipient=instance.student,
        type='GRADE',
        course=instance.evaluation.course,
        message=(
            f"Votre note pour « {instance.evaluation.title} » "
            f"({instance.evaluation.course.title}) a été {action} : "
            f"{instance.value}/20"
        ),
    )


# ── Signal 2 : Nouveau fichier dans un cours ─────────────────────────────────

@receiver(post_save, sender=Resource)
def notify_students_on_resource(sender, instance, created, **kwargs):
    """
    Déclenché après chaque CREATE ou UPDATE sur un objet Resource.

    On ignore les mises à jour (modification du titre ou remplacement du fichier)
    pour éviter le spam — seuls les nouveaux fichiers génèrent une notification.

    Optimisation : on utilise bulk_create() pour insérer toutes les notifications
    des étudiants inscrits en une seule requête SQL INSERT, au lieu de N requêtes.
    """
    if not created:
        # Ne notifier que lors de l'ajout initial, pas lors d'une modification
        return

    enrolled_students = Enrollment.objects.filter(
        course=instance.course
    ).select_related('student')

    # Prépare tous les objets Notification en mémoire avant l'INSERT groupé
    notifications = [
        Notification(
            recipient=enrollment.student,
            type='RESOURCE',
            course=instance.course,
            message=(
                f"Nouveau fichier disponible dans « {instance.course.title} » : "
                f"{instance.title}"
            ),
        )
        for enrollment in enrolled_students
    ]

    if notifications:
        Notification.objects.bulk_create(notifications)
