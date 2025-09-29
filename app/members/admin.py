from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import Member


# for anyone who wants to fix the issues reported by pyright, may the God have mercy on your soul
# ~Ryster


@admin.register(Member)
class MemberAdmin(BaseUserAdmin):  # pyright: ignore[reportMissingTypeArgument]
    list_display = ('email', 'is_staff', 'is_active', 'get_groups')  # pyright: ignore[reportUnannotatedClassAttribute]
    list_filter = ('is_staff', 'is_active', 'groups')  # pyright: ignore[reportUnannotatedClassAttribute]
    search_fields = ('email',)  # pyright: ignore[reportUnannotatedClassAttribute]
    ordering = ('email',)  # pyright: ignore[reportUnannotatedClassAttribute]
    filter_horizontal = ('groups', 'user_permissions',)  # pyright: ignore[reportUnannotatedClassAttribute]

    fieldsets = (  # pyright: ignore[reportUnannotatedClassAttribute]
        (None, {'fields': ('email', 'password')}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login',)}),
    )
    add_fieldsets = (  # pyright: ignore[reportUnannotatedClassAttribute, reportAny]
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2'),
        }),
    )

    def get_groups(self, obj):  # pyright: ignore[reportUnknownParameterType]
        return ", ".join([group.name for group in obj.groups.all()])  # pyright: ignore[reportUnknownArgumentType]
    get_groups.short_description = 'Groups'  # pyright: ignore[reportFunctionMemberAccess]
