"""
KariyerRadarı — Konum seçimi: hangi konumlar aranacak, hangi ilanlar uyuyor
"""

import re

from scrapers.common import normalize

# Plaka sırasıyla: Indeed il adı yerine plaka kodu yazar ("Nazilli, T09, Türkiye")
PROVINCES = [normalize(name) for name in (
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara", "Antalya", "Artvin",
    "Aydın", "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa",
    "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Edirne", "Elazığ", "Erzincan",
    "Erzurum", "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane", "Hakkari", "Hatay", "Isparta",
    "Mersin", "İstanbul", "İzmir", "Kars", "Kastamonu", "Kayseri", "Kırklareli", "Kırşehir",
    "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa", "Kahramanmaraş", "Mardin", "Muğla",
    "Muş", "Nevşehir", "Niğde", "Ordu", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas",
    "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Şanlıurfa", "Uşak", "Van", "Yozgat",
    "Zonguldak", "Aksaray", "Bayburt", "Karaman", "Kırıkkale", "Batman", "Şırnak", "Bartın",
    "Ardahan", "Iğdır", "Yalova", "Karabük", "Kilis", "Osmaniye", "Düzce",
)]
TURKEY = ("turkiye", "turkey")

# Bütün ülke tek aramada tarandığı için şehir aramasından daha çok sonuç istenir
CITY_RESULTS = 25
COUNTRY_RESULTS = 50


def _simplify(location) -> str:
    """ "İzmir, Türkiye" ile "İzmir" aynı seçimdir; İçel de Mersin'in eski adıdır."""
    name = re.sub(r",\s*(turkiye|turkey)$", "", normalize(location).strip())
    return re.sub(r"\bicel\b", "mersin", name)


def locations_to_search(locations: list[str] | None) -> list[str | None]:
    """
    Aranacak konumlar. Türkiye seçiliyse iller ayrıca aranmaz, zaten içindedir.

    İllere ülke adı eklenir: LinkedIn yalnızca "İzmir" yazınca ABD'den ilan getiriyor.
    Konum seçilmemişse [None] döner: konum belirtmeden tek arama yapılır.
    """
    chosen = {_simplify(loc): loc for loc in locations or [] if _simplify(loc)}
    if any(name in TURKEY for name in chosen):
        chosen = {n: loc for n, loc in chosen.items() if n not in PROVINCES and n not in TURKEY}
        chosen = {"turkiye": "Türkiye", **chosen}
    return [
        f"{name.capitalize()}, Türkiye" if name in PROVINCES else loc for name, loc in chosen.items()
    ] or [None]


def results_for(location: str | None) -> int:
    return CITY_RESULTS if location and _simplify(location) in PROVINCES else COUNTRY_RESULTS


def matches_location(job_location, locations: list[str]) -> bool:
    """İlanın konumu, seçilen konumlardan birinde mi?"""
    # Plaka kodunu il adına çevir: "nazilli, t09, turkiye" -> "nazilli, aydin, turkiye"
    text = re.sub(
        r"\bt(\d{2})\b",
        lambda m: PROVINCES[int(m[1]) - 1] if 1 <= int(m[1]) <= len(PROVINCES) else m[0],
        re.sub(r"\bicel\b", "mersin", normalize(job_location)),
    )
    for name in map(_simplify, locations):
        # "Greater Istanbul" gibi bazı konumlarda ülke adı yazmaz
        accepted = [*TURKEY, *PROVINCES] if name in TURKEY else [name]
        # Kelime sınırı: "Van" seçilince "Vancouver" gelmesin
        if any(n and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text) for n in accepted):
            return True
    return False
