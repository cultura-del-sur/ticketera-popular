"""Mercado Pago Checkout Pro Orders API adapter.

Only this module handles provider HTTP. Domain services pass a venue credential
and never log or return it to presentation code.
"""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from pricing.money import money_string



API_BASE = "https://api.mercadopago.com"
TRUSTED_CHECKOUT_HOSTS = ("mercadopago.com.ar", "mercadopago.com")


class ProviderError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__("Mercado Pago no pudo completar la operación.")


def trusted_checkout_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme == "https" and host is not None and port in (None, 443)
        and not parsed.username and not parsed.password
        and any(host == domain or host.endswith("." + domain) for domain in TRUSTED_CHECKOUT_HOSTS)
    )


def _request(*, method, path, token, body=None, idempotency_key=None, timeout=8):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if idempotency_key is not None:
        headers["X-Idempotency-Key"] = str(idempotency_key)
    request = Request(API_BASE + path, data=payload, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except HTTPError as error:
        raise ProviderError(f"provider_http_{error.code}") from None
    except (URLError, TimeoutError):
        raise ProviderError("provider_unavailable") from None
    except (ValueError, UnicodeDecodeError):
        raise ProviderError("provider_invalid_response") from None
    if not isinstance(result, dict):
        raise ProviderError("provider_invalid_response")
    return result


class MercadoPagoOrdersProvider:
    def get_order(self, *, access_token, provider_order_id):
        if not isinstance(provider_order_id, str) or not provider_order_id or not all(
            character.isalnum() or character in "-_" for character in provider_order_id
        ):
            raise ProviderError("provider_invalid_order_id")
        return _request(method="GET", path=f"/v1/orders/{provider_order_id}", token=access_token)

    def get_identity(self, *, access_token):
        result = _request(method="GET", path="/users/me", token=access_token)
        seller_id = result.get("id")
        if seller_id is None:
            raise ProviderError("provider_invalid_response")
        return str(seller_id)

    def create_checkout_order(self, *, access_token, idempotency_key, order_id,
                              amount, buyer_email, title, return_base_url):
        amount = money_string(amount)
        return_root = return_base_url.rstrip("/") + f"/orders/{order_id}"
        body = {
            "type": "online", "processing_mode": "manual",
            "total_amount": amount, "external_reference": str(order_id),
            "payer": {"email": buyer_email},
            "items": [{"title": title[:200], "quantity": 1, "unit_price": amount}],
            "config": {"online": {
                "success_url": return_root, "failure_url": return_root,
                "pending_url": return_root, "auto_return": "approved",
            }},
        }
        result = _request(
            method="POST", path="/v1/orders", token=access_token,
            idempotency_key=idempotency_key, body=body,
        )
        provider_order_id = result.get("id")
        checkout_url = result.get("checkout_url")
        seller_id = result.get("user_id")
        if not isinstance(provider_order_id, str) or not provider_order_id:
            raise ProviderError("provider_invalid_response")
        if not trusted_checkout_url(checkout_url):
            raise ProviderError("provider_invalid_redirect")
        return {"provider_order_id": provider_order_id,
                "checkout_url": checkout_url, "seller_id": str(seller_id) if seller_id is not None else None}
