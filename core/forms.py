from django import forms
from .models import Group, Set, Key, Backup, Survey, Guide, SurveyUser, SurveyDevice, SurveyServer, SurveyWorkStation, Expiration, Incident
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit, Button


class GroupForm(forms.ModelForm):
    class Meta:
        model = Group

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(
            Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SetForm(forms.ModelForm):
    class Meta:
        model = Set

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'group',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(
            Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class KeyForm(forms.ModelForm):
    class Meta:
        model = Key

        fields = [
            'name',
            'category',
            'username',
            'password',
            'note',
            'url',
            'file',
        ]

        labels = {
            'name': '',
            'category': '',
            'username': '',
            'password': '',
            'note': '',
            'url': '',
            'file': '',
        }

        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la credencial'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Usuario'}),
            'password': forms.PasswordInput(render_value=True, attrs={'class': 'form-control', 'placeholder': 'Contraseña'}),
            'note': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Notas'}),
            'url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'URL / Host'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_id = 'key-form'
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(
            Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class GuideForm(forms.ModelForm):
    class Meta:
        model = Guide

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'set',
            'slug',
        ]

        labels = {
            'name': '',
            'guide': '',
        }

        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Name'}),
            'guide': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Guide'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(
            Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class BackupForm(forms.ModelForm):
    class Meta:
        model = Backup

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'set',
            'slug',
        ]


        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SurveyForm(forms.ModelForm):
    class Meta:
        model = Survey

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'set',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SurveyUserForm(forms.ModelForm):
    class Meta:
        model = SurveyUser

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'survey',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SurveyWorkStationForm(forms.ModelForm):
    class Meta:
        model = SurveyWorkStation

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'survey',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SurveyServerForm(forms.ModelForm):
    class Meta:
        model = SurveyServer

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'survey',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class SurveyDeviceForm(forms.ModelForm):
    class Meta:
        model = SurveyDevice

        exclude = [
            'created_by',
            'last_modified_at',
            'created_at',
            'last_modified_by',
            'survey',
            'slug',
        ]

        labels = {

        }

        widgets = {

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))



class ExpirationForm(forms.ModelForm):
    class Meta:
        model = Expiration
        fields = ['title', 'category', 'provider', 'due_date', 'group', 'cost', 'auto_renew', 'notes']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Dominio empresa.com, SSL Wildcard, Licencia Office 365'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'provider': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Cloudflare, GoDaddy, Microsoft, ISP'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'group': forms.Select(attrs={'class': 'form-control'}),
            'cost': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: USD 120 / año'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Detalles de renovación, cuenta asociada, N° de cliente...'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['group'].queryset = Group.objects.filter(members=user)
        self.fields['group'].empty_label = '— Sin espacio asociado —'
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))


class IncidentForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ['title', 'group', 'category', 'priority', 'status', 'assigned_to', 'description', 'resolution']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Caída de enlace ISP principal / Cambio de disco RAID'}),
            'group': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'assigned_to': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe el síntoma, alcance o procedimiento a realizar...'}),
            'resolution': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Acciones tomadas, causa raíz o notas de cierre (opcional)...'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['group'].queryset = Group.objects.filter(members=user)
        self.fields['group'].empty_label = '— General / Sin espacio —'
        self.fields['assigned_to'].empty_label = '— Sin asignar —'
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.add_input(Submit('submit', 'Guardar'))
        self.helper.add_input(Button('cancel', 'Cancelar', css_class='btn btn-secondary', onclick="window.history.back()"))
