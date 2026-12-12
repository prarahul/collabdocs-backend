
import re

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework import serializers

from .models import (
    User,
    Workspace,
    WorkspaceMember,
    Document,
    DocumentVersion,
    Comment,
    Tag,
    AuditLog,
)


# ==================================================
# 1. User Serializer
# ==================================================


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "created_at",
        ]

        read_only_fields = ["id", "created_at"]

    def validate_email(self, value):
        value = value.strip().lower()

        try:
            validate_email(value)
        except ValidationError:
            raise serializers.ValidationError(
                "Enter a valid email address."
            )

        queryset = User.objects.filter(
            email__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )

        return value

    def validate_phone(self, value):
        value = value.strip()

        if not re.fullmatch(r"\+?[0-9]{7,15}", value):
            raise serializers.ValidationError(
                "Phone number must contain 7 to 15 digits "
                "with an optional leading plus sign."
            )

        if len(value) > 15:
            raise serializers.ValidationError(
                "Phone number cannot exceed 15 characters."
            )

        return value


# ==================================================
# 2. Lightweight Nested User Serializer
# ==================================================


class UserBriefSerializer(serializers.ModelSerializer):

    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            "id",
            "first_name",
            "last_name",
            "full_name",
        ]

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"


# ==================================================
# 3. Workspace Serializer
# ==================================================


class WorkspaceSerializer(serializers.ModelSerializer):

    owner_details = UserBriefSerializer(
        source="owner",
        read_only=True,
    )

    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Workspace

        fields = [
            "id",
            "name",
            "owner",
            "owner_details",
            "is_active",
            "created_at",
            "member_count",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "owner_details",
            "member_count",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Workspace name cannot be empty."
            )

        return value

    def get_member_count(self, obj):
        if hasattr(obj, "member_count"):
            return obj.member_count

        return obj.members.count()


# ==================================================
# 4. Workspace Member Serializer
# ==================================================


class WorkspaceMemberSerializer(serializers.ModelSerializer):

    user_details = UserBriefSerializer(
        source="user",
        read_only=True,
    )

    class Meta:
        model = WorkspaceMember

        fields = [
            "id",
            "workspace",
            "user",
            "user_details",
            "role",
            "joined_at",
        ]

        read_only_fields = [
            "id",
            "workspace",
            "joined_at",
            "user_details",
        ]

        # Duplicate membership is handled by the
        # database constraint and service layer.
        validators = []


# ==================================================
# 5. Document Serializer
# ==================================================


class DocumentSerializer(serializers.ModelSerializer):

    created_by_details = UserBriefSerializer(
        source="created_by",
        read_only=True,
    )

    workspace_name = serializers.CharField(
        source="workspace.name",
        read_only=True,
    )

    version_count = serializers.SerializerMethodField()

    tags = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="name",
    )

    class Meta:
        model = Document

        fields = [
            "id",
            "title",
            "content",
            "workspace",
            "workspace_name",
            "created_by",
            "created_by_details",
            "status",
            "updated_at",
            "version_count",
            "tags",
        ]

        read_only_fields = [
            "id",
            "updated_at",
            "workspace_name",
            "created_by_details",
            "version_count",
            "tags",
        ]

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Document title cannot be empty."
            )

        return value

    def validate(self, attrs):

        workspace = attrs.get(
            "workspace",
            getattr(self.instance, "workspace", None),
        )

        created_by = attrs.get(
            "created_by",
            getattr(self.instance, "created_by", None),
        )

        # Prevent document operations in inactive workspaces.
        if workspace and not workspace.is_active:
            raise serializers.ValidationError({
                "workspace": "This workspace is inactive."
            })

        if self.instance:

            # Prevent moving documents between workspaces.
            if (
                "workspace" in attrs
                and workspace != self.instance.workspace
            ):
                raise serializers.ValidationError({
                    "workspace":
                        "A document cannot be moved "
                        "to another workspace."
                })

            # Preserve the original document creator.
            if (
                "created_by" in attrs
                and created_by != self.instance.created_by
            ):
                raise serializers.ValidationError({
                    "created_by":
                        "The original document creator "
                        "cannot be changed."
                })

        else:

            if created_by is None:
                raise serializers.ValidationError({
                    "created_by":
                        "A document creator is required."
                })

            # Only admins and editors can create documents.
            if workspace and not WorkspaceMember.objects.filter(
                workspace=workspace,
                user=created_by,
                role__in=[
                    WorkspaceMember.Role.ADMIN,
                    WorkspaceMember.Role.EDITOR,
                ],
            ).exists():

                raise serializers.ValidationError({
                    "created_by":
                        "The creator must be an admin or "
                        "editor of this workspace."
                })

        return attrs

    def get_version_count(self, obj):

        if hasattr(obj, "version_count"):
            return obj.version_count

        return obj.versions.count()


# ==================================================
# 6. Document Update Serializer
# ==================================================


