# API Design

## Convention

APIs follow REST conventions: resources are nouns, HTTP methods express intent, status codes are accurate, responses are consistent, and lists are always paginated.

## Why

Consistent API design reduces integration friction, makes errors predictable, and prevents the common mistake of returning 200 for everything and encoding success/failure in the response body.

---

## URL structure

- Resources are plural nouns: `/users/`, `/orders/`, `/invoices/`
- Nested resources express ownership: `/users/{id}/addresses/`
- Actions that don't map cleanly to CRUD use verbs as sub-resources: `/users/{id}/deactivate/`
- Always use trailing slash (Django convention)
- Versioning in the URL prefix: `/api/v1/`

```
GET     /api/v1/users/              # list
POST    /api/v1/users/              # create
GET     /api/v1/users/{id}/        # retrieve
PATCH   /api/v1/users/{id}/        # partial update
DELETE  /api/v1/users/{id}/        # delete
POST    /api/v1/users/{id}/deactivate/   # action
```

---

## HTTP status codes

Use the correct code — never return 200 for an error.

| Situation | Code |
|---|---|
| Resource created | `201 Created` |
| Action succeeded with no body | `204 No Content` |
| Bad input / validation error | `400 Bad Request` |
| Missing or invalid auth token | `401 Unauthorized` |
| Authenticated but not allowed | `403 Forbidden` |
| Resource not found | `404 Not Found` |
| Conflict (duplicate, state violation) | `409 Conflict` |
| Unhandled server error | `500 Internal Server Error` |

---

## Response structure

### Single resource

```json
{
  "id": 1,
  "email": "user@example.com",
  "full_name": "Jane Doe",
  "is_active": true,
  "created_at": "2024-03-01T12:00:00Z"
}
```

### Error

All errors follow the same shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid input",
    "detail": {
      "email": ["Enter a valid email address."],
      "password": ["This field is required."]
    }
  }
}
```

- `code`: machine-readable string, stable across versions
- `message`: human-readable summary
- `detail`: field-level errors when applicable (validation), omitted otherwise

---

## Pagination

All list endpoints are paginated. Default page size: 20. Maximum: 100.

### Response shape

```json
{
  "count": 153,
  "next": "https://api.example.com/api/v1/users/?page=3",
  "previous": "https://api.example.com/api/v1/users/?page=1",
  "results": [...]
}
```

### DRF setup

```python
# config/settings.py
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}
```

Custom paginator when you need to override per-view:

```python
# apps/accounts/pagination.py
from rest_framework.pagination import PageNumberPagination

class UserPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
```

Never return an unpaginated list — even if the dataset is small today.

---

## Filtering and ordering

Use query parameters for filtering. Use `ordering` for sort:

```
GET /api/v1/users/?is_active=true&ordering=-created_at
GET /api/v1/orders/?status=pending&created_after=2024-01-01
```

DRF with django-filter:

```python
# apps/accounts/views.py
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

class UserListView(ListAPIView):
    serializer_class = UserSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["is_active"]
    ordering_fields = ["created_at", "full_name"]
    ordering = ["-created_at"]
```

---

## Good example

```python
# apps/accounts/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.accounts.serializers import UserCreateSerializer, UserSerializer
from apps.accounts.services import UserService
from apps.accounts.exceptions import EmailAlreadyExistsError

class UserCreateView(APIView):
    def post(self, request) -> Response:
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = UserService().create(serializer.validated_data)
        except EmailAlreadyExistsError:
            return Response(
                {"error": {"code": "email_already_exists", "message": "This email is already registered."}},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
```

---

## Bad example

```python
# Returning 200 for everything — never do this
@api_view(["POST"])
def create_user(request):
    if not request.data.get("email"):
        return Response({"success": False, "error": "email required"})  # should be 400
    user = User.objects.create(**request.data)
    return Response({"success": True, "user": user.id})  # should be 201
```

```python
# Unpaginated list — never do this
class UserListView(APIView):
    def get(self, request) -> Response:
        users = User.objects.all()
        return Response(UserSerializer(users, many=True).data)
```

---

## Datetime fields

- Always use `TIMESTAMPTZ` (timezone-aware) in the database
- Always return ISO 8601 UTC in responses: `"2024-03-01T12:00:00Z"`
- Never return naive datetimes or Unix timestamps in public APIs

---

## Enforcement

**Not enforced**: pagination, status codes and the error envelope depend on each framework's setup (DRF `DEFAULT_PAGINATION_CLASS` and `EXCEPTION_HANDLER`, FastAPI exception handlers). Add a project test that asserts that setup, and review new endpoints.

## Related

- [Input Validation](../security/input-validation.md)
- [Django App Structure](./django-app-structure.md)
- [Naming Conventions](../database/naming-conventions.md)
