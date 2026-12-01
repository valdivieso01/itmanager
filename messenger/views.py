from django.contrib.auth.models import User
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.timezone import localtime
from django.views.generic import TemplateView
from django.views.generic.detail import DetailView
from .models import Thread, Message


def _get_sidebar_threads(user):
    threads = []
    for t in user.threads.prefetch_related('users__profile', 'messages').all():
        last_msg = t.messages.last()
        other = t.users.exclude(pk=user.pk).first()
        if other and last_msg:
            threads.append({
                'thread': t,
                'other': other,
                'last_message': last_msg,
            })
    return threads


class ThreadList(TemplateView):
    template_name = "messenger/thread_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sidebar_threads'] = _get_sidebar_threads(self.request.user)
        context['team_users'] = User.objects.exclude(pk=self.request.user.pk).select_related('profile').order_by('first_name', 'username')
        return context


class ThreadDetail(DetailView):
    model = Thread
    template_name = "messenger/thread_detail.html"

    def get_object(self):
        obj = super(ThreadDetail, self).get_object()
        if self.request.user not in obj.users.all():
            raise Http404()
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sidebar_threads'] = _get_sidebar_threads(self.request.user)
        context['peer'] = self.object.users.exclude(pk=self.request.user.pk).select_related('profile').first()
        context['team_users'] = User.objects.exclude(pk=self.request.user.pk).select_related('profile').order_by('first_name', 'username')
        return context


def add_message(request, pk):
    if not request.user.is_authenticated:
        raise Http404("User is not authenticated")

    thread = get_object_or_404(Thread, pk=pk)
    if request.user not in thread.users.all():
        raise Http404()

    content = (request.POST.get('content') or request.GET.get('content') or '').strip()
    json_response = {'created': False}
    if content:
        message = Message.objects.create(user=request.user, content=content)
        thread.messages.add(message)
        json_response['created'] = True
        json_response['id'] = message.pk
        json_response['content'] = message.content
        json_response['time'] = localtime(message.created).strftime('%H:%M')
        json_response['first'] = thread.messages.count() == 1

    return JsonResponse(json_response)


def poll_messages(request, pk):
    if not request.user.is_authenticated:
        raise Http404()
    thread = get_object_or_404(Thread, pk=pk)
    if request.user not in thread.users.all():
        raise Http404()

    after_id = request.GET.get('after', '0')
    try:
        after_id = int(after_id)
    except ValueError:
        after_id = 0

    new_msgs = thread.messages.filter(pk__gt=after_id).select_related('user')
    data = [
        {
            'id': m.pk,
            'content': m.content,
            'is_mine': m.user_id == request.user.pk,
            'sender': m.user.get_full_name() or m.user.username,
            'time': localtime(m.created).strftime('%H:%M'),
        }
        for m in new_msgs
    ]
    return JsonResponse({'messages': data})


def start_thread(request, username):
    user = get_object_or_404(User, username=username)
    if user == request.user:
        return redirect(reverse_lazy('messenger:list'))
    thread = Thread.objects.find_or_create(user, request.user)
    return redirect(reverse_lazy('messenger:detail', args=[thread.pk]))
