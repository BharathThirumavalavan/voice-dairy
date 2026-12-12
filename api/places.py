"""Where a memory was recorded, as words Ask can search: GPS -> the nearest town and the big city around it, in English and in
the app's scripts (Tambaram, தாம்பரம், Chennai, சென்னை). Offline, from GeoNames cities1000 (CC-BY 4.0) baked into the image,
so a location never goes to a third-party service.
"""
import os
import re

import numpy as np

# The app's scripts (web/src/lib/languages.ts): Devanagari (hi, mr), Bengali, Tamil, Telugu, Kannada. English-letter
# alternates only for big cities, where people use old names (Bangalore, Madras); GeoNames has no language on them, so
# smaller places' lists are mostly other languages' spellings. Indian scripts first, so the cap never cuts them.
INDIC_NAME = re.compile(r"^[ऀ-ॿঀ-৿஀-௿ఀ-౿ಀ-೿ ]+$")
LATIN_NAME = re.compile(r"^[A-Za-z][A-Za-z ]{3,}$")  # 4+ letters: not airport codes (ixm, blr)
NEAR_KM = 25    # no town this close: at sea, or nowhere we can name
CITY_KM = 40    # a suburb is also "in" the big city this close
CITY_POP = 500_000
PATH = os.getenv("PLACES_PATH", "/data/places.tsv")

_index = None


def build(cities_txt: str, out: str) -> int:
    """GeoNames cities1000.txt -> lat, lon, population, names (| separated), keeping only names in the app's scripts."""
    n = 0
    with open(cities_txt, encoding="utf-8") as src, open(out, "w", encoding="utf-8") as dst:
        for line in src:
            f = line.rstrip("\n").split("\t")
            alt = [x.strip() for x in f[3].split(",")]
            big = int(f[14] or 0) >= CITY_POP
            names = [f[1], f[2], *(x for x in alt if INDIC_NAME.match(x)), *(x for x in alt if big and LATIN_NAME.match(x))]
            names = list(dict.fromkeys(x.lower() for x in names if 2 < len(x) <= 30))[:32]
            dst.write(f"{f[4]}\t{f[5]}\t{f[14] or 0}\t{'|'.join(names)}\n")
            n += 1
    return n


def _load():
    global _index
    if _index is None:
        rows = [line.rstrip("\n").split("\t") for line in open(PATH, encoding="utf-8")]
        _index = (np.radians(np.array([[float(r[0]), float(r[1])] for r in rows])), np.array([int(r[2]) for r in rows]),
                  [r[3].split("|") for r in rows])
    return _index


def names_near(lat: float, lon: float) -> list[str]:
    """Names for the nearest town and, if it is a suburb, the big city around it; [] when nothing is near."""
    pos, pop, names = _load()
    p = np.radians([lat, lon])
    # Haversine distance to every place: 170k rows, ~5 ms; no index needed at this size.
    a = np.sin((pos[:, 0] - p[0]) / 2) ** 2 + np.cos(p[0]) * np.cos(pos[:, 0]) * np.sin((pos[:, 1] - p[1]) / 2) ** 2
    km = 12742 * np.arcsin(np.sqrt(a))
    near = int(np.argmin(km))
    if km[near] > NEAR_KM:
        return []
    out = list(names[near])
    big = np.where((km <= CITY_KM) & (pop >= CITY_POP))[0]
    if big.size:
        out += names[int(big[np.argmin(km[big])])]
    return list(dict.fromkeys(out))[:48]


if __name__ == "__main__":  # Dockerfile: python places.py cities1000.txt /data/places.tsv
    import sys
    print(build(sys.argv[1], sys.argv[2]), "places")
