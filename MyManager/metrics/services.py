import platform
import time

import psutil
from django.contrib.auth import get_user_model

from files.models import (
    Department, Document, DocumentCategory, Tag, TagCategory,
)


def _db_counts():
    return {
        "documents": Document.objects.count(),
        "departments": Department.objects.count(),
        "categories": DocumentCategory.objects.count(),
        "tags": Tag.objects.count(),
        "tag_categories": TagCategory.objects.count(),
    }


def _user_counts():
    User = get_user_model()
    return {
        "total": User.objects.count(),
        "active": User.objects.filter(is_active=True).count(),
        "staff": User.objects.filter(is_staff=True).count(),
    }


def collect_metrics():
    """Собирает все метрики в один dict. Вызывается раз в секунду из SSE."""
    disk = psutil.disk_usage("/")
    mem = psutil.virtual_memory()
    cpu_percent = psutil.cpu_percent(interval=None)  # неблокирующий, % с прошлого вызова
    boot = psutil.boot_time()
    uptime_seconds = int(time.time() - boot)
    proc = psutil.Process()

    return {
        "timestamp": time.time(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "python": platform.python_version(),
        },
        "db": _db_counts(),
        "users": _user_counts(),
        "disk": {
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "percent": disk.percent,
        },
        "memory": {
            "total": mem.total,
            "available": mem.available,
            "used": mem.used,
            "percent": mem.percent,
        },
        "cpu": {
            "percent": cpu_percent,
            "cores": psutil.cpu_count(logical=True),
            "physical": psutil.cpu_count(logical=False),
        },
        "uptime": {
            "seconds": uptime_seconds,
            "human": _human_uptime(uptime_seconds),
        },
        "process": {
            "rss": proc.memory_info().rss,
            "cpu_percent": proc.cpu_percent(interval=None),
            "threads": proc.num_threads(),
        },
    }


def _human_uptime(seconds: int) -> str:
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days} д")
    if hours:
        parts.append(f"{hours} ч")
    parts.append(f"{minutes} мин")
    return " ".join(parts)
