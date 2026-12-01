from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView
from django.urls import reverse_lazy

from . import models, forms

# TODO
# Добавить декораторы для требования входа в систему

class CreateFileView(CreateView):
    model = models.Document
    template_name = 'files/create.html'
    success_url = reverse_lazy('files-list')


class ListFilesView(ListView):
    model = models.Document
    template_name = "files/list.html"
    context_object_name = "file"
    paginate_by = 50

    def get_filter_form(self):
        return forms.FilterForm(self.request.GET or None)

    def get_queryset(self):
        qs = super().get_queryset()
        form = self.get_filter_form()

        if form.is_valid():
            data = form.cleaned_data
            if data.get('department'):
                qs = qs.filter(department=data['department'])
            if data.get('docs_category'):
                qs = qs.filter(category=data['docs_category'])
            if data.get('category'):
                qs = qs.filter(tags__category=data['category'])
            if data.get('tag'):
                qs = qs.filter(tags=data['tag'])

        return qs.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_filter_form()

        params = self.request.GET.copy()
        params.pop('page', None)
        context['filter_params'] = params.urlencode()

        return context


class DetailFileView(DetailView):
    pass


class DeleteFilesView(DeleteView):
    pass


class UpdateFileView(UpdateView):
    pass
