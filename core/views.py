from django.forms import forms
from django.http import HttpResponseRedirect, Http404, JsonResponse
from django.views.generic.base import TemplateView
from django.contrib.auth.models import User
from django.db.models import Q
from private_storage.views import PrivateStorageView
from .models import Group, Set, Key, Backup, Survey, Guide, storage2, SurveyUser, SurveyWorkStation, SurveyServer, SurveyDevice, Expiration, Incident
from .forms import GroupForm, SetForm, KeyForm, BackupForm, SurveyForm, GuideForm, SurveyUserForm, SurveyWorkStationForm, SurveyServerForm, SurveyDeviceForm, ExpirationForm, IncidentForm
from django.urls import reverse, reverse_lazy
from django.utils.timezone import now
from datetime import timedelta
from django.views.generic import ListView, DetailView, DeleteView, CreateView, UpdateView
from django.contrib.auth.views import LoginView
from registration.models import Key as PersonalKey, Guide as PersonalGuide, Note as PersonalNote
from messenger.models import Thread


class HomePage(TemplateView):
    template_name = "core/home.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return LoginView.as_view(template_name="registration/login.html")(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_groups = Group.objects.filter(members=user)

        context['kpi_groups'] = user_groups.count()
        context['kpi_sets'] = Set.objects.filter(group__members=user).count()
        context['kpi_keys'] = PersonalKey.objects.filter(profile__user=user).count() + Key.objects.filter(set__group__members=user).count()
        context['kpi_guides'] = PersonalGuide.objects.filter(profile__user=user).count() + Guide.objects.filter(set__group__members=user).count()
        context['kpi_notes'] = PersonalNote.objects.filter(profile__user=user).count()
        context['kpi_threads'] = Thread.objects.filter(users=user).count()
        context['kpi_users'] = User.objects.count() if user.is_superuser else 0
        context['kpi_assets'] = (
            SurveyServer.objects.filter(survey__set__group__members=user).count()
            + SurveyWorkStation.objects.filter(survey__set__group__members=user).count()
            + SurveyDevice.objects.filter(survey__set__group__members=user).count()
        )
        exp_qs = Expiration.objects.filter(Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)).distinct()
        today = now().date()
        context['kpi_expirations_total'] = exp_qs.count()
        context['kpi_expirations_alert'] = exp_qs.filter(due_date__lte=today + timedelta(days=30)).count()

        inc_qs = Incident.objects.filter(Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)).distinct()
        context['kpi_incidents_open'] = inc_qs.exclude(status='resolved').count()
        context['kpi_incidents_total'] = inc_qs.count()

        # Build recent activity feed across user's accessible resources
        recent = []
        for k in PersonalKey.objects.filter(profile__user=user).order_by('-last_modified_at')[:4]:
            recent.append({
                'title': k.name,
                'category': 'Credencial personal',
                'icon': 'fas fa-key',
                'url': reverse('key_detail', args=[k.slug]),
                'updated_at': k.last_modified_at,
            })
        for k in Key.objects.filter(set__group__members=user).select_related('set__group').order_by('-last_modified_at')[:4]:
            recent.append({
                'title': k.name,
                'category': f'Credencial · {k.set.group.name}',
                'icon': 'fas fa-key',
                'url': reverse('key_detail', args=[k.set.group.slug, k.set.slug, k.slug]),
                'updated_at': k.last_modified_at,
            })
        for g in PersonalGuide.objects.filter(profile__user=user).order_by('-last_modified_at')[:4]:
            recent.append({
                'title': g.name,
                'category': 'Guía personal',
                'icon': 'fas fa-book-reader',
                'url': reverse('guide_detail', args=[g.slug]),
                'updated_at': g.last_modified_at,
            })
        for g in Guide.objects.filter(set__group__members=user).select_related('set__group').order_by('-last_modified_at')[:4]:
            recent.append({
                'title': g.name,
                'category': f'Guía · {g.set.group.name}',
                'icon': 'fas fa-book-reader',
                'url': reverse('guide_detail', args=[g.set.group.slug, g.set.slug, g.slug]),
                'updated_at': g.last_modified_at,
            })
        for n in PersonalNote.objects.filter(profile__user=user).order_by('-last_modified_at')[:4]:
            recent.append({
                'title': n.name,
                'category': 'Nota rápida',
                'icon': 'fas fa-sticky-note',
                'url': reverse('note_detail', args=[n.slug]),
                'updated_at': n.last_modified_at,
            })
        for s in Survey.objects.filter(set__group__members=user).select_related('set__group').order_by('-last_modified_at')[:4]:
            recent.append({
                'title': s.name,
                'category': f'Relevamiento · {s.set.group.name}',
                'icon': 'fas fa-clipboard-check',
                'url': reverse('survey_detail', args=[s.set.group.slug, s.set.slug, s.slug]),
                'updated_at': s.last_modified_at,
            })

        recent.sort(key=lambda item: item['updated_at'], reverse=True)
        context['recent_activity'] = recent[:6]
        return context


