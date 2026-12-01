from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0020_fix_ip_fields_and_key_category'),
    ]

    operations = [
        migrations.CreateModel(
            name='Expiration',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(blank=True, default=django.utils.timezone.now, verbose_name='created_at')),
                ('last_modified_at', models.DateTimeField(blank=True, default=django.utils.timezone.now, verbose_name='last_modified_at')),
                ('title', models.CharField(max_length=100, verbose_name='Título')),
                ('category', models.CharField(choices=[('domain', 'Dominio'), ('ssl', 'Certificado SSL'), ('license', 'Licencia de Software'), ('warranty', 'Garantía de Hardware'), ('isp', 'Servicio / ISP'), ('contract', 'Contrato / Soporte'), ('other', 'Otro')], default='license', max_length=20, verbose_name='Categoría')),
                ('provider', models.CharField(blank=True, max_length=100, null=True, verbose_name='Proveedor')),
                ('due_date', models.DateField(verbose_name='Fecha de vencimiento')),
                ('cost', models.CharField(blank=True, max_length=50, null=True, verbose_name='Costo estimado')),
                ('auto_renew', models.BooleanField(default=False, verbose_name='Renovación automática')),
                ('notes', models.TextField(blank=True, null=True, verbose_name='Notas')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='core_expiration_created', to=settings.AUTH_USER_MODEL, verbose_name='Created by')),
                ('group', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.group', verbose_name='Grupo')),
                ('last_modified_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='core_expiration_last_modified', to=settings.AUTH_USER_MODEL, verbose_name='Last modified by')),
            ],
            options={
                'verbose_name': 'Vencimiento',
                'verbose_name_plural': 'Vencimientos',
                'ordering': ['due_date'],
            },
        ),
        migrations.CreateModel(
            name='Incident',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(blank=True, default=django.utils.timezone.now, verbose_name='created_at')),
                ('last_modified_at', models.DateTimeField(blank=True, default=django.utils.timezone.now, verbose_name='last_modified_at')),
                ('title', models.CharField(max_length=120, verbose_name='Título')),
                ('category', models.CharField(choices=[('incident', 'Incidente / Falla'), ('maintenance', 'Mantenimiento'), ('change', 'Cambio / Mejora'), ('support', 'Soporte Técnico')], default='incident', max_length=20, verbose_name='Tipo')),
                ('priority', models.CharField(choices=[('critical', 'Crítica'), ('high', 'Alta'), ('medium', 'Media'), ('low', 'Baja')], default='medium', max_length=20, verbose_name='Prioridad')),
                ('status', models.CharField(choices=[('open', 'Abierto'), ('in_progress', 'En progreso'), ('resolved', 'Resuelto')], default='open', max_length=20, verbose_name='Estado')),
                ('description', models.TextField(verbose_name='Descripción del problema / tarea')),
                ('resolution', models.TextField(blank=True, null=True, verbose_name='Resolución / Acciones tomadas')),
                ('resolved_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de resolución')),
                ('assigned_to', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assigned_incidents', to=settings.AUTH_USER_MODEL, verbose_name='Asignado a')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='core_incident_created', to=settings.AUTH_USER_MODEL, verbose_name='Created by')),
                ('group', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.group', verbose_name='Grupo / Cliente')),
                ('last_modified_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='core_incident_last_modified', to=settings.AUTH_USER_MODEL, verbose_name='Last modified by')),
            ],
            options={
                'verbose_name': 'Incidente',
                'verbose_name_plural': 'Incidentes',
                'ordering': ['-created_at'],
            },
        ),
    ]
