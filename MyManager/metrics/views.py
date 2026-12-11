import json
import time

from django.http import StreamingHttpResponse
from django.views import View
from django.views.generic import TemplateView

from .services import collect_metrics


class DashboardView(TemplateView):
    template_name = "metrics/data.html"


class MetricsStreamView(View):
    """SSE-поток: раз в секунду отправляет JSON с метриками."""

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
