from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tom_common', '0009_split_target_list_columns'),
    ]

    operations = [
        migrations.AddField(
            model_name='preferences',
            name='default_target_type',
            field=models.CharField(
                choices=[('SIDEREAL', 'Sidereal'), ('NON_SIDEREAL', 'Nonsidereal')],
                default='SIDEREAL',
                max_length=20,
            ),
        ),
    ]
