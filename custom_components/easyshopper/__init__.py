"""The EASY Shopper integration."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EasyShopperAPI
from .const import (
    DOMAIN, CONF_DEVICE_ID, CONF_SECRET, CONF_STORE_GUID, CONF_USER_GUID
)
from .shortcuts import ShortcutManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.TODO, Platform.IMAGE]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up EASY Shopper from a config entry."""
    session = async_get_clientsession(hass)
    api = EasyShopperAPI(
        session,
        device_id=entry.data[CONF_DEVICE_ID],
        secret=entry.data[CONF_SECRET]
    )

    # Validate login and get initial tokens
    if not await api.login():
        _LOGGER.error("Failed to login to EASY Shopper")
        return False

    async def async_update_data():
        """Fetch data from API."""
        try:
            return await api.get_shopping_list()
        except Exception as err:
            raise UpdateFailed(f"Error communicating with API: {err}")

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="easyshopper_list",
        update_method=async_update_data,
        update_interval=timedelta(minutes=5),
    )

    await coordinator.async_config_entry_first_refresh()

    shortcut_manager = ShortcutManager(hass)
    await shortcut_manager.async_load()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
        "shortcuts": shortcut_manager,
        "store_guid": entry.data.get(CONF_STORE_GUID),
    }

    async def _get_active_entry():
        for data in hass.data.get(DOMAIN, {}).values():
            if isinstance(data, dict) and "api" in data:
                return data
        raise HomeAssistantError("Keine aktive EASY Shopper Integration gefunden.")

    async def handle_add_shortcut(call: ServiceCall) -> None:
        data = await _get_active_entry()
        await data["shortcuts"].async_add_or_update(
            name=call.data["name"],
            category=call.data.get("category", "Allgemein"),
            amount=call.data.get("amount", 1),
            barcode=call.data.get("barcode"),
            icon=call.data.get("icon"),
        )

    async def handle_remove_shortcut(call: ServiceCall) -> None:
        data = await _get_active_entry()
        if not await data["shortcuts"].async_remove(call.data["name"]):
            raise HomeAssistantError(f"Shortcut '{call.data['name']}' nicht gefunden.")

    async def handle_use_shortcut(call: ServiceCall) -> None:
        data = await _get_active_entry()
        mgr: ShortcutManager = data["shortcuts"]
        target_api: EasyShopperAPI = data["api"]
        coord: DataUpdateCoordinator = data["coordinator"]

        items = []
        if "name" in call.data and call.data["name"]:
            found = mgr.find_by_name(call.data["name"])
            if not found:
                raise HomeAssistantError(f"Shortcut '{call.data['name']}' nicht gefunden.")
            items = [found]
        elif "category" in call.data and call.data["category"]:
            items = mgr.get_by_category(call.data["category"])
            if not items:
                raise HomeAssistantError(f"Keine Shortcuts in Kategorie '{call.data['category']}'.")
        else:
            raise HomeAssistantError("Bitte 'name' oder 'category' angeben.")

        for item in items:
            add_amount = int(call.data.get("amount") or item.get("amount", 1))
            item_guid = None
            new_amount = add_amount
            name_lower = item["name"].strip().lower()
            for existing in (coord.data or []):
                ex_name = (existing.get("tag") or (existing.get("product") or {}).get("name") or "").strip().lower()
                if ex_name == name_lower:
                    item_guid = existing.get("shoppingListItemGuid")
                    new_amount = int(existing.get("amount") or 1) + add_amount
                    break

            ok = await target_api.add_item(
                item["name"],
                amount=new_amount,
                store_guid=data.get("store_guid"),
                item_guid=item_guid,
            )
            if not ok:
                raise HomeAssistantError(f"Konnte '{item['name']}' nicht zur EASY Shopper Liste hinzufügen.")
        await asyncio.sleep(0.4)
        await coord.async_refresh()

    async def handle_scan_barcode(call: ServiceCall) -> None:
        data = await _get_active_entry()
        mgr: ShortcutManager = data["shortcuts"]
        target_api: EasyShopperAPI = data["api"]
        coord: DataUpdateCoordinator = data["coordinator"]

        barcode = str(call.data["barcode"]).strip()
        amount = int(call.data.get("amount", 1))
        save_shortcut = bool(call.data.get("save_as_shortcut", True))
        category_override = call.data.get("category")

        # 1. Check saved shortcuts
        product = mgr.find_by_barcode(barcode)
        if not product:
            # 2. Check EDEKA database
            product = await target_api.lookup_barcode_edeka(barcode)
        if not product:
            # 3. Check public database (Open Food Facts)
            product = await target_api.lookup_barcode_public(barcode)
        if not product:
            raise HomeAssistantError(
                f"Produkt für Barcode '{barcode}' weder in Shortcuts, EDEKA noch Open Food Facts gefunden."
            )

        name = product["name"]
        category = category_override or product.get("category", "Allgemein")
        item_guid = None
        new_amount = amount
        name_lower = name.strip().lower()
        for existing in (coord.data or []):
            ex_name = (existing.get("tag") or (existing.get("product") or {}).get("name") or "").strip().lower()
            if ex_name == name_lower:
                item_guid = existing.get("shoppingListItemGuid")
                new_amount = int(existing.get("amount") or 1) + amount
                break

        ok = await target_api.add_item(
            name,
            amount=new_amount,
            store_guid=data.get("store_guid"),
            item_guid=item_guid,
        )
        if not ok:
            raise HomeAssistantError(f"Konnte '{name}' nicht zur EASY Shopper Liste hinzufügen.")

        if save_shortcut:
            await mgr.async_add_or_update(
                name=name,
                category=category,
                amount=amount,
                barcode=barcode,
            )
        await asyncio.sleep(0.4)
        await coord.async_refresh()

    if not hass.services.has_service(DOMAIN, "add_shortcut"):
        hass.services.async_register(DOMAIN, "add_shortcut", handle_add_shortcut)
        hass.services.async_register(DOMAIN, "remove_shortcut", handle_remove_shortcut)
        hass.services.async_register(DOMAIN, "use_shortcut", handle_use_shortcut)
        hass.services.async_register(DOMAIN, "scan_barcode", handle_scan_barcode)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
