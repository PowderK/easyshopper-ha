<div align="center">
  <img src="assets/logo.png" alt="EASY Shopper Logo" width="140" />
  <h1>EASY Shopper für Home Assistant</h1>
  <p><strong>Verwalte deine EASY Shopper Einkaufsliste nahtlos direkt in Home Assistant.</strong></p>

  <p>
    <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge" alt="HACS" /></a>
    <a href="https://github.com/PowderK/easyshopper-ha/releases"><img src="https://img.shields.io/github/v/release/PowderK/easyshopper-ha?style=for-the-badge" alt="GitHub Release" /></a>
    <a href="https://github.com/sponsors/PowderK"><img src="https://img.shields.io/badge/GitHub%20Sponsors-Support-EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white" alt="GitHub Sponsors" /></a>
  </p>

  <p>
    <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=PowderK&repository=easyshopper-ha&category=integration" target="_blank">
      <img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Home Assistant Community Store." />
    </a>
  </p>
</div>

---

## 📖 Über die Integration

Die **EASY Shopper Home Assistant Integration** verbindet dein Smart Home direkt mit der EASY Shopper Cloud (bekannt aus teilnehmenden EDEKA-Märkten). Egal ob über Sprachassistenten, Dashboards oder Automationen – füge Artikel bequem zu Hause zur Einkaufsliste hinzu und hake sie beim Einkaufen im Markt automatisch ab.

Durch die integrierte **To-Do-Listen-Entität** lässt sich die Einkaufsliste nativ in Home Assistant Dashboards einbinden, mit Alexa/Google Assistant/Assist verknüpfen und in Automationen verwenden.

---

## ✨ Funktionen

- 🔄 **Automatische Cloud-Synchronisation**: Hält deine Home Assistant To-Do-Liste regelmäßig mit der EASY Shopper Cloud synchron.
- 📝 **Native To-Do-Liste**: Füge neue Artikel hinzu, bearbeite sie oder hake erledigte Einkäufe direkt im Dashboard ab.
- 🗑️ **Automatisches Löschen**: Sobald ein Artikel in Home Assistant als *erledigt* markiert wird, wird er automatisch aus der EASY Shopper Liste entfernt.
- 📱 **Pairing per QR-Code**: Stellt eine Bild-Entität (`image`) mit einem QR-Code bereit, um dein Smartphone in Sekunden mit dem Home Assistant Account zu koppeln.
- 📍 **Einfaches Setup per Postleitzahl**: Wähle deinen bevorzugten Markt bequem während der Einrichtung anhand deiner Postleitzahl aus.

---

## 🚀 Installation

### Option 1: Ein-Klick-Installation über My Home Assistant (Empfohlen)
Klicke einfach auf den Button, um das Repository direkt in deinem HACS hinzuzufügen:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=PowderK&repository=easyshopper-ha&category=integration)

1. Klicke auf **Repository hinzufügen** / **Download**.
2. Starte Home Assistant neu.

### Option 2: Manuell über HACS
1. Öffne **HACS** in Home Assistant.
2. Klicke oben rechts auf das **Drei-Punkte-Menü (⋮)** → **Benutzerdefinierte Repositories**.
3. Füge die URL `https://github.com/PowderK/easyshopper-ha` hinzu und wähle als Kategorie **Integration**.
4. Suche in HACS nach **EASY Shopper** und lade die Integration herunter.
5. Starte Home Assistant neu.

### Option 3: Manuelle Installation
1. Lade das neueste Release herunter und entpacke es.
2. Kopiere den Ordner `custom_components/easyshopper` in dein `custom_components`-Verzeichnis von Home Assistant.
3. Starte Home Assistant neu.

---

## ⚙️ Einrichtung & Pairing

1. Gehe in Home Assistant zu **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
2. Suche nach **EASY Shopper** und wähle die Integration aus.
3. Gib deine **Postleitzahl** ein und wähle deinen gewünschten Markt aus der Liste.
4. Nach der Einrichtung stehen dir folgende Entitäten zur Verfügung:
   - `todo.easy_shopper_...` – Deine Einkaufsliste.
   - `image.easy_shopper_...` – Der **Pairing-QR-Code**, den du mit der EASY Shopper App auf deinem Smartphone scannen kannst, um beide Listen zu verknüpfen.

---

## 💖 Unterstützung

Wenn dir diese Integration im Alltag hilft und du die Weiterentwicklung unterstützen möchtest, freue ich mich sehr über ein Sponsoring auf GitHub!

<a href="https://github.com/sponsors/PowderK" target="_blank">
  <img src="https://img.shields.io/badge/Sponsor%20me%20on%20GitHub-EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white" alt="GitHub Sponsors" height="35" />
</a>

---

## ⚖️ Rechtliche Hinweise

Dieses Projekt ist ein unabhängiges Open-Source-Projekt und steht in keiner offiziellen Verbindung zur EDEKA-Gruppe oder Whiz-Cart. Die Nutzung erfolgt auf eigene Gefahr.
