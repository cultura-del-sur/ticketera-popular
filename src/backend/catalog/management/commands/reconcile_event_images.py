import logging
from datetime import timedelta

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalog.models import Event, PendingImageDeletion
from catalog.services import retry_image_deletion


logger = logging.getLogger(__name__)


def stored_images(storage, directory="events"):
    try:
        directories, files = storage.listdir(directory)
    except FileNotFoundError:
        return
    for name in files:
        yield f"{directory}/{name}"
    for name in directories:
        yield from stored_images(storage, f"{directory}/{name}")


class Command(BaseCommand):
    help = "Retry committed image deletions and remove orphan uploads after a rollback. Schedule hourly."

    def add_arguments(self, parser):
        parser.add_argument("--grace-hours", type=int, default=24)

    def handle(self, *args, **options):
        if options["grace_hours"] < 1:
            raise ValueError("grace-hours must be positive")
        storage = default_storage
        for deletion_id in PendingImageDeletion.objects.values_list("pk", flat=True).iterator():
            retry_image_deletion(deletion_id, storage)

        cutoff = timezone.now() - timedelta(hours=options["grace_hours"])
        referenced = set(Event.objects.exclude(image="").values_list("image", flat=True))
        for name in stored_images(storage):
            if name in referenced:
                continue
            try:
                if storage.get_modified_time(name) >= cutoff:
                    continue
                # Recheck the database immediately before deleting an old upload.
                if Event.objects.filter(image=name).exists():
                    continue
                storage.delete(name)
            except FileNotFoundError:
                continue
            except Exception:
                logger.exception("Could not reconcile orphan event image %s", name)
