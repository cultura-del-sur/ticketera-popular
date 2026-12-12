import io
import tempfile
import os
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.test import TransactionTestCase
from django.db import connection, transaction
from django.core.management import call_command
from django.core.files.storage import default_storage
from django.utils import timezone

from access import services as access_services
from access.models import Venue

from .models import Event, PendingImageDeletion
from . import services


def image_file(image_format="PNG"):
    output = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(output, format=image_format)
    return SimpleUploadedFile("cartel.bin", output.getvalue(), content_type="application/octet-stream")


class EventImageTests(TestCase):
    def setUp(self):
        temporary_media = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_media.cleanup)
        override = override_settings(MEDIA_ROOT=temporary_media.name)
        override.enable()
        self.addCleanup(override.disable)
        users = get_user_model()
        platform = users.objects.create_superuser("platform_img", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager_img", "manager@example.com", "safe-pass-123")
        self.other = users.objects.create_user("other_img", "other@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=platform, user=self.other, venue=self.other_venue)
        self.event = Event.objects.create(
            venue=self.venue, title="Concierto", description="Música en vivo",
            status="public", publication_at=timezone.now() - timedelta(minutes=1),
        )
        self.url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/image/"
        self.public_url = f"/api/v1/public/venues/{self.venue.slug}/events/{self.event.id}/"
        self.login(self.manager, self.venue)

    def login(self, user, venue):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id)
        session.save()

    def stored_path(self):
        self.event.refresh_from_db()
        return Path(settings.MEDIA_ROOT) / self.event.image.name

    def test_upload_replace_and_delete_keep_public_image_current(self):
        for image_format, suffix in (("PNG", ".png"), ("JPEG", ".jpg"), ("WEBP", ".webp")):
            with self.subTest(image_format=image_format):
                old_path = self.stored_path() if self.event.image else None
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.post(self.url, {"image": image_file(image_format), "image_alt": f"Cartel {image_format}"})
                self.assertEqual(response.status_code, 200, response.content)
                current_path = self.stored_path()
                self.assertTrue(current_path.exists())
                self.assertEqual(current_path.suffix, suffix)
                self.assertFalse(old_path and old_path.exists())
                self.assertEqual(response.json()["image"]["alt"], f"Cartel {image_format}")
                public_image = self.client.get(self.public_url).json()["image"]
                self.assertEqual(public_image["alt"], f"Cartel {image_format}")
                self.assertIn(self.event.image.name, public_image["url"])
        old_path = self.stored_path()
        with self.captureOnCommitCallbacks(execute=True):
            removed = self.client.delete(self.url)
        self.assertEqual(removed.status_code, 200)
        self.assertIsNone(removed.json()["image"])
        self.assertFalse(old_path.exists())
        self.assertIsNone(self.client.get(self.public_url).json()["image"])

    def test_invalid_file_size_type_and_alt_preserve_previous_image(self):
        self.assertEqual(self.client.post(self.url, {"image": image_file(), "image_alt": "Cartel"}).status_code, 200)
        old_path = self.stored_path()
        for uploaded, alt, field in (
            (image_file(), " ", "image_alt"),
            (SimpleUploadedFile("big.png", b"x" * (1024 * 1024 + 1)), "Nuevo", "image"),
            (SimpleUploadedFile("fake.png", b"not an image"), "Nuevo", "image"),
            (None, "Nuevo", "image"),
        ):
            with self.subTest(field=field, uploaded=uploaded.name if uploaded else None):
                body = {"image_alt": alt}
                if uploaded is not None:
                    body["image"] = uploaded
                response = self.client.post(self.url, body)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["fields"])
                self.assertEqual(self.stored_path(), old_path)
                self.assertTrue(old_path.exists())

    def test_image_at_exact_one_megabyte_limit_is_accepted(self):
        image_bytes = image_file().read()
        uploaded = SimpleUploadedFile(
            "limit.png", image_bytes + b"\0" * (services.MAX_EVENT_IMAGE_BYTES - len(image_bytes)),
            content_type="image/png",
        )
        response = self.client.post(self.url, {"image": uploaded, "image_alt": "Cartel al límite"})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.stored_path().stat().st_size, services.MAX_EVENT_IMAGE_BYTES)
        self.assertEqual(self.event.image_alt, "Cartel al límite")

    def test_other_venue_and_logged_out_user_cannot_change_image(self):
        self.login(self.other, self.other_venue)
        for response in (
            self.client.post(self.url, {"image": image_file(), "image_alt": "Robado"}),
            self.client.delete(self.url),
        ):
            self.assertEqual(response.status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.post(self.url, {"image": image_file(), "image_alt": "Robado"}).status_code, 403)
        self.assertFalse(self.event.image)


class EventImageConsistencyTests(TransactionTestCase):
    login = EventImageTests.login

    def setUp(self):
        EventImageTests.setUp(self)

    def upload(self, alt="Nuevo"):
        return services.save_event_image(
            actor=self.manager, venue_id=self.venue.id, event_id=self.event.id,
            active_venue_id=str(self.venue.id), uploaded=image_file(), alt=alt,
        )

    def image_names(self):
        return {str(path.relative_to(settings.MEDIA_ROOT)) for path in Path(settings.MEDIA_ROOT).rglob("*.png")}

    def age_files(self):
        old = (timezone.now() - timedelta(hours=25)).timestamp()
        for name in self.image_names():
            os.utime(Path(settings.MEDIA_ROOT) / name, (old, old))

    def test_outer_rollback_reconciles_new_file_without_changing_database(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.upload()
                self.assertEqual(len(self.image_names()), 1)
                raise RuntimeError("rollback")
        self.event.refresh_from_db()
        self.assertFalse(self.event.image)
        self.age_files()
        call_command("reconcile_event_images")
        self.assertEqual(self.image_names(), set())

    def test_failed_outer_commit_reconciles_new_file(self):
        def failed_commit():
            connection.rollback()
            raise OSError("commit failed")

        with patch.object(connection, "commit", side_effect=failed_commit):
            with self.assertRaises(OSError):
                with transaction.atomic():
                    self.upload()
        self.event.refresh_from_db()
        self.assertFalse(self.event.image)
        self.assertEqual(len(self.image_names()), 1)
        self.age_files()
        call_command("reconcile_event_images")
        self.assertEqual(self.image_names(), set())

    def test_failed_post_commit_delete_keeps_success_and_retries(self):
        first = self.upload("Anterior")
        old_name = first.image.name
        with patch.object(default_storage, "delete", side_effect=OSError("storage unavailable")):
            response = self.client.post(self.url, {"image": image_file(), "image_alt": "Actual"})
        self.assertEqual(response.status_code, 200)
        self.event.refresh_from_db()
        new_name = self.event.image.name
        self.assertEqual(response.json()["image"]["alt"], "Actual")
        self.assertTrue(default_storage.exists(old_name))
        self.assertTrue(default_storage.exists(new_name))
        self.assertTrue(PendingImageDeletion.objects.filter(name=old_name).exists())
        call_command("reconcile_event_images")
        self.assertFalse(default_storage.exists(old_name))
        self.assertTrue(default_storage.exists(new_name))
        self.assertFalse(PendingImageDeletion.objects.filter(name=old_name).exists())

        with patch.object(default_storage, "delete", side_effect=OSError("storage unavailable")):
            response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["image"])
        self.event.refresh_from_db()
        self.assertFalse(self.event.image)
        self.assertTrue(default_storage.exists(new_name))
        call_command("reconcile_event_images")
        self.assertFalse(default_storage.exists(new_name))
        self.assertFalse(PendingImageDeletion.objects.exists())
