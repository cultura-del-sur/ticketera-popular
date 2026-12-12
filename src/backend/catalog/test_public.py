import uuid
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from access.models import Venue

from .models import Event, EventArtist, Performance
from .public import next_performance, offer_availability, venue_offers


class PublicOfferTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        self.event = self.make_event("Primera obra", venue=self.venue)
        EventArtist.objects.create(event=self.event, name="Lula", email="private@example.com", position=0)
        self.event.image = "events/fixture.jpg"
        self.event.image_alt = "Afiche"
        self.event.save(update_fields=["image", "image_alt"])
        self.performance = self.make_performance(self.event, self.now + timedelta(days=2))
        self.venue_url = f"/api/v1/public/venues/{self.venue.slug}/"
        self.detail_url = f"/api/v1/public/venues/{self.venue.slug}/events/{self.event.id}/"

    def make_event(self, title, *, venue=None, published=True):
        return Event.objects.create(
            venue=venue or self.venue, title=title, description=f"Descripción {title}",
            service_charge="1000.00",
            status="public" if published else "draft",
            publication_at=self.now - timedelta(days=1) if published else None,
        )

    def make_performance(self, event, starts_at, *, published=True):
        return Performance.objects.create(
            event=event, starts_at=starts_at, capacity=100, base_price="10000.00",
            status="public" if published else "draft",
            publication_at=self.now - timedelta(days=1) if published else None,
        )

    def test_public_grid_filters_private_records_and_orders_upcoming_offers(self):
        later = self.make_event("Segunda obra")
        self.make_performance(later, self.now + timedelta(days=8))
        no_upcoming = self.make_event("Sin función visible")
        private_event = self.make_event("Borrador secreto", published=False)
        hidden_performance = self.make_performance(self.event, self.now + timedelta(days=1), published=False)

        response = self.client.get(self.venue_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        payload = response.json()
        self.assertEqual(payload["venue"], {
            "id": str(self.venue.id), "slug": "el-taller", "name": "El Taller", "timezone": self.venue.timezone,
        })
        self.assertEqual([item["id"] for item in payload["events"]], [
            str(self.event.id), str(later.id), str(no_upcoming.id),
        ])
        self.assertEqual([item["id"] for item in payload["events"][0]["performances"]], [str(self.performance.id)])
        self.assertNotIn(str(private_event.id), str(payload))
        self.assertNotIn(str(hidden_performance.id), str(payload))
        self.assertNotIn("private@example.com", str(payload))
        self.assertEqual(payload["events"][0]["image"]["alt"], "Afiche")
        self.assertEqual(payload["events"][0]["service_charge"], "1000.00")
        self.assertEqual(payload["events"][0]["performances"][0]["availability"]["price"], "10000.00")
        self.assertEqual(self.client.get(f"{self.venue_url}events/").json(), payload["events"])

    def test_private_direct_link_matches_unknown_and_other_venue(self):
        private = self.make_event("Borrador", published=False)
        unknown_url = f"{self.venue_url}events/{uuid.uuid4()}/"
        private_url = f"{self.venue_url}events/{private.id}/"
        other_venue_url = f"/api/v1/public/venues/{self.other_venue.slug}/events/{self.event.id}/"
        answers = [self.client.get(path) for path in (unknown_url, private_url, other_venue_url)]
        self.assertTrue(all(answer.status_code == 404 for answer in answers))
        self.assertEqual(answers[0].json(), answers[1].json())
        self.assertEqual(answers[1].json(), answers[2].json())
        self.assertEqual(self.client.get(f"/api/v1/public/venues/{uuid.uuid4()}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/public/venues/{self.other_venue.id}/").json()["events"], [])

    def test_venue_is_addressed_by_slug_and_uuid_resolves_to_the_same_slug(self):
        self.assertEqual(self.venue.slug, "el-taller")
        by_slug = self.client.get(self.venue_url).json()
        by_uuid = self.client.get(f"/api/v1/public/venues/{self.venue.id}/").json()
        self.assertEqual(by_slug["venue"]["slug"], "el-taller")
        self.assertEqual(by_uuid, by_slug)
        self.assertEqual(self.client.get(self.detail_url).json()["venue_slug"], "el-taller")
        legacy_detail = self.client.get(f"/api/v1/public/venues/{self.venue.id}/events/{self.event.id}/")
        self.assertEqual(legacy_detail.json()["venue_slug"], "el-taller")
        for missing in ("no-existe", "El-Taller", "el-taller-x"):
            self.assertEqual(self.client.get(f"/api/v1/public/venues/{missing}/").status_code, 404)

    def test_detail_and_individual_availability_share_price_without_a_scheduled_opening(self):
        detail = self.client.get(self.detail_url).json()
        offer = detail["performances"][0]
        self.assertEqual(offer["availability"]["state"], "available")
        self.assertEqual(offer["availability"]["price"], "10000.00")
        self.assertEqual(offer["venue_timezone"], self.venue.timezone)
        availability_url = f"/api/v1/public/performances/{self.performance.id}/availability/"
        self.assertEqual(self.client.get(availability_url).json(), offer["availability"])
        self.assertIsNone(offer["availability"]["next_opens_at"])
        self.assertEqual(offer["availability"]["available_quantity"], 100)

    def test_closed_and_not_yet_open_offer_states(self):
        upcoming = self.make_event("Futura")
        upcoming_performance = self.make_performance(upcoming, self.now + timedelta(days=4))
        upcoming_performance.sales_open_at = self.now + timedelta(days=1)
        upcoming_performance.save(update_fields=["sales_open_at"])
        self.assertEqual(offer_availability(
            performance=upcoming_performance, now=upcoming_performance.sales_open_at,
        )["state"], "available")
        not_yet = self.client.get(f"{self.venue_url}events/{upcoming.id}/").json()["performances"][0]["availability"]
        self.assertEqual(not_yet["state"], "not_yet_open")
        self.assertIsNone(not_yet["price"])
        self.assertIsNotNone(not_yet["next_opens_at_local"])

        past = self.make_event("Pasada")
        past_performance = self.make_performance(past, self.now - timedelta(minutes=1))
        closed = self.client.get(f"{self.venue_url}events/{past.id}/").json()["performances"][0]["availability"]
        self.assertEqual(closed["state"], "closed")
        self.assertIsNone(closed["price"])
        self.assertIsNone(closed["next_opens_at"])

        _, offers = venue_offers(venue_ref=self.venue.slug, now=self.now)
        self.assertEqual(offers[-1][0].id, past.id)
        self.assertEqual(offer_availability(performance=past_performance, now=self.now)["state"], "closed")

    def test_next_performance_skips_performances_that_already_started(self):
        past = self.make_performance(self.event, self.now - timedelta(days=3))
        only_past = self.make_event("Solo pasadas")
        self.make_performance(only_past, self.now - timedelta(days=1))

        payload = self.client.get(self.venue_url).json()
        events = {item["id"]: item for item in payload["events"]}
        mixed = events[str(self.event.id)]
        self.assertEqual([item["id"] for item in mixed["performances"]], [str(past.id), str(self.performance.id)])
        self.assertEqual(mixed["performances"][0]["availability"]["state"], "closed")
        self.assertEqual(mixed["next_performance_id"], str(self.performance.id))
        self.assertEqual(mixed["upcoming_performance_count"], 1)
        self.assertIsNone(events[str(only_past.id)]["next_performance_id"])
        self.assertEqual(payload["events"][-1]["id"], str(only_past.id))
        detail = self.client.get(self.detail_url).json()
        self.assertEqual(detail["next_performance_id"], str(self.performance.id))
        self.assertEqual(detail["upcoming_performance_count"], 1)

    def test_next_performance_id_is_one_of_the_listed_performances(self):
        self.make_performance(self.event, self.now - timedelta(days=3))
        self.make_performance(self.event, self.now + timedelta(days=9))
        later = self.make_event("Más tarde")
        self.make_performance(later, self.now + timedelta(days=5))
        without_performances = self.make_event("Sin funciones")

        events = self.client.get(f"{self.venue_url}events/").json()
        for event in events:
            ids = [item["id"] for item in event["performances"]]
            if event["next_performance_id"] is not None:
                self.assertIn(event["next_performance_id"], ids)
        empty = next(item for item in events if item["id"] == str(without_performances.id))
        self.assertEqual(empty["performances"], [])
        self.assertIsNone(empty["next_performance_id"])
        self.assertEqual(empty["upcoming_performance_count"], 0)
        self.assertEqual(events[-1]["id"], str(without_performances.id))
        self.assertEqual({item["id"]: item["upcoming_performance_count"] for item in events}[str(self.event.id)], 2)

    def test_each_performance_says_whether_it_is_upcoming(self):
        past = self.make_performance(self.event, self.now - timedelta(days=3))
        starting = self.make_performance(self.event, self.now)

        detail = self.client.get(self.detail_url).json()
        upcoming = {item["id"]: item["upcoming"] for item in detail["performances"]}
        self.assertEqual(upcoming, {str(past.id): False, str(starting.id): False, str(self.performance.id): True})
        self.assertEqual(sum(upcoming.values()), detail["upcoming_performance_count"])
        listed = self.client.get(f"{self.venue_url}events/").json()
        row = next(item for item in listed if item["id"] == str(self.event.id))
        self.assertEqual({item["id"]: item["upcoming"] for item in row["performances"]}, upcoming)

    def test_performance_starting_now_is_not_next(self):
        starting = self.make_performance(self.event, self.now)
        self.assertEqual(offer_availability(performance=starting, now=self.now)["state"], "closed")
        self.assertEqual(next_performance([starting, self.performance], now=self.now), self.performance)
        self.assertIsNone(next_performance([starting], now=self.now))
