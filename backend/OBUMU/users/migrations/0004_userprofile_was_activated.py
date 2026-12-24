from django.db import migrations, models


def mark_activated(apps, schema_editor):
    UserProfile = apps.get_model('users', 'UserProfile')
    UserProfile.objects.filter(
        models.Q(user__is_active=True) | models.Q(user__last_login__isnull=False)
    ).update(was_activated=True)


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0003_legal_consent'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='was_activated',
            field=models.BooleanField(db_default=False, default=False, editable=False, verbose_name='Daha önce etkinleşti'),
        ),
        migrations.RunPython(mark_activated, migrations.RunPython.noop),
    ]
