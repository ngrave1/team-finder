import django.db.models.functions.text
import users.validators
from django.db import migrations, models


def normalize_contacts(apps, schema_editor):
    User = apps.get_model("users", "User")
    users = list(User.objects.using(schema_editor.connection.alias).all())
    emails = set()
    phones = set()
    for user in users:
        email = user.email.strip().lower()
        phone = user.phone or None
        if phone and phone.startswith("8") and len(phone) == 11:
            phone = "+7" + phone[1:]
        if email in emails or (phone and phone in phones):
            raise RuntimeError("Устраните повторяющиеся email и телефоны перед миграцией.")
        emails.add(email)
        if phone:
            phones.add(phone)
        user.email = email
        user.phone = phone
    User.objects.using(schema_editor.connection.alias).bulk_update(users, ["email", "phone"])


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("projects", "0001_initial"),
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="favorites",
            field=models.ManyToManyField(
                blank=True,
                related_name="interested_users",
                to="projects.project",
                verbose_name="Избранные проекты",
            ),
        ),
        migrations.AlterField(
            model_name="user",
            name="phone",
            field=models.CharField(
                blank=True,
                max_length=12,
                null=True,
                unique=True,
                validators=[users.validators.validate_phone],
                verbose_name="Телефон",
            ),
        ),
        migrations.RunPython(normalize_contacts, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower("email"), name="users_email_ci_unique"
            ),
        ),
    ]
