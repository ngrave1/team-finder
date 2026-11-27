from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import User


class Command(BaseCommand):
    help = "Создать демонстрационные аккаунты и проекты без изменения существующих паролей."

    @transaction.atomic
    def handle(self, *args, **options):
        accounts = [
            ("maria@yandex.ru", "Мария", "Иванова", "Разрабатываю веб-приложения на Django."),
            ("ivan@example.com", "Иван", "Петров", "Интересуюсь интерфейсами и доступностью."),
            ("anna@example.com", "Анна", "Смирнова", "Занимаюсь дизайном цифровых продуктов."),
        ]
        names = ["Планировщик путешествий", "Дневник привычек", "Каталог городских событий"]
        users = []
        projects = []
        for index, (email, name, surname, about) in enumerate(accounts):
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"name": name, "surname": surname, "about": about},
            )
            if created:
                user.set_password("password")
                user.save(update_fields=["password"])
            project, _ = Project.objects.get_or_create(
                owner=user,
                name=names[index],
                defaults={
                    "description": "Ищем команду для совместной работы над pet-проектом. "
                    "Будем рады разработчикам, дизайнерам и тестировщикам.",
                },
            )
            project.participants.add(user)
            users.append(user)
            projects.append(project)
        for user in User.objects.all():
            if not user.avatar or not user.avatar.storage.exists(user.avatar.name):
                user.avatar = user._generate_avatar()
                user.save(update_fields=["avatar"])
        users[0].favorites.add(projects[1])
        projects[0].participants.add(users[1])
        self.stdout.write(
            self.style.SUCCESS("Демонстрационные данные готовы. Пароль новых аккаунтов — password.")
        )
