from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from django.conf import settings
from django.core.management.base import BaseCommand
from django_apscheduler.jobstores import DjangoJobStore
from django_apscheduler import util


@util.close_old_connections
def ping():
    """Тестовая джоба: просто пишет в консоль."""
    print(f"[ping] {datetime.now()}")


class Command(BaseCommand):
    help = "Запускает планировщик APScheduler"

    def handle(self, *args, **options):
        scheduler = BlockingScheduler(timezone=settings.TIME_ZONE)
        scheduler.add_jobstore(DjangoJobStore(), "default")

        scheduler.add_job(
            ping,
            trigger=IntervalTrigger(seconds=10),
            id="ping",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self.stdout.write(self.style.SUCCESS("Планировщик запущен, джоба 'ping' каждые 10 секунд"))

        try:
            scheduler.start()
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("Планировщик остановлен"))
            scheduler.shutdown()