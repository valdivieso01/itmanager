import os
from django.core.files import File
from cryptography.fernet import Fernet
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.template.defaultfilters import slugify
from django.utils.timezone import now
from encrypted_model_fields.fields import EncryptedCharField
from ckeditor_uploader.fields import RichTextUploadingField
from private_storage.fields import PrivateFileField
from private_storage.storage.files import PrivateFileSystemStorage
from simple_history.models import HistoricalRecords

storage2 = PrivateFileSystemStorage(
    location=os.path.join(getattr(settings, 'PRIVATE_STORAGE_ROOT', os.path.join(settings.BASE_DIR, 'media')), 'group-private'),
    base_url='/group-private/'
)


class CommonInfo(models.Model):
    created_at = models.DateTimeField("created_at", default=now, blank=True)
    last_modified_at = models.DateTimeField("last_modified_at", default=now, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Created by", related_name="%(app_label)s_%(class)s_created", on_delete=models.CASCADE, null=True, blank=True)
    last_modified_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Last modified by", related_name="%(app_label)s_%(class)s_last_modified", on_delete=models.CASCADE, null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.created_at:
            self.created_at = now()
        self.last_modified_at = now()
        super(CommonInfo, self).save(*args, **kwargs)

    class Meta:
        abstract = True


KEY_CATEGORY_CHOICES = [
    ('web', 'Web / Panel'),
    ('ssh', 'SSH / Servidor'),
    ('db', 'Base de Datos'),
    ('vpn', 'VPN / Acceso Remoto'),
    ('network', 'Red / WiFi / Firewall'),
    ('email', 'Correo / Cloud'),
    ('other', 'Otro'),
]


def _encrypt_file_once(file_field):
    if not file_field:
        return
    try:
        file_path = file_field.path
        if not os.path.exists(file_path):
            return
        with open(file_path, 'rb') as f:
            data = f.read()
        if not data or data.startswith(b'gAAAAA'):
            return
        key = getattr(settings, 'FIELD_ENCRYPTION_KEY', None)
        if not key:
            return
        fernet = Fernet(key.encode() if isinstance(key, str) else key)
        encrypted = fernet.encrypt(data)
        with open(file_path, 'wb') as f:
            f.write(encrypted)
    except Exception:
        pass


def custom_upload_to(instance, filename):
    if instance.pk:
        try:
            old_instance = Group.objects.get(pk=instance.pk)
            if old_instance.image:
                old_instance.image.delete(save=False)
        except Group.DoesNotExist:
            pass
    return 'images/' + filename


class Group(CommonInfo):
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=100, blank=True)
    members = models.ManyToManyField(User)
    slug = models.SlugField(unique=True)
    image = models.ImageField(upload_to=custom_upload_to, blank=True, null=True)

    class Meta:
        verbose_name = "Group"
        verbose_name_plural = "Groups"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Group, self).save(*args, **kwargs)


