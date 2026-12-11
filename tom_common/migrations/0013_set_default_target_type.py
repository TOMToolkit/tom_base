from django.db import migrations
from django.conf import settings


def set_default_target_type(apps, schema_editor):
    Preferences = apps.get_model('tom_common', 'Preferences')
    for preference in Preferences.objects.all():
        if getattr(settings, 'TARGET_TYPE', 'SIDEREAL') != 'SIDEREAL' and preference.default_target_type == 'SIDEREAL':
            preference.default_target_type = getattr(settings, 'TARGET_TYPE', 'SIDEREAL')
            preference.save()


class Migration(migrations.Migration):
    """This is a data migration that sets the default table preferences for users who already existed in the DB
       and had their preferences default to sidereal in migration 0010.
    """

    dependencies = [
        ('tom_common', '0012_alter_preferences_default_target_type'),
    ]

    # The lambda is a noop so this migration remains reversible.
    operations = [
        migrations.RunPython(set_default_target_type, lambda *args, **kwargs: None),
    ]
