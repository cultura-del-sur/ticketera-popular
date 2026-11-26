"""Run the durable buyer-confirmation outbox worker."""

import time

from django.core.management.base import BaseCommand, CommandError

from payments.delivery import deliver_once, mail_ready


class Command(BaseCommand):
    help = "Send due buyer confirmations from the notification outbox."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Drain due rows, then exit.")
        parser.add_argument("--idle-seconds", type=float, default=5.0)

    def handle(self, *args, **options):
        if not mail_ready():
            raise CommandError("El transporte de correo no está configurado o habilitado.")
        if options["idle_seconds"] <= 0:
            raise CommandError("--idle-seconds debe ser positivo.")
        sent_or_attempted = 0
        while True:
            if deliver_once():
                sent_or_attempted += 1
                continue
            if options["once"]:
                break
            time.sleep(options["idle_seconds"])
        if options["once"]:
            self.stdout.write(f"Avisos procesados: {sent_or_attempted}")