def global_search(request):
    q = (request.GET.get('q') or '').strip()
    if len(q) < 2:
        return JsonResponse({'results': []})

    user = request.user
    results = []

    for grp in Group.objects.filter(members=user).filter(Q(name__icontains=q) | Q(description__icontains=q))[:5]:
        results.append({
            'type': 'Espacio',
            'icon': 'fas fa-layer-group',
            'title': grp.name,
            'subtitle': grp.description or 'Espacio de trabajo compartido',
            'url': reverse('group_detail', args=[grp.slug]),
        })

    for s in Set.objects.filter(group__members=user).filter(Q(name__icontains=q) | Q(description__icontains=q)).select_related('group')[:5]:
        results.append({
            'type': 'Carpeta',
            'icon': 'fas fa-folder-open',
            'title': s.name,
            'subtitle': f'Espacio: {s.group.name}',
            'url': reverse('set_detail', args=[s.group.slug, s.slug]),
        })

    for k in PersonalKey.objects.filter(profile__user=user).filter(Q(name__icontains=q) | Q(username__icontains=q) | Q(url__icontains=q) | Q(note__icontains=q))[:5]:
        results.append({
            'type': 'Credencial personal',
            'icon': 'fas fa-key',
            'title': k.name,
            'subtitle': k.username or k.url or 'Bóveda personal',
            'url': reverse('key_detail', args=[k.slug]),
        })

    for k in Key.objects.filter(set__group__members=user).filter(Q(name__icontains=q) | Q(username__icontains=q) | Q(url__icontains=q) | Q(note__icontains=q)).select_related('set__group')[:5]:
        results.append({
            'type': 'Credencial de grupo',
            'icon': 'fas fa-key',
            'title': k.name,
            'subtitle': f'{k.set.group.name} / {k.set.name}',
            'url': reverse('key_detail', args=[k.set.group.slug, k.set.slug, k.slug]),
        })

    for g in PersonalGuide.objects.filter(profile__user=user).filter(name__icontains=q)[:4]:
        results.append({
            'type': 'Guía personal',
            'icon': 'fas fa-book-reader',
            'title': g.name,
            'subtitle': 'Base de conocimiento personal',
            'url': reverse('guide_detail', args=[g.slug]),
        })

    for g in Guide.objects.filter(set__group__members=user).filter(name__icontains=q).select_related('set__group')[:4]:
        results.append({
            'type': 'Guía de grupo',
            'icon': 'fas fa-book-reader',
            'title': g.name,
            'subtitle': f'{g.set.group.name} / {g.set.name}',
            'url': reverse('guide_detail', args=[g.set.group.slug, g.set.slug, g.slug]),
        })

    for n in PersonalNote.objects.filter(profile__user=user).filter(Q(name__icontains=q) | Q(note__icontains=q))[:4]:
        results.append({
            'type': 'Nota',
            'icon': 'fas fa-sticky-note',
            'title': n.name,
            'subtitle': 'Bitácora personal',
            'url': reverse('note_detail', args=[n.slug]),
        })

    for sv in Survey.objects.filter(set__group__members=user).filter(Q(name__icontains=q) | Q(company__icontains=q) | Q(responsable__icontains=q)).select_related('set__group')[:4]:
        results.append({
            'type': 'Relevamiento',
            'icon': 'fas fa-clipboard-check',
            'title': sv.name,
            'subtitle': sv.company or f'{sv.set.group.name} / {sv.set.name}',
            'url': reverse('survey_detail', args=[sv.set.group.slug, sv.set.slug, sv.slug]),
        })

    for srv in SurveyServer.objects.filter(survey__set__group__members=user).filter(Q(name__icontains=q) | Q(ip__icontains=q) | Q(services__icontains=q)).select_related('survey__set__group')[:4]:
        results.append({
            'type': 'Servidor',
            'icon': 'fas fa-server',
            'title': srv.name or 'Servidor',
            'subtitle': f'IP: {srv.ip or "—"} · {srv.survey.name}',
            'url': reverse('surveyserver_list', args=[srv.survey.set.group.slug, srv.survey.set.slug, srv.survey.slug]),
        })

    for dev in SurveyDevice.objects.filter(survey__set__group__members=user).filter(Q(name__icontains=q) | Q(ip__icontains=q) | Q(type__icontains=q)).select_related('survey__set__group')[:4]:
        results.append({
            'type': 'Dispositivo',
            'icon': 'fas fa-network-wired',
            'title': dev.name or 'Dispositivo',
            'subtitle': f'IP: {dev.ip or "—"} · {dev.type or dev.survey.name}',
            'url': reverse('surveydevice_list', args=[dev.survey.set.group.slug, dev.survey.set.slug, dev.survey.slug]),
        })

    for ws in SurveyWorkStation.objects.filter(survey__set__group__members=user).filter(Q(name__icontains=q) | Q(user__icontains=q) | Q(windows_username__icontains=q)).select_related('survey__set__group')[:4]:
        results.append({
            'type': 'Puesto (PC)',
            'icon': 'fas fa-desktop',
            'title': ws.name,
            'subtitle': f'Usuario: {ws.user or ws.windows_username or "—"} · {ws.survey.name}',
            'url': reverse('surveyworkstation_list', args=[ws.survey.set.group.slug, ws.survey.set.slug, ws.survey.slug]),
        })

    for exp in Expiration.objects.filter(Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)).filter(Q(title__icontains=q) | Q(provider__icontains=q) | Q(notes__icontains=q)).distinct()[:4]:
        results.append({
            'type': 'Vencimiento',
            'icon': 'fas fa-calendar-alt',
            'title': exp.title,
            'subtitle': f'Vence: {exp.due_date.strftime("%d/%m/%Y")} · {exp.provider or exp.get_category_display()}',
            'url': reverse('expiration_list'),
        })

    for inc in Incident.objects.filter(Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)).filter(Q(title__icontains=q) | Q(description__icontains=q)).distinct()[:4]:
        results.append({
            'type': 'Incidente',
            'icon': 'fas fa-exclamation-triangle',
            'title': inc.title,
            'subtitle': f'{inc.get_status_display()} · Prioridad {inc.get_priority_display()}',
            'url': reverse('incident_detail', args=[inc.pk]),
        })

    return JsonResponse({'results': results[:20]})

