# LX-Hub — Audyt techniczny i Roadmapa

> Projekt **LX-Hub** (rozwijany przez **ATOM / Atom-66**, [atomicmc.pl](https://atomicmc.pl), repozytorium [github.com/Atom-66/LX-Hub](https://github.com/Atom-66/LX-Hub), licencja GPL-3.0-or-later).

---

## 1. Wyniki audytu (stan wyjściowy v0.7.0)

### 1.1 Architektura i komunikacja ze sprzętem
- **Technologia**: Python 3.11+ + PySide6 (Qt 6) + NumPy, bezpośrednia komunikacja HID++ 2.0/4.2 przez Linux `/dev/hidraw*` (`g502hub/hidpp.py`, `g502hub/device.py`).
- **Wykryty krytyczny błąd — brak wykrywania Logitech G502 X (przewodowej)**:
  - Fizyczna diagnostyka na docelowym systemie (`lsusb`, `udevadm`, `hidpp_probe.py --onboard`) potwierdziła podłączoną mysz **Logitech G502 X** o identyfikatorze USB **`046d:c099`** na interfejsach `/dev/hidraw5` (if00, mysz HID) oraz `/dev/hidraw6` (if01, kanał HID++ 4.2, firmware `U1 60.00.B0009`).
  - Przyczyna główna #1: W `device.py` (`ALL_MODELS`) zdefiniowano jedynie `G502 HERO` (`0xC08B`), `G502 Proteus Spectrum` (`0xC332`) oraz bezprzewodową `G502 X LIGHTSPEED` (`0xC098` / `0x409F`). Przewodowy wariant **G502 X (`0xC099`)** oraz **G502 X PLUS (`0xC095` / `0x4099`)** i **G502 LIGHTSPEED (`0xC08D` / `0x407F`)** nie istniały w bazie urządzeń ani w regułach udev.
  - Przyczyna główna #2: Przewodowa G502 X zgłasza **OnboardProfiles format 4** (`01 04 01 05 02 0b 10 00 ff 0a 01`), 16 sektorów po **255 B**, 5 profili (+2 ROM), 11 przycisków o układzie slotów `(0, 1, 2, 3, 5, 4, 10, 9, 8, 7, 6)`, brak RGB (`0x8070` nieobecne) i brak baterii (`0x1004` nieobecne). Zrzut rzeczywistego sektora aktywnego (`0x0002`) i fabrycznego (`0x0101`) potwierdził zgodność układu bajtów oraz CRC-16/CCITT-FALSE z formatami 2/3.
  - Ograniczenie wielourządzeniowe: `find_mouse()` zwracało wyłącznie pierwsze napotkane urządzenie — brak listy wszystkich wykrytych myszy i przełącznika w UI.
  - Ograniczenie detekcji błędów: brak rozróżnienia przyczyn niewykrycia (brak urządzenia vs nieobsługiwany PID Logitech vs brak uprawnień na konkretnym `/dev/hidraw*` vs uśpienie bezprzewodowe vs konflikt z `ratbagd`/`solaar`).
  - Brak obsługi zaawansowanego RGB `0x8071` (np. G502 X PLUS) — wymaga uczciwego raportowania możliwości urządzenia bez udawania obsługi.

### 1.2 Rebranding i identyfikacja projektu
- Cały projekt nadal używa poprzedniej nazwy `G502 Hub` / `g502-hub` oraz starych linków repozytorium i domeny.
- Katalogi danych i konfiguracji (`~/.config/g502-hub`, `~/.local/share/g502-hub`), reguły udev (`70-g502-hub.rules`), plik `.desktop` (`g502-hub.desktop`), brak metadanych AppStream (`pl.atomicmc.lxhub.metainfo.xml`), nazwa gniazda instancji (`g502-hub-<uid>`), autostart, PKGBUILD, `install.sh`, szablony zgłoszeń GitHub i CI wymagają pełnego dostosowania do marki **LX-Hub** (`Atom-66`, `atomicmc.pl`, App ID `pl.atomicmc.lxhub`).
- Wymagana automatyczna migracja ustawień z `~/.config/g502-hub` do `~/.config/lx-hub` oraz danych/kopii zapasowych z `~/.local/share/g502-hub` do `~/.local/share/lx-hub`.

### 1.3 Responsywność i układ interfejsu (UI/UX)
Audyt `app.py`, `theme.py`, `widgets.py`, `mouse_view.py`, `tour.py` oraz wszystkich 8 stron wykazał poważne błędy układu:
- **Sztywne minimalne wymiary okna**: `setMinimumSize(980, 640)` — aplikacja nie mieści się w `800×600` ani przy skalowaniu HiDPI 150%/200% na ekranach 1080p/1366×768.
- **Sztywna szerokość panelu bocznego**: `side.setFixedWidth(410)` + `rail.setFixedWidth(92)` = 502 px na stałe; na małych oknach dusi podgląd myszy (`MouseView.setMinimumSize(300, 400)`), na 2K/4K zostawia ogromną pustą przestrzeń, a panelu nie da się zwinąć ani zmienić jego szerokości.
- **Przepełnienie górnego paska**: `TopBar` ma sztywne `setFixedHeight(64)` i `profile_box.setMinimumWidth(280)`, przez co na 800 px szerokości etykiety DPI/baterii/statusu ucinają się lub wypychają okno.
- **Sztywne komponenty wewnętrzne**:
  - `ColorPicker`: koło barw `setFixedSize(220, 220)`, pola R/G/B/Hex w jednym niezwijanym wierszu (`minWidth ~338 px`), rzędy próbek kolorów bez zawijania.
  - `SlotCard` na stronie Profili: sztywna siatka 2-kolumnowa (`i // 2, i % 2`) — na węższych oknach karty wychodzą poza widok, na szerokich (2560/3840) marnują miejsce.
  - `Segmented` i wiersze przycisków: nie zawijają się ani nie zwężają przy długich tłumaczeniach (np. polskim, niemieckim).
  - `Tour`: sztywna szerokość karty `CARD_WIDTH = 360` może wychodzić poza wąskie okna.
  - `AboutPage`: sztywny wiersz przycisków linków i duże marginesy `48 px` ucinają zawartość na `800×600`.
- **Brak spójnej identyfikacji wizualnej LX-Hub** (własna paleta akcentów i typografia, zachowanie czytelności HiDPI i Wayland/X11).

### 1.4 Wydajność i zasoby
- **Ciągłe odpytywanie co 250 ms (`POLL_MS = 250`)**: wykonuje 2 synchroniczne żądania HID++ 4 razy na sekundę nawet w tle/trayu, zamiast adaptacyjnego odpytywania i reakcji na zdarzenia HID++ oraz zdarzenia hotplug `/dev/hidraw*`.
- **Powtarzalny odczyt dysku w `settings.load()`**: każde wywołanie czyta i parsuje JSON z dysku bez pamięci podręcznej (mtime cache).
- **Brak natychmiastowego wykrywania hotplug**: ponowne wykrywanie po odłączeniu/podłączeniu oparte wyłącznie na timerze 2 s zamiast obserwacji zdarzeń jądra/udev (`QFileSystemWatcher` / `udev`).

### 1.5 System diagnostyczny
- Obecna sekcja „Ten komputer” na stronie O aplikacji wyświetla jedynie 4 podstawowe linie (wersja, Python/Qt, kernel, desktop) i prostą informację o podłączonej myszy.
- Brakuje pełnej diagnostyki sprzętowej: listy wszystkich urządzeń Logitech USB/HID/hidraw, VID/PID, interfejsów HID, uprawnień dostępu, wersji protokołu HID++, obsługiwanych funkcji (feature table), wykrytych konfliktów (`ratbagd`, `piper`, `solaar`), logu ostatnich błędów komunikacji oraz anonimizowanego raportu gotowego do skopiowania.

---

## 2. Priorytety i zadania do wykonania

### P0 — Krytyczne (sprzęt i komunikacja)
- [x] Fizyczna diagnostyka `046d:c099` (G502 X) i weryfikacja formatu profili 4 (255 B, CRC-16/CCITT-FALSE, układ przycisków).
- [x] Dodać pełną obsługę **Logitech G502 X (`0xC099`)**, **G502 X PLUS (`0xC095` / `0x4099`)** oraz **G502 LIGHTSPEED (`0xC08D` / `0x407F`)** w `device.py`, `udev.py` i `udev/70-lx-hub.rules`.
- [x] Dodać wykrywanie wielu urządzeń (`find_mice()`) oraz przełącznik aktywnej myszy w UI, gdy podłączono >1 obsługiwane urządzenie.
- [x] Uwzględnić dynamiczne wykrywanie możliwości urządzenia (RGB `0x8070` vs brak / nieobsługiwane `0x8071`, bateria `0x1004`, G-Shift, DPI, polling rate) z jasną komunikacją w UI.
- [x] Dodać wykrywanie konfliktów z `ratbagd` / `piper` / `solaar` i konkretne komunikaty diagnostyczne przy błędach uprawnień lub nieobsługiwanych urządzeniach.

### P1 — Wysokie (rebranding LX-Hub i migracja)
- [x] Zaktualizować metadane projektu: `LX-Hub`, `lx-hub`, `lxhub`, `lxhub-gui`, `Atom-66`, `atomicmc.pl`, `pl.atomicmc.lxhub`, `github.com/Atom-66/LX-Hub`.
- [x] Usunąć wszystkie odwołania do poprzedniego konta/marki w `NOTICE.md`, `README.md`, `pyproject.toml`, dokumentacji, stronie WWW i sekcji „O aplikacji”.
- [x] Zaimplementować bezpieczną automatyczną migrację konfiguracji (`~/.config/g502-hub` -> `~/.config/lx-hub`) oraz danych/kopii zapasowych (`~/.local/share/g502-hub` -> `~/.local/share/lx-hub`).
- [x] Zaktualizować pliki `.desktop`, dodać metadane AppStream (`packaging/pl.atomicmc.lxhub.metainfo.xml`), zaktualizować `udev/70-lx-hub.rules`, `install.sh`, `tools/install-desktop.sh`, `packaging/aur/PKGBUILD`, `.github/ISSUE_TEMPLATE/*`.

### P1 — Wysokie (przebudowa responsywności interfejsu)
- [x] Obniżyć minimalny rozmiar okna do `760×540` (pełne wsparcie dla `800×600` i HiDPI 125%/150%/200%).
- [x] Zastąpić sztywny `side.setFixedWidth(410)` elastycznym `QSplitter` z zakresem szerokości i przyciskiem zwijania/rozwijania panelu bocznego (automatyczne dostosowanie na wąskich oknach).
- [x] Przebudować `TopBar`: elastyczne rozmiary, kompaktowy tryb na wąskich szerokościach, eliding długich nazw, brak ucinania pigułek DPI/baterii.
- [x] Przebudować `ProfilesPage` na responsywną siatkę (1 / 2 / 3 kolumny zależnie od szerokości widoku).
- [x] Przebudować `ColorPicker`, `LevelRow`, `Segmented`, `AboutPage`, `Tour` i `MouseView` tak, aby płynnie skalowały się od `800×600` do `3840×2160` bez nachodzenia i ucinania.
- [x] Zbudować spójną, nowoczesną identyfikację wizualną LX-Hub w `theme.py` (z własną ikoną aplikacji SVG).

### P2 — Średnie (optymalizacja i diagnostyka)
- [x] Dodać mtime-cache w `settings.py` oraz usunąć synchroniczne blokowanie UI przy odświeżaniu Settings (Proton/Steam bridge).
- [x] Dodać zdarzeniowe wykrywanie podłączania/odłączania urządzeń (`QFileSystemWatcher` na `/dev`) oraz adaptacyjne odpytywanie (obniżenie częstotliwości, gdy okno jest ukryte/w trayu).
- [x] Zbudować wbudowany moduł diagnostyczny (`g502hub/diagnostics.py`) i sekcję diagnostyki w UI (wykryte urządzenia, VID/PID, interfejsy HID, uprawnienia, protokół HID++, funkcje, konflikty, błędy komunikacji, anonimizowany raport do schowka).

### P2 — Średnie (testy i weryfikacja)
- [x] Rozbudować testy jednostkowe i integracyjne (G502 X format 4, multi-device, brak uprawnień, błędy HID++, migracja konfiguracji, diagnostyka, responsywność UI w rozdzielczościach od `800×600` do `3840×2160` i HiDPI).
- [x] Zweryfikować rzeczywiste działanie na podłączonej myszy Logitech G502 X (`046d:c099`) bez niszczenia zapisanych profili użytkownika.
