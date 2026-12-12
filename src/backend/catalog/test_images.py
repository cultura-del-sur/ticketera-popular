import io
import tempfile
import os
import struct
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageCms, PngImagePlugin
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.test import TransactionTestCase
from django.test.client import encode_multipart
from django.db import connection, transaction
from django.core.management import call_command
from django.core.management.base import CommandError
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


def uploaded_image(image, image_format, **options):
    output = io.BytesIO()
    image.save(output, format=image_format, **options)
    return SimpleUploadedFile(f"cartel.{image_format.lower()}", output.getvalue())


def non_srgb_rgb_profile():
    """Make a small RGB ICC profile with a linearized tone curve."""
    profile = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    tag_count = struct.unpack_from(">I", profile, 128)[0]
    curve_offsets = set()
    for index in range(tag_count):
        tag, offset, _ = struct.unpack_from(">4sII", profile, 132 + index * 12)
        if tag in {b"rTRC", b"gTRC", b"bTRC"}:
            curve_offsets.add(offset)
    if not curve_offsets:
        raise AssertionError("The generated RGB profile has no tone curve")
    for offset in curve_offsets:
        struct.pack_into(">I", profile, offset + 12, 1 << 16)
    return bytes(profile)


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

    def test_local_upload_public_read_and_missing_file_contract(self):
        uploaded = self.client.post(self.url, {"image": image_file(), "image_alt": "Cartel del concierto"})
        self.assertEqual(uploaded.status_code, 200, uploaded.content)
        self.client.logout()
        public = self.client.get(self.public_url)
        self.assertEqual(public.status_code, 200)
        public_image = public.json()["image"]
        self.assertEqual(public_image["alt"], "Cartel del concierto")
        self.assertEqual(public_image["version"], uploaded.json()["image"]["version"])
        self.assertEqual(public_image["url"], uploaded.json()["image"]["url"])
        with default_storage.open(public_image["version"], "rb") as stored:
            self.assertEqual(Image.open(stored).format, "PNG")
        default_storage.delete(public_image["version"])
        self.assertFalse(default_storage.exists(public_image["version"]))
        self.assertEqual(self.client.get(self.public_url).json()["image"]["url"], public_image["url"])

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

    def test_replacement_requires_and_saves_submitted_alt(self):
        self.assertEqual(self.client.post(self.url, {"image": image_file(), "image_alt": "Anterior"}).status_code, 200)
        old_path = self.stored_path()
        missing = self.client.post(self.url, {"image": image_file()})
        self.assertEqual(missing.status_code, 400)
        self.assertIn("image_alt", missing.json()["fields"])
        self.assertEqual(self.stored_path(), old_path)
        updated = self.client.post(self.url, {"image": image_file(), "image_alt": "Alt enviado al reemplazar"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["image"]["alt"], "Alt enviado al reemplazar")
        self.assertEqual(self.client.get(self.public_url).json()["image"]["alt"], "Alt enviado al reemplazar")

    def test_image_at_exact_one_megabyte_limit_is_accepted(self):
        image_bytes = image_file().read()
        uploaded = SimpleUploadedFile(
            "limit.png", image_bytes + b"\0" * (services.MAX_EVENT_IMAGE_BYTES - len(image_bytes)),
            content_type="image/png",
        )
        response = self.client.post(self.url, {"image": uploaded, "image_alt": "Cartel al límite"})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertLessEqual(self.stored_path().stat().st_size, services.MAX_EVENT_IMAGE_BYTES)
        self.assertEqual(self.event.image_alt, "Cartel al límite")

    def test_alt_can_be_corrected_without_reupload_and_requires_authorization(self):
        self.assertEqual(self.client.post(self.url, {"image": image_file(), "image_alt": "Anterior"}).status_code, 200)
        original = self.stored_path()
        version = self.event.image.name
        response = self.client.patch(self.url, encode_multipart("B", {"image_alt": "Descripción nueva", "image_version": version}), content_type="multipart/form-data; boundary=B")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.stored_path(), original)
        self.assertEqual(self.client.get(self.public_url).json()["image"]["alt"], "Descripción nueva")
        self.assertEqual(self.client.patch(self.url, encode_multipart("B", {"image_alt": " ", "image_version": version}), content_type="multipart/form-data; boundary=B").status_code, 400)
        self.assertEqual(self.stored_path(), original)
        self.assertEqual(self.client.post(self.url, {"image": image_file(), "image_alt": "Reemplazo"}).status_code, 200)
        stale = self.client.patch(self.url, encode_multipart("B", {"image_alt": "Obsoleta", "image_version": version}), content_type="multipart/form-data; boundary=B")
        self.assertEqual(stale.status_code, 400)
        self.assertIn("image_version", stale.json()["fields"])
        self.event.refresh_from_db()
        self.assertEqual(self.event.image_alt, "Reemplazo")
        self.login(self.other, self.other_venue)
        self.assertEqual(self.client.patch(self.url, encode_multipart("B", {"image_alt": "Intruso", "image_version": version}), content_type="multipart/form-data; boundary=B").status_code, 403)

    def test_transparency_animation_and_icc(self):
        for mode, transparent in (("RGB", (255, 0, 0)), ("L", 128)):
            with self.subTest(mode=mode):
                image = Image.new(mode, (4, 4), transparent)
                image.putpixel((1, 0), (0, 0, 255) if mode == "RGB" else 255)
                response = self.client.post(self.url, {"image": uploaded_image(image, "PNG", transparency=transparent), "image_alt": "Transparente"})
                self.assertEqual(response.status_code, 200, response.content)
                with Image.open(self.stored_path()) as saved:
                    self.assertEqual(saved.convert("RGBA").getpixel((0, 0))[3], 0)
                    self.assertEqual(saved.convert("RGBA").getpixel((1, 0))[3], 255)
        for image_format in ("PNG", "WEBP"):
            with self.subTest(animation=image_format):
                image = Image.new("RGB", (4, 4), "red")
                animated = uploaded_image(image, image_format, save_all=True, append_images=[Image.new("RGB", (4, 4), "blue")], duration=100, loop=0)
                previous = self.stored_path()
                response = self.client.post(self.url, {"image": animated, "image_alt": "Animada"})
                self.assertEqual(response.status_code, 400)
                self.assertIn("animadas", response.json()["fields"]["image"])
                self.assertEqual(self.stored_path(), previous)
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        source = uploaded_image(Image.new("RGB", (4, 4), "red"), "PNG", icc_profile=profile)
        with patch("catalog.services.ImageCms.profileToProfile", wraps=ImageCms.profileToProfile) as convert:
            response = self.client.post(self.url, {"image": source, "image_alt": "Con perfil"})
        self.assertEqual(response.status_code, 200, response.content)
        convert.assert_called_once()
        with Image.open(self.stored_path()) as saved:
            self.assertNotIn("icc_profile", saved.info)
            self.assertEqual(saved.convert("RGB").getpixel((0, 0)), (255, 0, 0))

        custom_profile = non_srgb_rgb_profile()
        source = uploaded_image(Image.new("RGB", (4, 4), (100, 130, 180)), "PNG", icc_profile=custom_profile)
        response = self.client.post(self.url, {"image": source, "image_alt": "Color convertido"})
        self.assertEqual(response.status_code, 200, response.content)
        with Image.open(self.stored_path()) as saved:
            self.assertNotIn("icc_profile", saved.info)
            pixel = saved.convert("RGB").getpixel((0, 0))
            self.assertTrue(all(abs(actual - expected) <= 2 for actual, expected in zip(pixel, (174, 193, 221))))

        palette = Image.new("P", (4, 4))
        palette.putpalette([255, 0, 0] + [0, 0, 0] * 255)
        response = self.client.post(self.url, {"image": uploaded_image(palette, "PNG", icc_profile=profile), "image_alt": "Paleta con perfil"})
        self.assertEqual(response.status_code, 200, response.content)
        with Image.open(self.stored_path()) as saved:
            self.assertEqual(saved.convert("RGB").getpixel((0, 0)), (255, 0, 0))
            self.assertNotIn("icc_profile", saved.info)

    def test_metadata_removed_from_all_formats(self):
        for image_format in ("JPEG", "PNG", "WEBP"):
            with self.subTest(image_format=image_format):
                options = {}
                if image_format == "PNG":
                    metadata = PngImagePlugin.PngInfo()
                    metadata.add_text("Author", "Private")
                    options["pnginfo"] = metadata
                else:
                    exif = Image.Exif()
                    exif[271] = "Private camera"
                    options["exif"] = exif
                response = self.client.post(self.url, {"image": uploaded_image(Image.new("RGB", (4, 4), "red"), image_format, **options), "image_alt": "Limpia"})
                self.assertEqual(response.status_code, 200, response.content)
                with Image.open(self.stored_path()) as saved:
                    self.assertFalse(saved.getexif())
                    self.assertNotIn("Author", saved.info)

    def test_dimensions_and_metadata_are_checked_and_stripped(self):
        output = io.BytesIO()
        Image.new("RGB", (4097, 1), "red").save(output, format="PNG")
        response = self.client.post(self.url, {"image": SimpleUploadedFile("wide.png", output.getvalue()), "image_alt": "Ancha"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("4096", response.json()["fields"]["image"])
        output = io.BytesIO()
        exif = Image.Exif()
        exif[271] = "Private camera"
        Image.new("RGB", (4, 4), "red").save(output, format="JPEG", exif=exif)
        response = self.client.post(self.url, {"image": SimpleUploadedFile("exif.jpg", output.getvalue()), "image_alt": "Sin datos"})
        self.assertEqual(response.status_code, 200, response.content)
        with Image.open(self.stored_path()) as saved:
            self.assertFalse(saved.getexif())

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

    def test_reconciliation_preserves_referenced_old_and_recent_orphans(self):
        current = self.upload()
        current_name = current.image.name
        orphan_name = "events/orphan.png"
        default_storage.save(orphan_name, image_file())
        self.age_files()
        os.utime(Path(settings.MEDIA_ROOT) / orphan_name, None)
        call_command("reconcile_event_images")
        self.assertTrue(default_storage.exists(current_name))
        self.assertTrue(default_storage.exists(orphan_name))

    def test_reconciliation_failure_returns_nonzero_and_keeps_pending(self):
        pending = PendingImageDeletion.objects.create(name="events/missing.png")
        with patch.object(default_storage, "delete", side_effect=OSError("storage unavailable")):
            with self.assertRaises(CommandError):
                call_command("reconcile_event_images")
        self.assertTrue(PendingImageDeletion.objects.filter(pk=pending.pk).exists())

    def test_failed_pending_delete_is_not_retried_as_orphan_in_same_run(self):
        name = "events/pending.png"
        default_storage.save(name, image_file())
        pending = PendingImageDeletion.objects.create(name=name)
        self.age_files()
        original_delete = default_storage.delete
        attempts = 0

        def fail_once(path):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise OSError("temporary storage failure")
            return original_delete(path)

        with patch.object(default_storage, "delete", side_effect=fail_once):
            with self.assertRaises(CommandError):
                call_command("reconcile_event_images")
        self.assertEqual(attempts, 1)
        self.assertTrue(default_storage.exists(name))
        self.assertTrue(PendingImageDeletion.objects.filter(pk=pending.pk).exists())
        call_command("reconcile_event_images")
        self.assertFalse(default_storage.exists(name))
        self.assertFalse(PendingImageDeletion.objects.filter(pk=pending.pk).exists())

    def test_orphan_delete_failure_returns_nonzero_for_retry(self):
        orphan_name = "events/orphan.png"
        default_storage.save(orphan_name, image_file())
        self.age_files()
        with patch.object(default_storage, "delete", side_effect=OSError("storage unavailable")):
            with self.assertRaises(CommandError):
                call_command("reconcile_event_images")
        self.assertTrue(default_storage.exists(orphan_name))

    def test_reconciliation_continues_after_one_orphan_fails(self):
        for name in ("events/a.png", "events/b.png"):
            default_storage.save(name, image_file())
        self.age_files()
        original_delete = default_storage.delete

        def delete(name):
            if name == "events/a.png":
                raise OSError("storage unavailable")
            return original_delete(name)

        with patch.object(default_storage, "delete", side_effect=delete):
            with self.assertRaises(CommandError):
                call_command("reconcile_event_images")
        self.assertTrue(default_storage.exists("events/a.png"))
        self.assertFalse(default_storage.exists("events/b.png"))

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