# Groups


class GroupList(ListView):
    model = Group

    def get_queryset(self):
        return Group.objects.filter(members=self.request.user)


class GroupDetail(DetailView):
    model = Group

    def get_queryset(self):
        return Group.objects.filter(members=self.request.user)


class GroupDelete(DeleteView):
    model = Group

    def get_queryset(self):
        return Group.objects.filter(members=self.request.user)

    def get_success_url(self):
        return reverse_lazy('group_list') + '?deleted'


class GroupCreate(CreateView):
    model = Group
    form_class = GroupForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        self.object = form.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('group_list') + '?created'


class GroupUpdate(UpdateView):
    form_class = GroupForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return Group.objects.filter(members=self.request.user)

    def get_success_url(self):
        return reverse_lazy('group_list') + '?edited'


# Sets


class SetDetail(DetailView):
    model = Set

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Set.objects.get(slug=self.kwargs['set'], group__slug=self.kwargs['slug'], group__members=self.request.user):
            queryset = Set.objects.get(slug=self.kwargs['set'], group__slug=self.kwargs['slug'],
                                       group__members=self.request.user)

        if not queryset:
            raise forms.ValidationError("Set incorrect")

        return queryset


class SetUpdate(UpdateView):
    form_class = SetForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return Set.objects.filter(group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Set.objects.get(slug=self.kwargs['set'], group__slug=self.kwargs['slug'], group__members=self.request.user):
            queryset = Set.objects.get(slug=self.kwargs['set'], group__slug=self.kwargs['slug'],
                                       group__members=self.request.user)

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('group_detail', args=[self.object.group.slug]) + '?edited'


class SetCreate(CreateView):
    model = Set
    form_class = SetForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        group_slug = self.kwargs['slug']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        sets = form.instance.group.set_set.all()
        if Group.objects.get(slug=group_slug, members=self.request.user):
            for s in sets:
                if form.instance.name == s.name:
                    raise forms.ValidationError("Set exist")
            self.object = form.save()
            return HttpResponseRedirect(self.get_success_url())
        else:
            raise forms.ValidationError("Group incorrect")

    def get_success_url(self):
        return reverse_lazy('group_detail', args=[self.object.group.slug]) + '?created'


class SetDelete(DeleteView):
    model = Set

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        queryset = Set.objects.filter(group__slug=self.kwargs['slug'], slug=self.kwargs['set']).filter(
            group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': self.kwargs['slug'], 'set': self.kwargs['set']}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = Set.objects.filter(group__slug=self.kwargs['slug'], slug=self.kwargs['set'],
                                      group__members=self.request.user)
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('group_detail', args=[self.kwargs['slug']]) + '?deleted'


# Items

class MyStorageView2(PrivateStorageView):
    storage = storage2

    def can_access_file(self, private_file):
        groups = Group.objects.filter(members=self.request.user)
        group_name = self.request.path.split('/')
        group = Group.objects.get(pk=group_name[2])
        for g in groups:
            if g.pk == group.pk:
                return self.request


class KeyDetail(DetailView):
    model = Key

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Key.objects.get(slug=self.kwargs['key'], set__slug=self.kwargs['set'], set__group__slug=self.kwargs['slug'],
                           set__group__members=self.request.user):
            queryset = Key.objects.get(slug=self.kwargs['key'], set__slug=self.kwargs['set'],
                                       set__group__slug=self.kwargs['slug'], set__group__members=self.request.user)

        if not queryset:
            raise Http404

        return queryset


class KeyCreate(CreateView):
    model = Key
    form_class = KeyForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.key_set.all():
                if k.name == form.instance.name:
                    raise forms.ValidationError("Key exist")
            self.object = form.save()
            return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.object.group.slug, self.object.set.slug]) + '?created'


