from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from . import services, slugs
from .models import Venue


class SlugRuleTests(SimpleTestCase):
    def test_accepts_dns_labels(self):
        for value in ("el-taller", "a", "sala2", "x" * 63):
            slugs.validate_slug(value)

    def test_rejects_values_that_are_not_dns_labels_or_are_reserved(self):
        for value in ("", "El-Taller", "-taller", "taller-", "el--taller", "el_taller", "peña", "x" * 64,
                      "el.taller", "www", "api", "admin", "app"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                slugs.validate_slug(value)

    def test_derives_valid_slugs_from_names(self):
        taken = {"el-taller"}.__contains__
        self.assertEqual(slugs.unique_slug("El Taller", taken=taken), "el-taller-2")
        self.assertEqual(slugs.unique_slug("Peña  La Grieta (demo)", taken=lambda _: False), "pena-la-grieta-demo")
        self.assertEqual(slugs.unique_slug("WWW", taken=lambda _: False), "espacio-www")
        self.assertEqual(slugs.unique_slug("¡¡!!", taken=lambda _: False), "espacio")
        long = slugs.unique_slug("x" * 80, taken={"x" * 63}.__contains__)
        self.assertEqual(len(long), 63)
        for value in (long, slugs.unique_slug("Ñandú — sala", taken=lambda _: False)):
            slugs.validate_slug(value)


class VenueSlugTests(TestCase):
    def setUp(self):
        self.platform = get_user_model().objects.create_superuser("platform", "p@example.com", "pass123strong")

    def test_new_venues_get_unique_slugs(self):
        first = Venue.objects.create(name="El Taller")
        second = Venue.objects.create(name="El Taller")
        self.assertEqual((first.slug, second.slug), ("el-taller", "el-taller-2"))
        first.name = "Otro nombre"
        first.save()
        self.assertEqual(first.slug, "el-taller")

    def test_service_validates_requested_slug(self):
        Venue.objects.create(name="La Grieta")
        venue = services.save_venue(actor=self.platform, name="El Taller", timezone_name="UTC", slug="taller")
        self.assertEqual(venue.slug, "taller")
        with self.assertRaises(ValueError):
            services.save_venue(actor=self.platform, name="X", timezone_name="UTC", slug="la-grieta")
        with self.assertRaises(ValidationError):
            services.save_venue(actor=self.platform, name="X", timezone_name="UTC", slug="www")

    def test_admin_saves_and_rejects_slugs(self):
        self.client.force_login(self.platform)
        add_url = reverse("admin:access_venue_add")
        data = {"name": "El Taller", "slug": "el-taller", "timezone": "America/Argentina/Buenos_Aires", "_save": "Save"}
        self.assertEqual(self.client.post(add_url, data).status_code, 302)
        self.assertEqual(Venue.objects.get(name="El Taller").slug, "el-taller")
        for bad in ("el-taller", "api", "Mi Sala"):
            response = self.client.post(add_url, {**data, "name": "Otra", "slug": bad})
            self.assertEqual(response.status_code, 200, bad)
        self.assertFalse(Venue.objects.filter(name="Otra").exists())