class Set(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    description = models.CharField(max_length=100, blank=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Set"
        verbose_name_plural = "Sets"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Set, self).save(*args, **kwargs)


def upload_key(instance, filename):
    return os.path.join("%s/" % instance.set.group.pk, "keys/", filename)


class Key(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    category = models.CharField(verbose_name="Categoría", max_length=20, choices=KEY_CATEGORY_CHOICES, default='other', blank=True)
    username = models.CharField(verbose_name="Username", max_length=50, blank=True, null=True)
    password = EncryptedCharField(verbose_name="Password", max_length=50, blank=True, null=True)
    note = models.CharField(verbose_name="Note", max_length=200, blank=True, null=True)
    url = models.CharField(verbose_name="URL", max_length=200, blank=True, null=True)
    file = PrivateFileField("File", storage=storage2, upload_to=upload_key, blank=True, null=True)
    set = models.ForeignKey(Set, on_delete=models.CASCADE)
    slug = models.SlugField()
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Key"
        verbose_name_plural = "Keys"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Key, self).save(*args, **kwargs)
        _encrypt_file_once(self.file)

#Antes usaba señales para cifrar archivos, ahora lo hago desde la funcion save
#@receiver(post_save, sender=Key)
#def save_key(sender, instance, **kwargs):
#
#    if instance.file:
#        key = "hIgxKFW5_BIEi2NL3I_Sg3HEj8Xk-RO0ug3lSc7q9a0="
#        encrypted = ''
#        input_file = instance.file.path
#        print(input_file)
#        output_file = instance.file.path
#        with open(input_file, 'rb') as f:
#            data = f.read()
#        fernet = Fernet(key)
#        encrypted = fernet.encrypt(data)
#        print(encrypted)
#        print("-------")
#        with open(output_file, 'wb') as f:
#            f.write(encrypted)


def upload_guide(instance, filename):
    return os.path.join("%s/" % instance.set.group.pk, "guides/", filename)


class Guide(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    guide = RichTextUploadingField(verbose_name="Text", blank=True, null=True)
    file = PrivateFileField("File", storage=storage2, upload_to=upload_guide, blank=True, null=True)
    set = models.ForeignKey(Set, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Guide"
        verbose_name_plural = "Guides"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Guide, self).save(*args, **kwargs)
        _encrypt_file_once(self.file)


def upload_backup(instance, filename):
    return os.path.join("%s/" % instance.set.group.pk, "backups/", filename)


class Backup(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    note = models.CharField(verbose_name="Note", max_length=200, blank=True, null=True)
    file = PrivateFileField("File", storage=storage2, upload_to=upload_backup)
    set = models.ForeignKey(Set, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Backup"
        verbose_name_plural = "Backups"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Backup, self).save(*args, **kwargs)
        _encrypt_file_once(self.file)


def upload_survey(instance, filename):
    return os.path.join("%s/" % instance.set.group.pk, "surveys/", filename)


class Survey(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    responsable = models.CharField(verbose_name="Responsable", max_length=50, blank=True, null=True)
    company = models.CharField(verbose_name="Company", max_length=50, blank=True, null=True)
    address = models.CharField(verbose_name="Address", max_length=50, blank=True, null=True)
    telephone = models.CharField(verbose_name="Telephone", max_length=50, blank=True, null=True)
    email = models.CharField(verbose_name="Email", max_length=50, blank=True, null=True)
    webpage = models.CharField(verbose_name="Webpage", max_length=50, blank=True, null=True)
    workhours = models.CharField(verbose_name="Workhours", max_length=50, blank=True, null=True)
    business_name = models.CharField(verbose_name="Business Name", max_length=50, blank=True, null=True)
    tax_residence = models.CharField(verbose_name="Tax Residence", max_length=50, blank=True, null=True)
    cuit = models.CharField(verbose_name="CUIT", max_length=50, blank=True, null=True)
    category = models.CharField(verbose_name="Category", max_length=50, blank=True, null=True)
    observations = models.TextField(verbose_name="Observation", max_length=200, blank=True, null=True)
    file = PrivateFileField("File", storage=storage2, upload_to=upload_survey, blank=True, null=True)
    set = models.ForeignKey(Set, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Survey"
        verbose_name_plural = "Surveys"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Survey, self).save(*args, **kwargs)
        _encrypt_file_once(self.file)


class SurveyWorkStation(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50)
    user = models.CharField(verbose_name="User", max_length=50, blank=True, null=True)
    charge = models.CharField(verbose_name="Charge", max_length=50, blank=True, null=True)
    telephone = models.CharField(verbose_name="Telephone", max_length=50, blank=True, null=True)
    email = models.CharField(verbose_name="Email", max_length=50, blank=True, null=True)
    user_location = models.CharField(verbose_name="User Location", max_length=50, blank=True, null=True)
    files_location = models.CharField(verbose_name="Files Location", max_length=50, blank=True, null=True)
    windows_username = models.CharField(verbose_name="Windows Username", max_length=50, blank=True, null=True)
    windows_password = models.CharField(verbose_name="Windows Password", max_length=50, blank=True, null=True)
    windows_version = models.CharField(verbose_name="Windows Version", max_length=50, blank=True, null=True)
    software_additional = models.CharField(verbose_name="Software Additional", max_length=50, blank=True, null=True)
    email_type = models.CharField(verbose_name="Email Type", max_length=50, blank=True, null=True)
    server_connections = models.CharField(verbose_name="Server Connections", max_length=50, blank=True, null=True)
    observations = models.TextField(verbose_name="Observation", max_length=200, blank=True, null=True)
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Survey WorkStation"
        verbose_name_plural = "Surveys WorkStations"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(SurveyWorkStation, self).save(*args, **kwargs)


class SurveyUser(CommonInfo):
    full_name = models.CharField(verbose_name="Full Name", max_length=50, blank=True, null=True)
    Department = models.CharField(verbose_name="Department", max_length=50, blank=True, null=True)
    job_title = models.CharField(verbose_name="Job Title", max_length=50, blank=True, null=True)
    phone_number = models.CharField(verbose_name="Phone Number", max_length=50, blank=True, null=True)
    intern_number = models.CharField(verbose_name="Intern Number", max_length=50, blank=True, null=True)
    country = models.CharField(verbose_name="Country", max_length=50, blank=True, null=True)
    city = models.CharField(verbose_name="City", max_length=50, blank=True, null=True)
    address = models.CharField(verbose_name="Address", max_length=50, blank=True, null=True)
    email = models.CharField(verbose_name="Email", max_length=50, blank=True, null=True)
    observations = models.TextField(verbose_name="Observations", max_length=200, blank=True, null=True)
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Survey User"
        verbose_name_plural = "Surveys Users"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.full_name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.full_name)
        super(SurveyUser, self).save(*args, **kwargs)


class SurveyServer(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50, blank=True, null=True)
    ip = models.CharField(verbose_name="IP", max_length=45, blank=True, null=True)
    connection = models.CharField(verbose_name="Connection", max_length=50, blank=True, null=True)
    username = models.CharField(verbose_name="Username", max_length=50, blank=True, null=True)
    password = models.CharField(verbose_name="Password", max_length=50, blank=True, null=True)
    services = models.CharField(verbose_name="Services", max_length=50, blank=True, null=True)
    observations = models.TextField(verbose_name="Note", max_length=200, blank=True, null=True)
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Survey Server"
        verbose_name_plural = "Surveys Servers"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(SurveyServer, self).save(*args, **kwargs)


class SurveyDevice(CommonInfo):
    name = models.CharField(verbose_name="Name", max_length=50, blank=True, null=True)
    ip = models.CharField(verbose_name="IP", max_length=45, blank=True, null=True)
    connection = models.CharField(verbose_name="Connection", max_length=50, blank=True, null=True)
    username = models.CharField(verbose_name="Username", max_length=50, blank=True, null=True)
    password = models.CharField(verbose_name="Password", max_length=50, blank=True, null=True)
    type = models.CharField(verbose_name="Type", max_length=50, blank=True, null=True)
    observations = models.TextField(verbose_name="Note", max_length=200, blank=True, null=True)
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE)
    slug = models.SlugField()

    class Meta:
        verbose_name = "Survey Device"
        verbose_name_plural = "Surveys Devices"
        ordering = ['last_modified_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(SurveyDevice, self).save(*args, **kwargs)


EXPIRATION_CATEGORY_CHOICES = [
    ('domain', 'Dominio'),
    ('ssl', 'Certificado SSL'),
    ('license', 'Licencia de Software'),
    ('warranty', 'Garantía de Hardware'),
    ('isp', 'Servicio / ISP'),
    ('contract', 'Contrato / Soporte'),
    ('other', 'Otro'),
]


class Expiration(CommonInfo):
    title = models.CharField(verbose_name="Título", max_length=100)
    category = models.CharField(verbose_name="Categoría", max_length=20, choices=EXPIRATION_CATEGORY_CHOICES, default='license')
    provider = models.CharField(verbose_name="Proveedor", max_length=100, blank=True, null=True)
    due_date = models.DateField(verbose_name="Fecha de vencimiento")
    group = models.ForeignKey(Group, verbose_name="Grupo", on_delete=models.SET_NULL, blank=True, null=True)
    cost = models.CharField(verbose_name="Costo estimado", max_length=50, blank=True, null=True)
    auto_renew = models.BooleanField(verbose_name="Renovación automática", default=False)
    notes = models.TextField(verbose_name="Notas", blank=True, null=True)

    class Meta:
        verbose_name = "Vencimiento"
        verbose_name_plural = "Vencimientos"
        ordering = ['due_date']

    def __str__(self):
        return self.title

    @property
    def days_remaining(self):
        return (self.due_date - now().date()).days

    @property
    def status_code(self):
        days = self.days_remaining
        if days < 0:
            return 'expired'
        if days <= 30:
            return 'warning'
        return 'ok'


INCIDENT_CATEGORY_CHOICES = [
    ('incident', 'Incidente / Falla'),
    ('maintenance', 'Mantenimiento'),
    ('change', 'Cambio / Mejora'),
    ('support', 'Soporte Técnico'),
]

INCIDENT_PRIORITY_CHOICES = [
    ('critical', 'Crítica'),
    ('high', 'Alta'),
    ('medium', 'Media'),
    ('low', 'Baja'),
]

INCIDENT_STATUS_CHOICES = [
    ('open', 'Abierto'),
    ('in_progress', 'En progreso'),
    ('resolved', 'Resuelto'),
]


class Incident(CommonInfo):
    title = models.CharField(verbose_name="Título", max_length=120)
    group = models.ForeignKey(Group, verbose_name="Grupo / Cliente", on_delete=models.SET_NULL, blank=True, null=True)
    category = models.CharField(verbose_name="Tipo", max_length=20, choices=INCIDENT_CATEGORY_CHOICES, default='incident')
    priority = models.CharField(verbose_name="Prioridad", max_length=20, choices=INCIDENT_PRIORITY_CHOICES, default='medium')
    status = models.CharField(verbose_name="Estado", max_length=20, choices=INCIDENT_STATUS_CHOICES, default='open')
    assigned_to = models.ForeignKey(User, verbose_name="Asignado a", related_name="assigned_incidents", on_delete=models.SET_NULL, blank=True, null=True)
    description = models.TextField(verbose_name="Descripción del problema / tarea")
    resolution = models.TextField(verbose_name="Resolución / Acciones tomadas", blank=True, null=True)
    resolved_at = models.DateTimeField(verbose_name="Fecha de resolución", blank=True, null=True)

    class Meta:
        verbose_name = "Incidente"
        verbose_name_plural = "Incidentes"
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == 'resolved' and not self.resolved_at:
            self.resolved_at = now()
        elif self.status != 'resolved':
            self.resolved_at = None
        super(Incident, self).save(*args, **kwargs)