class KeyUpdate(UpdateView):
    form_class = KeyForm
    template_name_suffix = '_update_form'

    #No hay que usar form_valid en update view, hace que se ejecute dos veces el guardado de modelo y como uso cifrado lo realiza 2 veces.
    #def form_valid(self, form):
        #form.instance.last_modified_by = self.request.user
        #self.object = form.save()
        #return super().form_valid(form)

    def get_queryset(self):
        return Key.objects.filter(set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Key.objects.get(slug=self.kwargs['key'], set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set'],
                           set__group__members=self.request.user):
            queryset = Key.objects.get(slug=self.kwargs['key'], set__group__slug=self.kwargs['slug'],
                                       set__slug=self.kwargs['set'], set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('key_update', args=[self.object.set.group.slug, self.object.set.slug, self.object.slug]) + '?edited'


class KeyDelete(DeleteView):
    model = Key

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        key_slug = self.kwargs['key']

        queryset = Key.objects.filter(set__group__slug=group_slug, set__slug=set_slug, slug=key_slug).filter(
            set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'key': key_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = Key.objects.filter(set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set'],
                                      slug=self.kwargs['key'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.kwargs['slug'], self.kwargs['set']]) + '?deleted'


class GuideDetail(DetailView):
    model = Guide

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Guide.objects.get(slug=self.kwargs['guide'], set__slug=self.kwargs['set'],
                             set__group__slug=self.kwargs['slug'], set__group__members=self.request.user):
            queryset = Guide.objects.get(slug=self.kwargs['guide'], set__slug=self.kwargs['set'],
                                         set__group__slug=self.kwargs['slug'], set__group__members=self.request.user)

        if not queryset:
            raise Http404

        return queryset


class GuideCreate(CreateView):
    model = Guide
    form_class = GuideForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.guide_set.all():
                if k.name == form.instance.name:
                    raise forms.ValidationError("Guide exist")
            self.object = form.save()
            return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.object.group.slug, self.object.set.slug]) + '?created'


class GuideUpdate(UpdateView):
    form_class = GuideForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return Guide.objects.filter(set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Guide.objects.get(slug=self.kwargs['guide'], set__group__slug=self.kwargs['slug'],
                             set__slug=self.kwargs['set'], set__group__members=self.request.user):
            queryset = Guide.objects.get(slug=self.kwargs['guide'], set__group__slug=self.kwargs['slug'],
                                         set__slug=self.kwargs['set'], set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('guide_update',
                            args=[self.object.set.group.slug, self.object.set.slug, self.object.slug]) + '?edited'


class GuideDelete(DeleteView):
    model = Guide

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        guide_slug = self.kwargs['guide']

        queryset = Guide.objects.filter(set__group__slug=group_slug, set__slug=set_slug, slug=guide_slug).filter(
            set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'key': guide_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = Guide.objects.filter(set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set'],
                                        slug=self.kwargs['guide'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.kwargs['slug'], self.kwargs['set']]) + '?deleted'


class BackupDetail(DetailView):
    model = Backup

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Backup.objects.get(slug=self.kwargs['backup'], set__slug=self.kwargs['set'],
                              set__group__slug=self.kwargs['slug'], set__group__members=self.request.user):
            queryset = Backup.objects.get(slug=self.kwargs['backup'], set__slug=self.kwargs['set'],
                                          set__group__slug=self.kwargs['slug'], set__group__members=self.request.user)

        if not queryset:
            raise Http404

        return queryset


class BackupCreate(CreateView):
    model = Backup
    form_class = BackupForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.backup_set.all():
                if k.name == form.instance.name:
                    raise forms.ValidationError("Backup exist")
            self.object = form.save()
            return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.object.group.slug, self.object.set.slug]) + '?created'


class BackupUpdate(UpdateView):
    form_class = BackupForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return Backup.objects.filter(set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Backup.objects.get(slug=self.kwargs['backup'], set__group__slug=self.kwargs['slug'],
                              set__slug=self.kwargs['set'], set__group__members=self.request.user):
            queryset = Backup.objects.get(slug=self.kwargs['backup'], set__group__slug=self.kwargs['slug'],
                                          set__slug=self.kwargs['set'], set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('backup_update',
                            args=[self.object.set.group.slug, self.object.set.slug, self.object.slug]) + '?edited'


class BackupDelete(DeleteView):
    model = Backup

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        backup_slug = self.kwargs['backup']

        queryset = Backup.objects.filter(set__group__slug=group_slug, set__slug=set_slug, slug=backup_slug).filter(
            set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'backup': backup_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = Backup.objects.filter(set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set'],
                                         slug=self.kwargs['backup'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.kwargs['slug'], self.kwargs['set']]) + '?deleted'


class SurveyDetail(DetailView):
    model = Survey

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Survey.objects.get(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'],
                              set__slug=self.kwargs['set'], set__group__members=self.request.user):
            queryset = Survey.objects.get(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'],
                                          set__slug=self.kwargs['set'], set__group__members=self.request.user)

        if not queryset:
            raise Http404

        return queryset


class SurveyCreate(CreateView):
    model = Survey
    form_class = SurveyForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.survey_set.all():
                if k.name == form.instance.name:
                    raise forms.ValidationError("Survey exist")
            self.object = form.save()
            return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.object.group.slug, self.object.set.slug]) + '?created'


class SurveyUpdate(UpdateView):
    form_class = SurveyForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return Survey.objects.filter(set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if Survey.objects.get(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'],
                              set__slug=self.kwargs['set'], set__group__members=self.request.user):
            queryset = Survey.objects.get(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'],
                                          set__slug=self.kwargs['set'], set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('survey_update',
                            args=[self.object.set.group.slug, self.object.set.slug, self.object.slug]) + '?edited'


class SurveyDelete(DeleteView):
    model = Survey

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']

        queryset = Survey.objects.filter(set__group__slug=group_slug, set__slug=set_slug, slug=survey_slug).filter(
            set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'key': survey_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = Survey.objects.filter(set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set'],
                                         slug=self.kwargs['survey'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse_lazy('set_detail', args=[self.kwargs['slug'], self.kwargs['set']]) + '?deleted'


class SurveyUserList(ListView):
    model = SurveyUser

    def get_queryset(self):
        return SurveyUser.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['group_slug'] = self.kwargs['slug']
        context['set_slug'] = self.kwargs['set']
        context['survey_slug'] = self.kwargs['survey']
        context['survey_obj'] = Survey.objects.filter(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set']).first()
        return context


class SurveyUserCreate(CreateView):
    model = SurveyUser
    form_class = SurveyUserForm

    def form_valid(self, form):
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        form.instance.survey = Survey.objects.get(set__group__slug=group_slug, set__slug=set_slug, slug=survey_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.survey_set.all():
                if k.set == form.instance.survey.set:
                    for j in form.instance.survey.surveyuser_set.all():
                        if j.full_name == form.instance.full_name:
                            raise forms.ValidationError("Survey User exist")
                    self.object = form.save()
                    return HttpResponseRedirect(self.get_success_url())
                else:
                    raise forms.ValidationError("Survey not exist")
        else:
            raise forms.ValidationError("User don't have permission")

    def get_success_url(self):
        return reverse_lazy('survey_detail', args=[self.object.set.group.slug, self.object.set.slug, self.object.survey.slug]) + '?created'


class SurveyUserUpdate(UpdateView):
    form_class = SurveyUserForm
    template_name_suffix = '_update_form'

    def get_queryset(self):

        return SurveyUser.objects.filter(survey__set__group__members=self.request.user)

    def get_object(self, queryset=None):

        if queryset is None:
            queryset = self.get_queryset()

        if SurveyUser.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyuser'], survey__set__group__members=self.request.user):
            queryset = SurveyUser.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyuser'], survey__set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('surveyuser_update', args=[self.object.survey.set.group.slug, self.object.survey.set.slug, self.object.survey.slug, self.object.slug]) + '?edited'


class SurveyUserDelete(DeleteView):
    model = SurveyUser

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        surveyuser_slug = self.kwargs['surveyuser']

        queryset = SurveyUser.objects.filter(survey__set__group__slug=group_slug, survey__set__slug=set_slug, survey__slug=survey_slug, slug=surveyuser_slug).filter(
            survey__set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'survey': survey_slug, 'surveyuser': surveyuser_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = SurveyUser.objects.filter(survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__slug=self.kwargs['survey'], slug=self.kwargs['surveyuser'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        if SurveyUser.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user):
          return reverse_lazy('surveyuser_list', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'
        else:
         return reverse_lazy('survey_detail', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'


class SurveyWorkStationList(ListView):
    model = SurveyWorkStation

    def get_queryset(self):
        return SurveyWorkStation.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'],
                                         survey__set__slug=self.kwargs['set'],
                                         survey__set__group__members=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['group_slug'] = self.kwargs['slug']
        context['set_slug'] = self.kwargs['set']
        context['survey_slug'] = self.kwargs['survey']
        context['survey_obj'] = Survey.objects.filter(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set']).first()
        return context


class SurveyWorkStationCreate(CreateView):
    model = SurveyWorkStation
    form_class = SurveyWorkStationForm

    def form_valid(self, form):
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        form.instance.survey = Survey.objects.get(set__group__slug=group_slug, set__slug=set_slug, slug=survey_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.survey_set.all():
                if k.set == form.instance.survey.set:
                    for j in form.instance.survey.surveyworkstation_set.all():
                        if j.name == form.instance.name:
                            raise forms.ValidationError("Survey Workstation exist")
                    self.object = form.save()
                    return HttpResponseRedirect(self.get_success_url())
                else:
                    raise forms.ValidationError("Survey not exist")

        else:
            raise forms.ValidationError("User don't have permission")

    def get_success_url(self):
        return reverse_lazy('survey_detail', args=[self.object.group.slug, self.object.set.slug, self.object.survey.slug]) + '?created'


class SurveyWorkStationUpdate(UpdateView):
    form_class = SurveyWorkStationForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return SurveyWorkStation.objects.filter(survey__set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if SurveyWorkStation.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyworkstation'], survey__set__group__members=self.request.user):
            queryset = SurveyWorkStation.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyworkstation'], survey__set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('surveyworkstation_update', args=[self.object.survey.set.group.slug, self.object.survey.set.slug, self.object.survey.slug, self.object.slug]) + '?edited'


class SurveyWorkStationDelete(DeleteView):
    model = SurveyWorkStation

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        surveyworkstation_slug = self.kwargs['surveyworkstation']

        queryset = SurveyWorkStation.objects.filter(survey__set__group__slug=group_slug, survey__set__slug=set_slug, survey__slug=survey_slug, slug=surveyworkstation_slug).filter(
            survey__set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'survey': survey_slug, 'surveyworkstation': surveyworkstation_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = SurveyWorkStation.objects.filter(survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__slug=self.kwargs['survey'], slug=self.kwargs['surveyworkstation'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        if SurveyWorkStation.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user):
          return reverse_lazy('surveyworkstation_list', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'
        else:
         return reverse_lazy('survey_detail', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'


class SurveyServerList(ListView):
    model = SurveyServer

    def get_queryset(self):
        return SurveyServer.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['group_slug'] = self.kwargs['slug']
        context['set_slug'] = self.kwargs['set']
        context['survey_slug'] = self.kwargs['survey']
        context['survey_obj'] = Survey.objects.filter(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set']).first()
        return context


class SurveyServerCreate(CreateView):
    model = SurveyServer
    form_class = SurveyServerForm

    def form_valid(self, form):
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        form.instance.survey = Survey.objects.get(set__group__slug=group_slug, set__slug=set_slug, slug=survey_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.survey_set.all():
                if k.set == form.instance.survey.set:
                    for j in form.instance.survey.surveyserver_set.all():
                        if j.name == form.instance.name:
                            raise forms.ValidationError("Survey Server exist")
                    self.object = form.save()
                    return HttpResponseRedirect(self.get_success_url())
                else:
                    raise forms.ValidationError("Survey not exist")

        else:
            raise forms.ValidationError("User don't have permission")

    def get_success_url(self):
        return reverse_lazy('survey_detail', args=[self.object.group.slug, self.object.set.slug, self.object.survey.slug]) + '?created'


class SurveyServerUpdate(UpdateView):
    form_class = SurveyServerForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return SurveyServer.objects.filter(survey__set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if SurveyServer.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyserver'], survey__set__group__members=self.request.user):
            queryset = SurveyServer.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveyserver'], survey__set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('surveyserver_update', args=[self.object.survey.set.group.slug, self.object.survey.set.slug, self.object.survey.slug, self.object.slug]) + '?edited'


class SurveyServerDelete(DeleteView):
    model = SurveyServer

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        surveyserver_slug = self.kwargs['surveyserver']

        queryset = SurveyServer.objects.filter(survey__set__group__slug=group_slug, survey__set__slug=set_slug, survey__slug=survey_slug, slug=surveyserver_slug).filter(
            survey__set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'survey': survey_slug, 'surveyserver': surveyserver_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = SurveyServer.objects.filter(survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__slug=self.kwargs['survey'], slug=self.kwargs['surveyserver'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        if SurveyServer.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user):
          return reverse_lazy('surveyserver_list', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'
        else:
         return reverse_lazy('survey_detail', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'


class SurveyDeviceList(ListView):
    model = SurveyDevice

    def get_queryset(self):
        return SurveyDevice.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['group_slug'] = self.kwargs['slug']
        context['set_slug'] = self.kwargs['set']
        context['survey_slug'] = self.kwargs['survey']
        context['survey_obj'] = Survey.objects.filter(slug=self.kwargs['survey'], set__group__slug=self.kwargs['slug'], set__slug=self.kwargs['set']).first()
        return context


class SurveyDeviceCreate(CreateView):
    model = SurveyDevice
    form_class = SurveyDeviceForm

    def form_valid(self, form):
        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        form.instance.group = Group.objects.get(slug=group_slug, members=self.request.user)
        form.instance.set = Set.objects.get(group__slug=group_slug, slug=set_slug)
        form.instance.survey = Survey.objects.get(set__group__slug=group_slug, set__slug=set_slug, slug=survey_slug)
        if form.instance.group == form.instance.set.group:
            for k in form.instance.set.survey_set.all():
                if k.set == form.instance.survey.set:
                    for j in form.instance.survey.surveydevice_set.all():
                        if j.name == form.instance.name:
                            raise forms.ValidationError("Survey Device exist")
                    self.object = form.save()
                    return HttpResponseRedirect(self.get_success_url())
                else:
                    raise forms.ValidationError("Survey not exist")

        else:
            raise forms.ValidationError("User don't have permission")

    def get_success_url(self):
        return reverse_lazy('survey_detail', args=[self.object.group.slug, self.object.set.slug, self.object.survey.slug]) + '?created'


class SurveyDeviceUpdate(UpdateView):
    form_class = SurveyDeviceForm
    template_name_suffix = '_update_form'

    def get_queryset(self):
        return SurveyDevice.objects.filter(survey__set__group__members=self.request.user)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        if SurveyDevice.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveydevice'], survey__set__group__members=self.request.user):
            queryset = SurveyDevice.objects.get(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], slug=self.kwargs['surveydevice'], survey__set__group__members=self.request.user)

        context = {'las_modified_by': self.request.user.username}

        if not queryset:
            raise Http404

        return queryset

    def get_success_url(self):
        return reverse_lazy('surveydevice_update', args=[self.object.survey.set.group.slug, self.object.survey.set.slug, self.object.survey.slug, self.object.slug]) + '?edited'


class SurveyDeviceDelete(DeleteView):
    model = SurveyDevice

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.get_queryset()

        group_slug = self.kwargs['slug']
        set_slug = self.kwargs['set']
        survey_slug = self.kwargs['survey']
        surveydevice_slug = self.kwargs['surveydevice']

        queryset = SurveyDevice.objects.filter(survey__set__group__slug=group_slug, survey__set__slug=set_slug, survey__slug=survey_slug, slug=surveydevice_slug).filter(survey__set__group__members=self.request.user)

        if not queryset:
            raise Http404

        context = {'group': group_slug, 'set': set_slug, 'survey': survey_slug, 'surveydevice': surveydevice_slug}
        return context

    def delete(self, request, *args, **kwargs):

        queryset = SurveyDevice.objects.filter(survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__slug=self.kwargs['survey'], slug=self.kwargs['surveydevice'])
        queryset.delete()

        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        if SurveyDevice.objects.filter(survey__slug=self.kwargs['survey'], survey__set__group__slug=self.kwargs['slug'], survey__set__slug=self.kwargs['set'], survey__set__group__members=self.request.user):
          return reverse_lazy('surveydevice_list', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'
        else:
         return reverse_lazy('survey_detail', args=[self.kwargs['slug'], self.kwargs['set'], self.kwargs['survey']]) + '?deleted'


# qr

def search_qr_set(request, pk):
    try:
        set_obj = Set.objects.get(pk=pk)
        group = Group.objects.get(slug=set_obj.group.slug)
        url = f'/set_detail/{group.slug}/{set_obj.slug}'
    except Set.DoesNotExist:
        raise Http404("Object does not exist")
    return HttpResponseRedirect(url)

def search_qr_key(request, pk):
    try:
        key = Key.objects.get(pk=pk)
        set_obj = Set.objects.get(group=key.set.group, slug=key.set.slug)
        group = Group.objects.get(slug=set_obj.group.slug)
        url = f'/key_detail/{group.slug}/{set_obj.slug}/{key.slug}'
    except (Set.DoesNotExist, Key.DoesNotExist):
        raise Http404("Object does not exist")
    return HttpResponseRedirect(url)

def search_qr_backup(request, pk):
    try:
        backup = Backup.objects.get(pk=pk)
        set_obj = Set.objects.get(group=backup.set.group, slug=backup.set.slug)
        group = Group.objects.get(slug=set_obj.group.slug)
        url = f'/backup_detail/{group.slug}/{set_obj.slug}/{backup.slug}'
    except (Set.DoesNotExist, Backup.DoesNotExist):
        raise Http404("Object does not exist")
    return HttpResponseRedirect(url)

def search_qr_guide(request, pk):
    try:
        guide = Guide.objects.get(pk=pk)
        set_obj = Set.objects.get(group=guide.set.group, slug=guide.set.slug)
        group = Group.objects.get(slug=set_obj.group.slug)
        url = f'/guide_detail/{group.slug}/{set_obj.slug}/{guide.slug}'
    except (Set.DoesNotExist, Guide.DoesNotExist):
        raise Http404("Object does not exist")
    return HttpResponseRedirect(url)

def search_qr_survey(request, pk):
    try:
        survey = Survey.objects.get(pk=pk)
        set_obj = Set.objects.get(group=survey.set.group, slug=survey.set.slug)
        group = Group.objects.get(slug=set_obj.group.slug)
        url = f'/survey_detail/{group.slug}/{set_obj.slug}/{survey.slug}'
    except (Set.DoesNotExist, Survey.DoesNotExist):
        raise Http404("Object does not exist")
    return HttpResponseRedirect(url)



# ==============================================================================
# Vencimientos y Renovaciones (Expirations)
# ==============================================================================

class ExpirationList(ListView):
    model = Expiration
    template_name = 'core/expiration_list.html'
    context_object_name = 'expirations'

    def get_queryset(self):
        user = self.request.user
        qs = Expiration.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)
        ).select_related('group').distinct().order_by('due_date')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(provider__icontains=q) | Q(notes__icontains=q))

        status = self.request.GET.get('status', '').strip()
        today = now().date()
        if status == 'expired':
            qs = qs.filter(due_date__lt=today)
        elif status == 'warning':
            qs = qs.filter(due_date__gte=today, due_date__lte=today + timedelta(days=30))
        elif status == 'ok':
            qs = qs.filter(due_date__gt=today + timedelta(days=30))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        base_qs = Expiration.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)
        ).distinct()
        today = now().date()
        context['count_expired'] = base_qs.filter(due_date__lt=today).count()
        context['count_warning'] = base_qs.filter(due_date__gte=today, due_date__lte=today + timedelta(days=30)).count()
        context['count_ok'] = base_qs.filter(due_date__gt=today + timedelta(days=30)).count()
        return context


class ExpirationCreate(CreateView):
    model = Expiration
    form_class = ExpirationForm
    template_name = 'core/expiration_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.last_modified_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('expiration_list') + '?created'


class ExpirationUpdate(UpdateView):
    model = Expiration
    form_class = ExpirationForm
    template_name = 'core/expiration_form.html'

    def get_queryset(self):
        user = self.request.user
        return Expiration.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)
        ).distinct()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.last_modified_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('expiration_list') + '?edited'


class ExpirationDelete(DeleteView):
    model = Expiration
    template_name = 'core/expiration_confirm_delete.html'

    def get_queryset(self):
        user = self.request.user
        return Expiration.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(group__isnull=True)
        ).distinct()

    def get_success_url(self):
        return reverse_lazy('expiration_list') + '?deleted'


# ==============================================================================
# Bitácora de Incidentes & Mantenimientos (Incidents)
# ==============================================================================

class IncidentList(ListView):
    model = Incident
    template_name = 'core/incident_list.html'
    context_object_name = 'incidents'

    def get_queryset(self):
        user = self.request.user
        qs = Incident.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)
        ).select_related('group', 'assigned_to', 'created_by').distinct().order_by('-created_at')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(resolution__icontains=q))

        status = self.request.GET.get('status', '').strip()
        if status in ('open', 'in_progress', 'resolved'):
            qs = qs.filter(status=status)

        priority = self.request.GET.get('priority', '').strip()
        if priority in ('critical', 'high', 'medium', 'low'):
            qs = qs.filter(priority=priority)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        base_qs = Incident.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)
        ).distinct()
        context['count_open'] = base_qs.filter(status='open').count()
        context['count_in_progress'] = base_qs.filter(status='in_progress').count()
        context['count_resolved'] = base_qs.filter(status='resolved').count()
        return context


class IncidentDetail(DetailView):
    model = Incident
    template_name = 'core/incident_detail.html'
    context_object_name = 'incident'

    def get_queryset(self):
        user = self.request.user
        return Incident.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)
        ).select_related('group', 'assigned_to', 'created_by', 'last_modified_by').distinct()


class IncidentCreate(CreateView):
    model = Incident
    form_class = IncidentForm
    template_name = 'core/incident_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.last_modified_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('incident_list') + '?created'


class IncidentUpdate(UpdateView):
    model = Incident
    form_class = IncidentForm
    template_name = 'core/incident_form.html'

    def get_queryset(self):
        user = self.request.user
        return Incident.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)
        ).distinct()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.last_modified_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('incident_detail', args=[self.object.pk]) + '?edited'


class IncidentDelete(DeleteView):
    model = Incident
    template_name = 'core/incident_confirm_delete.html'

    def get_queryset(self):
        user = self.request.user
        return Incident.objects.filter(
            Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True)
        ).distinct()

    def get_success_url(self):
        return reverse_lazy('incident_list') + '?deleted'


def incident_set_status(request, pk, new_status):
    if new_status not in ('open', 'in_progress', 'resolved'):
        raise Http404
    user = request.user
    incident = Incident.objects.filter(
        Q(group__members=user) | Q(created_by=user) | Q(assigned_to=user) | Q(group__isnull=True),
        pk=pk,
    ).distinct().first()
    if not incident:
        raise Http404
    incident.status = new_status
    incident.last_modified_by = user
    incident.save()
    return HttpResponseRedirect(reverse('incident_detail', args=[incident.pk]) + '?edited')
