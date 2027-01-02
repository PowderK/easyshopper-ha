import aiohttp
import asyncio
import json
import uuid
import base64
import logging
from datetime import datetime
from .const import BASE_URL, API_PATH, SUB_KEY, USER_AGENT, DEFAULT_STORE_GUID

_LOGGER = logging.getLogger(__name__)

class EasyShopperAPI:
    """Async wrapper for the EASY Shopper API."""

    def __init__(self, session: aiohttp.ClientSession, device_id: str = None, secret: str = None):
        self.session = session
        self.device_id = device_id
        self.secret = secret
        self.token = None
        self.user_guid = None
        self.store_guid = None

    def get_headers(self, auth=None):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-subscription-key": SUB_KEY,
            "User-Agent": USER_AGENT,
            "Accept-Language": "de-DE,de;q=0.9"
        }
        if auth:
            headers["Authorization"] = auth
        elif self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def signup(self) -> str:
        """Register a new virtual device and get a secret."""
        if not self.device_id:
            self.device_id = str(uuid.uuid4()).upper()
        
        url = f"{BASE_URL}{API_PATH}/v4/signup"
        payload = {"uniqueDeviceId": f"UUID-{self.device_id[:8]}", "storeGuid": DEFAULT_STORE_GUID}
        
        async with self.session.post(url, json=payload, headers=self.get_headers()) as r:
            if r.status == 200:
                data = await r.json()
                self.secret = data.get("secret")
                if data.get("deviceId"):
                    self.device_id = data.get("deviceId")
                return self.secret
            else:
                _LOGGER.error("Signup failed: %s", await r.text())
                return None

    async def login(self) -> bool:
        """Login to get a fresh Bearer token."""
        if not self.device_id or not self.secret:
            return False

        auth_str = f"{self.secret}:{self.device_id}"
        auth_b64 = base64.b64encode(auth_str.encode()).decode()
        
        url = f"{BASE_URL}{API_PATH}/v4/login"
        payload = {"uniqueDeviceId": f"UUID-{self.device_id[:8]}"}
        
        async with self.session.post(url, json=payload, headers=self.get_headers(f"Basic {auth_b64}")) as r:
            if r.status == 200:
                data = await r.json()
                self.token = data.get("authenticationToken")
                self.user_guid = data.get("userGuid")
                self.store_guid = data.get("storeGuid")
                return True
            return False

    async def accept_legal(self):
        """Accept T&C and Privacy policy."""
        if not self.token: return False
        
        headers = self.get_headers()
        
        # Terms
        async with self.session.get(f"{BASE_URL}{API_PATH}/v4/termsAndConditions", headers=headers) as r:
            if r.status == 200:
                legal_guid = (await r.json()).get("legalGuid")
                if legal_guid:
                    await self.session.put(f"{BASE_URL}{API_PATH}/v4/acceptTermsAndConditions", 
                                          json={"legalGuid": legal_guid}, headers=headers)

        # Privacy
        async with self.session.get(f"{BASE_URL}{API_PATH}/v4/dataPrivacy", headers=headers) as r:
            if r.status == 200:
                legal_guid = (await r.json()).get("legalGuid")
                if legal_guid:
                    await self.session.put(f"{BASE_URL}{API_PATH}/v4/acceptDataPrivacy", 
                                          json={"legalGuid": legal_guid}, headers=headers)
        return True

    async def get_nearest_stores(self, lat: float, lon: float, limit: int = 10):
        """Find nearby stores based on coordinates."""
        if not self.token:
            await self.login()
        url = f"{BASE_URL}{API_PATH}/v4/store/nearest"
        payload = {"lat": lat, "lon": lon}

        async with self.session.post(url, json=payload, headers=self.get_headers()) as r:
            if r.status == 200:
                stores = await r.json()
                return stores[:limit] if isinstance(stores, list) else []
            _LOGGER.error("get_nearest_stores failed (%s): %s", r.status, await r.text())
            return []

    async def get_shopping_list(self):
        """Fetch all items from the shopping list."""
        if not self.token: await self.login()
        
        url = f"{BASE_URL}{API_PATH}/v5/shoppingList/get/"
        async with self.session.get(url, headers=self.get_headers()) as r:
            if r.status == 401: # Token expired
                await self.login()
                async with self.session.get(url, headers=self.get_headers()) as r2:
                    return await r2.json() if r2.status == 200 else []
            return await r.json() if r.status == 200 else []

    async def add_item(
        self,
        product_name: str,
        amount: int = 1,
        store_guid: str = None,
        item_guid: str = None,
    ):
        """Add or update an item on the shopping list."""
        if not self.token:
            await self.login()
        target_store = store_guid or self.store_guid or DEFAULT_STORE_GUID

        url = f"{BASE_URL}{API_PATH}/v5/shoppingList/addOrUpdate/{target_store}"

        payload = {
            "amount": amount,
            "cgIcon": "diverse_nonfood",
            "cgLocalKey": "diverse_nonfood",
            "product": {
                "name": product_name,
                "cgIcon": "diverse_nonfood",
                "cgLocalKey": "diverse_nonfood"
            },
            "tag": product_name,
            "groupName": "diverse_nonfood"
        }
        if item_guid:
            payload["shoppingListItemGuid"] = item_guid

        async with self.session.post(url, json=payload, headers=self.get_headers()) as r:
            if r.status == 401:
                await self.login()
                async with self.session.post(url, json=payload, headers=self.get_headers()) as r2:
                    return r2.status == 200
            return r.status == 200

    async def lookup_barcode_edeka(self, barcode: str, store_guid: str = None) -> dict | None:
        """Look up a product by barcode/EAN in the EDEKA / Whiz-Cart API."""
        if not self.token:
            await self.login()
        target_store = store_guid or self.store_guid
        endpoints = [
            f"{BASE_URL}{API_PATH}/v1/stores/{target_store}/products?ean={barcode}",
            f"{BASE_URL}{API_PATH}/v1/products/ean/{barcode}",
        ]
        for url in endpoints:
            try:
                async with self.session.get(url, headers=self.get_headers(), timeout=10) as r:
                    if r.status == 200:
                        data = await r.json()
                        product = data[0] if isinstance(data, list) and data else data
                        if isinstance(product, dict) and product.get("name"):
                            return {
                                "name": product["name"],
                                "category": product.get("groupName") or product.get("cgLocalKey") or "Allgemein",
                                "source": "edeka",
                            }
            except Exception as err:
                _LOGGER.debug("EDEKA barcode lookup failed for %s: %s", url, err)
        return None

    async def lookup_barcode_public(self, barcode: str) -> dict | None:
        """Look up a product by barcode/EAN in Open Food Facts."""
        url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
        try:
            async with self.session.get(url, timeout=10) as r:
                if r.status == 200:
                    data = await r.json()
                    if data.get("status") == 1 and isinstance(data.get("product"), dict):
                        prod = data["product"]
                        name = prod.get("product_name_de") or prod.get("product_name") or prod.get("generic_name_de")
                        if name:
                            categories = prod.get("categories_tags") or []
                            cat = categories[0].split(":")[-1].replace("-", " ").title() if categories else "Allgemein"
                            return {
                                "name": name.strip(),
                                "category": cat,
                                "source": "openfoodfacts",
                            }
        except Exception as err:
            _LOGGER.debug("Open Food Facts lookup failed for %s: %s", barcode, err)
        return None

    async def delete_item(self, item_guid: str, store_guid: str = None):
        """Remove an item from the shopping list by setting amount to 0."""
        if not self.token:
            await self.login()
        target_store = store_guid or self.store_guid or DEFAULT_STORE_GUID

        url = f"{BASE_URL}{API_PATH}/v5/shoppingList/addOrUpdate/{target_store}"
        payload = {"shoppingListItemGuid": item_guid, "amount": 0}

        async with self.session.post(url, json=payload, headers=self.get_headers()) as r:
            if r.status == 401:
                await self.login()
                async with self.session.post(url, json=payload, headers=self.get_headers()) as r2:
                    return r2.status == 200
            return r.status == 200

    async def lookup_barcode_edeka(self, barcode: str, store_guid: str = None) -> dict | None:
        """Look up a product by barcode/EAN in the EDEKA / Whiz-Cart API."""
        if not self.token:
            await self.login()
        target_store = store_guid or self.store_guid
        endpoints = [
            f"{BASE_URL}{API_PATH}/v1/stores/{target_store}/products?ean={barcode}",
            f"{BASE_URL}{API_PATH}/v1/products/ean/{barcode}",
        ]
        for url in endpoints:
            try:
                async with self.session.get(url, headers=self.get_headers(), timeout=10) as r:
                    if r.status == 200:
                        data = await r.json()
                        product = data[0] if isinstance(data, list) and data else data
                        if isinstance(product, dict) and product.get("name"):
                            return {
                                "name": product["name"],
                                "category": product.get("groupName") or product.get("cgLocalKey") or "Allgemein",
                                "source": "edeka",
                            }
            except Exception as err:
                _LOGGER.debug("EDEKA barcode lookup failed for %s: %s", url, err)
        return None

    async def lookup_barcode_public(self, barcode: str) -> dict | None:
        """Look up a product by barcode/EAN in Open Food Facts."""
        url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
        try:
            async with self.session.get(url, timeout=10) as r:
                if r.status == 200:
                    data = await r.json()
                    if data.get("status") == 1 and isinstance(data.get("product"), dict):
                        prod = data["product"]
                        name = prod.get("product_name_de") or prod.get("product_name") or prod.get("generic_name_de")
                        if name:
                            categories = prod.get("categories_tags") or []
                            cat = categories[0].split(":")[-1].replace("-", " ").title() if categories else "Allgemein"
                            return {
                                "name": name.strip(),
                                "category": cat,
                                "source": "openfoodfacts",
                            }
        except Exception as err:
            _LOGGER.debug("Open Food Facts lookup failed for %s: %s", barcode, err)
        return None
