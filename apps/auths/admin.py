from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from apps.auths.forms import UserCreationForm, UserChangeForm
from apps.auths.models import User

from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.models import Group
from django.db.models import Count, QuerySet
from django.http import HttpRequest
from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import BooleanRadioFilter
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm



@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    form = UserChangeForm
    change_password_form = AdminPasswordChangeForm
    ordering = ("email",)
    list_display = ("user_header", "active_label", "staff_label", "posts_count")
    list_filter = (
        ("is_active", BooleanRadioFilter),
        ("is_staff", BooleanRadioFilter),
    )
    
    search_fields = ('email','first_name', 'last_name')
    filter_horizontal = ("groups", "user_permissions")
    readonly_fields = ("last_login",)
    actions = ("activate_users", "deactivate_users")
    fieldsets = (
        ("Personal info", {"classes" : ["tab"], "fields": ("first_name", "last_name", "email", "password")}),
        (
            "Permissions",
            {
                "classes": ["tab"],
                "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),

            },
        ),
        ("Important dates", {"classes": ["tab"], "fields": ("last_login",)}),
    ) 
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "password1", "password2")}),

    )

    def get_queryset(self, request: HttpRequest) -> QuerySet[User]:
        return super().get_queryset(request).annotate(posts_count=Count("posts"))

    @display(description="User", header=True)
    def user_header(self, obj: User) -> tuple[str, str, str]:
        full_name = f"{obj.first_name} {obj.last_name}".strip() or obj.email
        initials = "".join(part[:1] for part in (obj.first_name, obj.last_name) if part).upper or obj.email[:1].upper()
        return full_name, obj.email, initials

    @display(description="Active", label={"yes": "success", "no": "danger"})
    def active_label(self, obj: User) -> tuple[str, str] :
        if obj.is_active:
            return "yes", "Yes"
        return "no", "No"
    
    @display(description="Staff", label={"yes": "info", "no": "warning"})
    def staff_label(self, obj: User) -> tuple[str, str] :
        if obj.is_staff:
            return "yes", "Yes"
        return "no", "No"

    @display(description="Posts", ordering="posts_count")
    def posts_count(self, obj: User) -> int:
        return obj.posts_count

    @admin.action(description="Activate")
    def activate_users(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} users activated")

    @admin.action(description="Deactivate")
    def deactivate_users(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} users deactivated")

admin.site.unregister(Group)
admin.site.index_title = "Dashboard"

@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass