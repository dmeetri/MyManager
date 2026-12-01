from django.views.generic import CreateView, ListView, DetailView, DeleteView, UpdateView
from django.urls import reverse_lazy

from . import models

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


class DetailFileView(DetailView):
    pass


class DeleteFilesView(DeleteView):
    pass


class UpdateFileView(UpdateView):
    pass
