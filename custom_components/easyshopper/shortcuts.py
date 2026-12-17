"""Shortcut storage manager for EASY Shopper."""
from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

STORAGE_KEY = "easyshopper_shortcuts"
STORAGE_VERSION = 1


class ShortcutManager:
    """Manage categorized grocery shortcuts and barcode mappings."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._shortcuts: list[dict[str, Any]] = []

    async def async_load(self) -> None:
        """Load shortcuts from storage."""
        data = await self._store.async_load()
        if isinstance(data, dict) and isinstance(data.get("shortcuts"), list):
            self._shortcuts = data["shortcuts"]
        else:
            self._shortcuts = [
                {"name": "Milch", "category": "Milchprodukte", "amount": 1, "barcode": None, "icon": "mdi:cup"},
                {"name": "Brot", "category": "Backwaren", "amount": 1, "barcode": None, "icon": "mdi:baguette"},
                {"name": "Äpfel", "category": "Obst & Gemüse", "amount": 1, "barcode": None, "icon": "mdi:food-apple"},
            ]
            await self._async_save()

    async def _async_save(self) -> None:
        """Persist shortcuts to storage."""
        await self._store.async_save({"shortcuts": self._shortcuts})

    def get_all(self) -> list[dict[str, Any]]:
        """Return all saved shortcuts."""
        return list(self._shortcuts)

    def get_by_category(self, category: str) -> list[dict[str, Any]]:
        """Return all shortcuts in a given category (case-insensitive)."""
        cat_lower = category.strip().lower()
        return [s for s in self._shortcuts if s.get("category", "").lower() == cat_lower]

    def find_by_name(self, name: str) -> dict[str, Any] | None:
        """Find a shortcut by name (case-insensitive)."""
        name_lower = name.strip().lower()
        for s in self._shortcuts:
            if s.get("name", "").lower() == name_lower:
                return s
        return None

    def find_by_barcode(self, barcode: str) -> dict[str, Any] | None:
        """Find a shortcut by barcode."""
        code = barcode.strip()
        for s in self._shortcuts:
            if s.get("barcode") == code:
                return s
        return None

    async def async_add_or_update(
        self,
        name: str,
        category: str = "Allgemein",
        amount: int = 1,
        barcode: str | None = None,
        icon: str | None = None,
    ) -> dict[str, Any]:
        """Add or update a shortcut."""
        existing = self.find_by_name(name) or (self.find_by_barcode(barcode) if barcode else None)
        entry = {
            "name": name.strip(),
            "category": category.strip() or "Allgemein",
            "amount": max(1, int(amount)),
            "barcode": barcode.strip() if barcode else (existing.get("barcode") if existing else None),
            "icon": icon.strip() if icon else (existing.get("icon") if existing else "mdi:cart-plus"),
        }
        if existing:
            self._shortcuts[self._shortcuts.index(existing)] = entry
        else:
            self._shortcuts.append(entry)
        await self._async_save()
        return entry

    async def async_remove(self, name: str) -> bool:
        """Remove a shortcut by name."""
        existing = self.find_by_name(name)
        if not existing:
            return False
        self._shortcuts.remove(existing)
        await self._async_save()
        return True
