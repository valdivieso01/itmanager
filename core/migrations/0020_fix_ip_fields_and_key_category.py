from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0019_auto_20190302_2113'),
    ]

    operations = [
        migrations.AddField(
            model_name='key',
            name='category',
            field=models.CharField(
                blank=True,
                choices=[
                    ('web', 'Web / Panel'),
                    ('ssh', 'SSH / Servidor'),
                    ('db', 'Base de Datos'),
                    ('vpn', 'VPN / Acceso Remoto'),
                    ('network', 'Red / WiFi / Firewall'),
                    ('email', 'Correo / Cloud'),
                    ('other', 'Otro'),
                ],
                default='other',
                max_length=20,
                verbose_name='Categoría',
            ),
        ),
        migrations.AddField(
            model_name='historicalkey',
            name='category',
            field=models.CharField(
                blank=True,
                choices=[
                    ('web', 'Web / Panel'),
                    ('ssh', 'SSH / Servidor'),
                    ('db', 'Base de Datos'),
                    ('vpn', 'VPN / Acceso Remoto'),
                    ('network', 'Red / WiFi / Firewall'),
                    ('email', 'Correo / Cloud'),
                    ('other', 'Otro'),
                ],
                default='other',
                max_length=20,
                verbose_name='Categoría',
            ),
        ),
        migrations.AlterField(
            model_name='key',
            name='url',
            field=models.CharField(blank=True, max_length=200, null=True, verbose_name='URL'),
        ),
        migrations.AlterField(
            model_name='historicalkey',
            name='url',
            field=models.CharField(blank=True, max_length=200, null=True, verbose_name='URL'),
        ),
        migrations.AlterField(
            model_name='surveyserver',
            name='ip',
            field=models.CharField(blank=True, max_length=45, null=True, verbose_name='IP'),
        ),
        migrations.AlterField(
            model_name='surveydevice',
            name='ip',
            field=models.CharField(blank=True, max_length=45, null=True, verbose_name='IP'),
        ),
    ]
