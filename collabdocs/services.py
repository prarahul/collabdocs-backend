
from django.db import IntegrityError, transaction
from rest_framework.exceptions import NotFound, ValidationError

from .exceptions import ConflictError
from .models import (
    Workspace,
    WorkspaceMember,
    Document,
    DocumentVersion,
    Tag,
)


# ==================================================
# Workspace Services
# ==================================================


def create_workspace(validated_data):
    """
    Create a workspace and automatically register
    its owner as an admin in one atomic transaction.

    If membership creation fails, workspace creation
    is also rolled back.
    """

    with transaction.atomic():
        workspace = Workspace.objects.create(
            **validated_data
        )

        WorkspaceMember.objects.create(
            workspace=workspace,
            user=workspace.owner,
            role=WorkspaceMember.Role.ADMIN,
        )

    return workspace


def add_workspace_member(workspace, validated_data):
    """
    Add a user to a workspace while enforcing
    the unique workspace-user constraint.

    Duplicate membership returns HTTP 409 Conflict.
    """

    if not workspace.is_active:
        raise ValidationError({
            "workspace": "This workspace is inactive."
        })

    user = validated_data["user"]

    try:
        with transaction.atomic():
            member = WorkspaceMember.objects.create(
                workspace=workspace,
                **validated_data,
            )

    except IntegrityError as exc:
        if WorkspaceMember.objects.filter(
            workspace=workspace,
            user=user,
        ).exists():
            raise ConflictError(
                "This user is already a workspace member."
            ) from exc

        raise

    return member


# ==================================================
# Document Services
# ==================================================


def create_document(validated_data):
    """
    Create a document and its initial version
    within a single atomic transaction.

    The Document post_save signal automatically
    creates the corresponding audit log.
    """

    with transaction.atomic():

        document = Document.objects.create(
            **validated_data
        )

        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=1,
            saved_by=document.created_by,
        )

    return document


def update_document(document_id, validated_data, saved_by):
    """
    Update an existing document and create
    a new version containing its content snapshot.

    Row-level locking prevents concurrent updates
    from generating duplicate version numbers.

    Only workspace admins and editors are allowed
    to update documents.
    """

    with transaction.atomic():

        try:
            document = (
                Document.objects
                .select_for_update()
                .get(pk=document_id)
            )

        except Document.DoesNotExist as exc:
            raise NotFound(
                "Document not found."
            ) from exc

        # Validate workspace status
        if not document.workspace.is_active:
            raise ValidationError({
                "workspace": "This workspace is inactive."
            })

        # Validate workspace membership and role
        if not WorkspaceMember.objects.filter(
            workspace_id=document.workspace_id,
            user=saved_by,
            role__in=[
                WorkspaceMember.Role.ADMIN,
                WorkspaceMember.Role.EDITOR,
            ],
        ).exists():

            raise ValidationError({
                "saved_by":
                    "Only admins and editors can update documents."
            })

        # Restrict updates to permitted fields
        allowed_fields = [
            "title",
            "content",
            "status",
        ]

        for field in allowed_fields:
            if field in validated_data:
                setattr(
                    document,
                    field,
                    validated_data[field],
                )

        # Calculate the next version number
        next_version = document.versions.count() + 1

        # Save document and trigger audit signal
        document.save()

        # Create an immutable content snapshot
        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=next_version,
            saved_by=saved_by,
        )

    return document


def assign_document_tags(document, tag_ids):
    """
    Assign one or more existing tags to a document.

    Validate all tag IDs before creating
    many-to-many relationships.
    """

    with transaction.atomic():

        tags = list(
            Tag.objects.filter(
                id__in=tag_ids
            )
        )

        if len(tags) != len(set(tag_ids)):
            raise ValidationError({
                "tag_ids": "One or more tags do not exist."
            })

        document.tags.add(*tags)

    return document
