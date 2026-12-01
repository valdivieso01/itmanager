from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('registration', '0001_initial'),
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
    ]
