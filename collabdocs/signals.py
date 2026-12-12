
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Document, AuditLog


@receiver(
    post_save,
    sender=Document,
    dispatch_uid="collabdocs_document_audit",
)
def document_audit_log(sender, instance, created, **kwargs):

    if kwargs.get("raw", False):
        return

    AuditLog.objects.create(
        actor=instance.created_by,
        action="created" if created else "updated",
        model_name="Document",
        object_id=str(instance.id),
    )
