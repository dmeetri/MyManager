import json
import time

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import StreamingHttpResponse
from django.views import View
from django.views.generic import TemplateView

from .services import collect_metrics


class DashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = "metrics/data.html"

    def test_func(self):
        return self.request.user.is_staff


class MetricsStreamView(LoginRequiredMixin, UserPassesTestMixin, View):
    """SSE-поток: раз в секунду отправляет JSON с метриками."""
    def test_func(self):
        return self.request.user.is_staff

    def get(self, request):
        def event_stream():
            try:
                while True:
                    data = collect_metrics()
                    yield f"data: {json.dumps(data)}\n\n"
                    time.sleep(1)
            except GeneratorExit:
                # Клиент закрыл вкладку / соединение — выходим тихо.
                return

        response = StreamingHttpResponse(
            event_stream(),
            content_type="text/event-stream",
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"  # отключает буферизацию nginx
        return response