class DocumentUpdateSerializer(serializers.ModelSerializer):
    """
    Validate document updates and identify the
    contributor responsible for the new version.
    """

    saved_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        write_only=True,
        required=True,
    )

    class Meta:
        model = Document

        fields = [
            "title",
            "content",
            "status",
            "saved_by",
        ]

    def validate_title(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Document title cannot be empty."
            )

        return value

    def validate(self, attrs):

        document = self.instance
        saved_by = attrs.get("saved_by")

        # This serializer is intended only for updates.
        if document is None:
            raise serializers.ValidationError({
                "document":
                    "An existing document is required."
            })

        if saved_by is None:
            raise serializers.ValidationError({
                "saved_by":
                    "A document contributor is required."
            })

        # Prevent updates in inactive workspaces.
        if not document.workspace.is_active:
            raise serializers.ValidationError({
                "workspace": "This workspace is inactive."
            })

        # Validate the contributor's workspace role.
        if not WorkspaceMember.objects.filter(
            workspace_id=document.workspace_id,
            user=saved_by,
            role__in=[
                WorkspaceMember.Role.ADMIN,
                WorkspaceMember.Role.EDITOR,
            ],
        ).exists():

            raise serializers.ValidationError({
                "saved_by":
                    "Only admins and editors can "
                    "update documents."
            })

        return attrs


# ==================================================
# 7. Document Version Serializer
# ==================================================


class DocumentVersionSerializer(serializers.ModelSerializer):

    saved_by_details = UserBriefSerializer(
        source="saved_by",
        read_only=True,
    )

    class Meta:
        model = DocumentVersion

        fields = [
            "id",
            "document",
            "content",
            "version_number",
            "saved_by",
            "saved_by_details",
            "saved_at",
        ]

        # Version history cannot be modified through
        # this serializer.
        read_only_fields = fields


# ==================================================
# 8. Comment Serializer
# ==================================================


class CommentSerializer(serializers.ModelSerializer):

    author_details = UserBriefSerializer(
        source="author",
        read_only=True,
    )

    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment

        fields = [
            "id",
            "document",
            "author",
            "author_details",
            "content",
            "parent",
            "created_at",
            "replies",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "author_details",
            "replies",
        ]

    def validate_content(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Comment content cannot be empty."
            )

        return value

    def validate(self, attrs):

        document = attrs.get("document")
        author = attrs.get("author")
        parent = attrs.get("parent")

        if document is None:
            raise serializers.ValidationError({
                "document": "A document is required."
            })

        if author is None:
            raise serializers.ValidationError({
                "author": "A comment author is required."
            })

        # Prevent replies to comments belonging
        # to another document.
        if parent and parent.document_id != document.id:
            raise serializers.ValidationError({
                "parent":
                    "The parent comment must belong "
                    "to the same document."
            })

        if not document.workspace.is_active:
            raise serializers.ValidationError({
                "document": "The workspace is inactive."
            })

        # All workspace members can create comments.
        if not WorkspaceMember.objects.filter(
            workspace_id=document.workspace_id,
            user=author,
        ).exists():

            raise serializers.ValidationError({
                "author":
                    "The author must be a member "
                    "of the workspace."
            })

        return attrs

    def get_replies(self, obj):

        reply_map = self.context.get("reply_map")

        # Use preloaded replies when available
        # to reduce database queries.
        if reply_map is not None:
            replies = reply_map.get(obj.id, [])

        else:
            replies = obj.replies.select_related(
                "author",
                "document",
                "parent",
            ).all()

        # Recursively serialize threaded comments.
        return CommentSerializer(
            replies,
            many=True,
            context=self.context,
        ).data


# ==================================================
# 9. Tag Serializer
# ==================================================


class TagSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag

        fields = [
            "id",
            "name",
        ]

        read_only_fields = ["id"]

    def validate_name(self, value):

        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError(
                "Tag name cannot be empty."
            )

        queryset = Tag.objects.filter(
            name__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "A tag with this name already exists."
            )

        return value


# ==================================================
# 10. Document Tag Assignment Serializer
# ==================================================


class DocumentTagSerializer(serializers.Serializer):

    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
    )

    def validate_tag_ids(self, value):

        # Remove duplicate IDs while preserving order.
        unique_ids = list(dict.fromkeys(value))

        # Retrieve only the IDs from the database.
        existing_ids = set(
            Tag.objects.filter(
                id__in=unique_ids
            ).values_list(
                "id",
                flat=True,
            )
        )

        missing_ids = set(unique_ids) - existing_ids

        if missing_ids:

            raise serializers.ValidationError(
                "Unknown tag IDs: "
                + ", ".join(
                    sorted(
                        str(tag_id)
                        for tag_id in missing_ids
                    )
                )
            )

        return unique_ids


# ==================================================
# 11. Audit Log Serializer
# ==================================================


class AuditLogSerializer(serializers.ModelSerializer):

    actor_details = UserBriefSerializer(
        source="actor",
        read_only=True,
    )

    class Meta:
        model = AuditLog

        fields = [
            "id",
            "actor",
            "actor_details",
            "action",
            "model_name",
            "object_id",
            "timestamp",
        ]

        # Audit records are read-only through the API.
        read_only_fields = fields
