
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .exceptions import ConflictError

from .models import (
    User,
    Workspace,
    WorkspaceMember,
    Document,
)

from .serializers import (
    UserSerializer,
    WorkspaceSerializer,
    WorkspaceMemberSerializer,
    DocumentSerializer,
    DocumentUpdateSerializer,
    DocumentVersionSerializer,
    DocumentTagSerializer,
)

from .services import (
    create_workspace,
    add_workspace_member,
    create_document,
    update_document,
    assign_document_tags,
)

# ==================================================
# 1. User ViewSet
# ==================================================

class UserViewSet(viewsets.ModelViewSet):

    queryset = User.objects.all()

    serializer_class = UserSerializer

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def list(self, request, *args, **kwargs):

        return Response(
            {"detail": "User listing is not supported."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # POST /api/users/

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError as exc:
            raise ConflictError(
                "A user with this email or phone already exists."
            ) from exc

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

# ==================================================
# 2. Workspace ViewSet
# ==================================================

class WorkspaceViewSet(viewsets.ModelViewSet):

    serializer_class = WorkspaceSerializer

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def get_queryset(self):

        return (
            Workspace.objects
            .select_related("owner")
            .annotate(
                member_count=Count(
                    "members",
                    distinct=True,
                )
            )
        )

    def list(self, request, *args, **kwargs):

        return Response(
            {"detail": "Workspace listing is not supported."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # POST /api/workspaces/

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            workspace = create_workspace(
                serializer.validated_data
            )

        except IntegrityError as exc:
            raise ConflictError(
                "Workspace creation failed due to "
                "a database integrity conflict."
            ) from exc

        workspace = self.get_queryset().get(
            pk=workspace.pk
        )

        return Response(
            self.get_serializer(workspace).data,
            status=status.HTTP_201_CREATED,
        )

    # GET /api/workspaces/{id}/members/
    # POST /api/workspaces/{id}/members/

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="members",
    )
    def members(self, request, pk=None):

        workspace = self.get_object()

        if request.method == "GET":

            members = (
                WorkspaceMember.objects
                .filter(workspace=workspace)
                .select_related(
                    "user",
                    "workspace",
                )
                .order_by("joined_at")
            )

            serializer = WorkspaceMemberSerializer(
                members,
                many=True,
                context=self.get_serializer_context(),
            )

            return Response(
                serializer.data,
                status=status.HTTP_200_OK,
            )

        serializer = WorkspaceMemberSerializer(
            data=request.data,
            context=self.get_serializer_context(),
        )

        serializer.is_valid(
            raise_exception=True
        )

        member = add_workspace_member(
            workspace,
            serializer.validated_data,
        )

        return Response(
            WorkspaceMemberSerializer(
                member,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_201_CREATED,
        )

    # GET /api/workspaces/{id}/summary/

    @action(
        detail=True,
        methods=["get"],
        url_path="summary",
    )
    def summary(self, request, pk=None):

        workspace = self.get_object()

        statistics = Workspace.objects.filter(
            pk=workspace.pk
        ).aggregate(
            document_count=Count(
                "documents",
                distinct=True,
            ),
            member_count=Count(
                "members",
                distinct=True,
            ),
            total_comments=Count(
                "documents__comments",
                distinct=True,
            ),
        )

        return Response(
            {
                "workspace_id": str(workspace.id),
                "workspace_name": workspace.name,
                **statistics,
            },
            status=status.HTTP_200_OK,
        )

# ==================================================
# 3. Document ViewSet
# ==================================================

class DocumentViewSet(viewsets.ModelViewSet):

    serializer_class = DocumentSerializer

    http_method_names = [
        "get",
        "post",
        "put",
        "head",
        "options",
    ]

    def get_queryset(self):

        return (
            Document.objects
            .select_related(
                "workspace",
                "created_by",
            )
            .prefetch_related("tags")
            .annotate(
                version_count=Count(
                    "versions",
                    distinct=True,
                )
            )
            .order_by("-updated_at")
        )

    def get_serializer_class(self):

        if self.action == "update":
            return DocumentUpdateSerializer

        return DocumentSerializer

    # ----------------------------------------------
    # Create Document
    # POST /api/documents/
    # ----------------------------------------------

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            document = create_document(
                serializer.validated_data
            )

        except IntegrityError as exc:
            raise ConflictError(
                "Document creation failed due to "
                "a database integrity conflict."
            ) from exc

        return Response(
            DocumentSerializer(
                document,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_201_CREATED,
        )

    # ----------------------------------------------
    # Update Document
    # PUT /api/documents/{id}/
    # ----------------------------------------------

    def update(self, request, *args, **kwargs):

        document = self.get_object()

        serializer = self.get_serializer(
            document,
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True
        )

        validated_data = dict(
            serializer.validated_data
        )

        saved_by = validated_data.pop(
            "saved_by"
        )

        try:
            document = update_document(
                document.id,
                validated_data,
                saved_by,
            )

        except IntegrityError as exc:
            raise ConflictError(
                "Document update failed due to "
                "a database integrity conflict."
            ) from exc

        return Response(
            DocumentSerializer(
                document,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_200_OK,
        )

    # ----------------------------------------------
    # List, Filter and Search Documents
    # GET /api/documents/
    # ----------------------------------------------

    def list(self, request, *args, **kwargs):

        queryset = self.get_queryset()

        workspace = request.query_params.get(
            "workspace"
        )

        document_status = request.query_params.get(
            "status"
        )

        tag = request.query_params.get("tag")

        search = request.query_params.get(
            "search"
        )

        # Filter by workspace UUID.
        if workspace:

            try:
                queryset = queryset.filter(
                    workspace_id=workspace
                )

            except DjangoValidationError as exc:
                raise ValidationError({
                    "workspace": "Invalid workspace UUID."
                }) from exc

        # Filter by document status.
        if document_status:

            if document_status not in Document.Status.values:
                raise ValidationError({
                    "status": "Invalid document status."
                })

            queryset = queryset.filter(
                status=document_status
            )

        # Filter by tag name.
        if tag:

            queryset = queryset.filter(
                tags__name__iexact=tag
            )

        # Case-insensitive search using Q objects.
        if search:

            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(content__icontains=search)
            )

        # Prevent duplicate document records.
        queryset = queryset.distinct()

        # Apply pagination if configured.
        page = self.paginate_queryset(
            queryset
        )

        if page is not None:

            serializer = self.get_serializer(
                page,
                many=True,
            )

            return self.get_paginated_response(
                serializer.data
            )

        serializer = self.get_serializer(
            queryset,
            many=True,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    # ----------------------------------------------
    # Document Version History
    # GET /api/documents/{id}/versions/
    # ----------------------------------------------

    @action(
        detail=True,
        methods=["get"],
        url_path="versions",
    )
    def versions(self, request, pk=None):

        document = self.get_object()

        versions = (
            document.versions
            .select_related("saved_by")
            .order_by("version_number")
        )

        serializer = DocumentVersionSerializer(
            versions,
            many=True,
            context=self.get_serializer_context(),
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    # ----------------------------------------------
    # Document Statistics
    # GET /api/documents/{id}/stats/
    # ----------------------------------------------

    @action(
        detail=True,
        methods=["get"],
        url_path="stats",
    )
    def stats(self, request, pk=None):

        document = self.get_object()

        statistics = Document.objects.filter(
            pk=document.pk
        ).aggregate(
            version_count=Count(
                "versions",
                distinct=True,
            ),
            comment_count=Count(
                "comments",
                distinct=True,
            ),
            contributor_count=Count(
                "versions__saved_by",
                distinct=True,
            ),
        )

        return Response(
            {
                "document_id": str(document.id),
                "title": document.title,
                **statistics,
            },
            status=status.HTTP_200_OK,
        )

    # ----------------------------------------------
    # Assign Tags to Document
    # POST /api/documents/{id}/tags/
    # ----------------------------------------------

    @action(
        detail=True,
        methods=["post"],
        url_path="tags",
    )
    def tags(self, request, pk=None):

        document = self.get_object()

        if not document.workspace.is_active:
            raise ValidationError({
                "workspace": "This workspace is inactive."
            })

        serializer = DocumentTagSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        document = assign_document_tags(
            document,
            serializer.validated_data["tag_ids"],
        )

        return Response(
            DocumentSerializer(
                document,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_200_OK,
        )