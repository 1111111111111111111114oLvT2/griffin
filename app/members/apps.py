from django.apps import AppConfig


class MembersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "members"

    # def ready(self):
    #     self.create_superuser_if_not_exists()

    # def create_superuser_if_not_exists(self):
    #     from griffin.settings import SUPER_USER
    #     from .models import Member

    #     if SUPER_USER["email"] and SUPER_USER["password"]:
    #         try:
    #             user, created = Member.objects.get_or_create(
    #                 email=SUPER_USER["email"],
    #                 defaults={
    #                     "is_superuser": True,
    #                     "is_staff": True,
    #                     "is_active": True,
    #                 },
    #             )

    #             if created:
    #                 user.set_password(SUPER_USER["password"])
    #                 user.save()

    #                 print(f"Superusuário criado: {SUPER_USER['email']}")
    #             else:
    #                 print(f"Superusuário já existe: {SUPER_USER['email']}")

    #         except Exception as error:
    #             print(f"{error}")
    #     else:
    #         print("WARNING: as credenciais de super usuário não foram definidas!")
