"""
Geocodificador — Converte cidade/estado em coordenadas
Usa lookup table para cidades principais + fallback
"""
import json
import os

# Cache de coordenadas já resolvidas
GEOCODE_CACHE_FILE = "data/geocode_cache.json"

# Lookup table: cidade normalizada → (lat, lng)
# Cidades dos EUA mais comuns nos recalls da FDA
US_CITIES = {
    "new york": (40.7128, -74.0060),
    "los angeles": (34.0522, -118.2437),
    "chicago": (41.8781, -87.6298),
    "houston": (29.7604, -95.3698),
    "phoenix": (33.4484, -112.0740),
    "philadelphia": (39.9526, -75.1652),
    "san antonio": (29.4241, -98.4936),
    "san diego": (32.7157, -117.1611),
    "dallas": (32.7767, -96.7970),
    "san jose": (37.3382, -121.8863),
    "austin": (30.2672, -97.7431),
    "jacksonville": (30.3322, -81.6557),
    "fort worth": (32.7555, -97.3308),
    "columbus": (39.9612, -82.9988),
    "charlotte": (35.2271, -80.8431),
    "san francisco": (37.7749, -122.4194),
    "indianapolis": (39.7684, -86.1581),
    "seattle": (47.6062, -122.3321),
    "denver": (39.7392, -104.9903),
    "washington": (38.9072, -77.0369),
    "nashville": (36.1627, -86.7816),
    "oklahoma city": (35.4676, -97.5164),
    "el paso": (31.7619, -106.4850),
    "boston": (42.3601, -71.0589),
    "portland": (45.5152, -122.6784),
    "las vegas": (36.1699, -115.1398),
    "memphis": (35.1495, -90.0490),
    "louisville": (38.2527, -85.7585),
    "baltimore": (39.2904, -76.6122),
    "milwaukee": (43.0389, -87.9065),
    "albuquerque": (35.0844, -106.6504),
    "tucson": (32.2226, -110.9747),
    "fresno": (36.7378, -119.7871),
    "sacramento": (38.5816, -121.4944),
    "mesa": (33.4152, -111.8315),
    "kansas city": (39.0997, -94.5786),
    "atlanta": (33.7490, -84.3880),
    "omaha": (41.2565, -95.9345),
    "colorado springs": (38.8339, -104.8214),
    "raleigh": (35.7796, -78.6382),
    "long beach": (33.7701, -118.1937),
    "virginia beach": (36.8529, -75.9780),
    "miami": (25.7617, -80.1918),
    "oakland": (37.8044, -122.2712),
    "minneapolis": (44.9778, -93.2650),
    "tulsa": (36.1540, -95.9928),
    "tampa": (27.9506, -82.4572),
    "arlington": (32.7357, -97.1081),
    "new orleans": (29.9511, -90.0715),
    "wichita": (37.6872, -97.3301),
    "cleveland": (41.4993, -81.6944),
    "bakersfield": (35.3733, -119.0187),
    "aurora": (39.7294, -104.8319),
    "anaheim": (33.8366, -117.9143),
    "honolulu": (21.3069, -157.8583),
    "santa ana": (33.7455, -117.8677),
    "corpus christi": (27.8006, -97.3964),
    "riverside": (33.9806, -117.3755),
    "lexington": (38.0406, -84.5037),
    "pittsburgh": (40.4406, -79.9959),
    "anchorage": (61.2181, -149.9003),
    "stockton": (37.9577, -121.2908),
    "cincinnati": (39.1031, -84.5120),
    "saint paul": (44.9537, -93.0900),
    "toledo": (41.6528, -83.5379),
    "newark": (40.7357, -74.1724),
    "greensboro": (36.0726, -79.7920),
    "buffalo": (42.8864, -78.8784),
    "plano": (33.0198, -96.6989),
    "lincoln": (40.8136, -96.7026),
    "henderson": (36.0395, -114.9817),
    "fort wayne": (41.0793, -85.1394),
    "jersey city": (40.7178, -74.0431),
    "saint petersburg": (27.7676, -82.6403),
    "chula vista": (32.6401, -117.0842),
    "norfolk": (36.8508, -76.2859),
    "orlando": (28.5383, -81.3792),
    "chandler": (33.3062, -111.8413),
    "laredo": (27.5036, -99.5076),
    "madison": (43.0731, -89.4012),
    "winston-salem": (36.0999, -80.2442),
    "lubbock": (33.5779, -101.8552),
    "baton rouge": (30.4515, -91.1871),
    "durham": (35.9940, -78.8986),
    "garland": (32.9126, -96.6389),
    "glendale": (33.5387, -112.1860),
    "reno": (39.5296, -119.8138),
    "hialeah": (25.8576, -80.2781),
    "chesapeake": (36.7682, -76.2875),
    "scottsdale": (33.4942, -111.9261),
    "irving": (32.8140, -96.9489),
    "fremont": (37.5485, -121.9886),
    "irvine": (33.6846, -117.8265),
    "birmingham": (33.5207, -86.8025),
    "rochester": (43.1566, -77.6088),
    "san bernardino": (34.1083, -117.2898),
    "spokane": (47.6588, -117.4260),
    "gilbert": (33.3528, -111.7890),
    "montgomery": (32.3668, -86.3000),
    "boise": (43.6150, -116.2023),
    "richmond": (37.5407, -77.4360),
    "des moines": (41.5868, -93.6250),
    "tacoma": (47.2529, -122.4443),
    "shreveport": (32.5252, -93.7502),
    "augusta": (33.4735, -82.0105),
    "mobile": (30.6954, -88.0399),
    "little rock": (34.7465, -92.2896),
    "akron": (41.0814, -81.5190),
    "grand rapids": (42.9634, -85.6681),
    "salt lake city": (40.7608, -111.8910),
    "huntsville": (34.7304, -86.5861),
    "tallahassee": (30.4383, -84.2807),
    "grand prairie": (32.7460, -96.9978),
    "overland park": (38.9822, -94.6708),
    "knoxville": (35.9606, -83.9207),
    "worcester": (42.2626, -71.8023),
    "brownsville": (25.9017, -97.4975),
    "newport news": (37.0871, -76.4730),
    "santa clarita": (34.3917, -118.5426),
    "providence": (41.8240, -71.4128),
    "fort lauderdale": (26.1224, -80.1373),
    "chattanooga": (35.0456, -85.3097),
    "tempe": (33.4255, -111.9400),
    "oxnard": (34.1975, -119.1771),
    "jackson": (32.2988, -90.1848),
    "sterling heights": (42.5803, -83.0302),
    "salem": (44.9429, -123.0351),
    "springfield": (39.7817, -89.6501),
    "pembroke pines": (26.0131, -80.3485),
    "eugene": (44.0521, -123.0868),
    "peoria": (40.6936, -89.5890),
    "sioux falls": (43.5460, -96.7313),
    "mcallen": (26.2034, -98.2300),
    "dayton": (39.7589, -84.1916),
    "paterson": (40.9168, -74.1718),
    "bridgeport": (41.1865, -73.1952),
    "hayward": (37.6688, -122.0808),
    "lakewood": (39.7047, -105.0814),
    "hollywood": (26.0112, -80.1495),
    "sunnyvale": (37.3688, -122.0363),
    "alexandria": (38.8048, -77.0469),
    "escondido": (33.1192, -117.0864),
    "pasadena": (34.1478, -118.1445),
    "savannah": (32.0809, -81.0912),
    "hartford": (41.7658, -72.6734),
    "mesquite": (32.7668, -96.5992),
    "naperville": (41.7508, -88.1535),
    "kansas": (39.0997, -94.5786),
    "palmdale": (34.5794, -118.1165),
    "salinas": (36.6777, -121.6555),
    "sunnyvale": (37.3688, -122.0363),
    "beaumont": (30.0802, -94.1266),
    "pomona": (34.0554, -117.7500),
    "waco": (31.5493, -97.1467),
    "torrance": (33.8358, -118.3406),
    "rockford": (42.2711, -89.0940),
    "mcallen": (26.2034, -98.2300),
    "syracuse": (43.0481, -76.1474),
    "orange": (33.7879, -117.8531),
    "cary": (35.7915, -78.7811),
    "elk grove": (38.4088, -121.3716),
    "cape coral": (26.5629, -81.9495),
    "fort collins": (40.5853, -105.0844),
    "yonkers": (40.9312, -73.8987),
    "warren": (42.4776, -83.0277),
    "sterling heights": (42.5803, -83.0302),
    "cedar rapids": (41.9779, -91.6656),
    "hartford": (41.7658, -72.6734),
    "mesa": (33.4152, -111.8315),
    "corona": (33.8753, -117.5664),
    "eugene": (44.0521, -123.0868),
    "abilene": (32.4487, -99.7331),
    "thornton": (39.8680, -104.9719),
    "vallejo": (38.1041, -122.2566),
    "allentown": (40.6084, -75.4902),
    "lancaster": (40.0379, -76.3055),
    "murfreesboro": (35.8456, -86.3903),
    "college station": (30.6280, -96.3344),
    "springfield": (37.2090, -93.2923),
    "ann arbor": (42.2808, -83.7430),
    "south bend": (41.6764, -86.2520),
    "davenport": (41.5236, -90.5776),
    "peoria": (40.6936, -89.5890),
    "rockford": (42.2711, -89.0940),
    "savannah": (32.0809, -81.0912),
    "roseville": (38.7521, -121.2880),
    "concord": (37.9780, -122.0311),
    "pomona": (34.0554, -117.7500),
    "jackson": (32.2988, -90.1848),
    "paterson": (40.9168, -74.1718),
    "bridgeport": (41.1865, -73.1952),
    "rock hill": (34.9249, -81.0251),
    "lansing": (42.7325, -84.5555),
    "evansville": (37.9716, -87.5711),
    "abilene": (32.4487, -99.7331),
    "athens": (33.9519, -83.3576),
    "augusta": (33.4735, -82.0105),
    "topeka": (39.0473, -95.6752),
    "provo": (40.2338, -111.6585),
    "wilmington": (34.2257, -77.9447),
    "arvada": (39.8028, -105.0875),
    "independence": (39.0911, -94.4155),
    "lakewood": (39.7047, -105.0814),
    "cedar rapids": (41.9779, -91.6656),
    "woodbridge": (40.5576, -74.2846),
    "stamford": (41.0534, -73.5387),
    "elgin": (42.0354, -88.2826),
    "carrollton": (32.9537, -96.8903),
    "west valley city": (40.6916, -112.0011),
    "clearwater": (27.9659, -82.8001),
    "west jordan": (40.6097, -111.9391),
    "richmond": (37.5407, -77.4360),
    "murrieta": (33.5539, -117.2139),
    "burbank": (34.1808, -118.3090),
    "palm bay": (28.0345, -80.5887),
    "everett": (47.9790, -122.2021),
    "fargo": (46.8772, -96.7898),
    "norman": (35.2226, -97.4395),
    "vineyard": (38.4626, -121.3514),
    "el monte": (34.0686, -118.0276),
    "bloomington": (44.8408, -93.2983),
    "albany": (42.6526, -73.7562),
    "daly city": (37.6879, -122.4702),
    "broomfield": (39.9205, -105.0868),
    "erie": (42.1292, -80.0851),
    "kent": (47.3809, -122.2348),
    "roanoke": (37.2710, -79.9414),
    "santa clara": (37.3541, -121.9552),
    "lowell": (42.6334, -71.3162),
    "peoria": (40.6936, -89.5890),
    "waterbury": (41.5582, -73.0515),
    "billings": (45.7833, -108.5007),
    "westminster": (39.8367, -105.0372),
    "springfield": (39.7817, -89.6501),
    "fargo": (46.8772, -96.7898),
    "norwalk": (41.1176, -73.4082),
    "arvada": (39.8028, -105.0875),
    "ventura": (34.2746, -119.2290),
    "gainesville": (29.6516, -82.3248),
    "abilene": (32.4487, -99.7331),
    "inglewood": (33.9617, -118.3531),
    "davie": (26.0628, -80.2331),
    "las cruces": (32.3199, -106.7637),
    "south fulton": (33.6262, -84.5810),
    "green bay": (44.5133, -88.0133),
    "high point": (35.9557, -80.0053),
    "pueblo": (38.2544, -104.6091),
    "burbank": (34.1808, -118.3090),
    "centennial": (39.5791, -104.8769),
    "lancaster": (40.0379, -76.3055),
    "bellingham": (48.7519, -122.4787),
    "rio rancho": (35.2328, -106.6630),
    "billings": (45.7833, -108.5007),
    "boulder": (40.0150, -105.2705),
    "wisconsin": (43.7844, -88.7879),
    "league city": (29.5075, -95.0949),
    "edmond": (35.6528, -97.4781),
    "tyler": (32.3513, -95.3011),
    "broken arrow": (36.0609, -95.7975),
    "lakeland": (28.0395, -81.9498),
    "wilmington": (34.2257, -77.9447),
    "richardson": (32.9483, -96.7299),
    "round rock": (30.5083, -97.6789),
    "ann arbor": (42.2808, -83.7430),
    "sugar land": (29.6197, -95.6349),
    "sparks": (39.5349, -119.7527),
    "manhattan": (40.7831, -73.9712),
    "conroe": (30.3119, -95.4561),
    "santa maria": (34.9530, -120.4357),
    "springfield": (42.1015, -72.5898),
    "lakewood": (41.4820, -81.7982),
    "hamilton": (39.3995, -84.5613),
    "winston-salem": (36.0999, -80.2442),
    "baytown": (29.7355, -94.9774),
    "pueblo": (38.2544, -104.6091),
    "albuquerque": (35.0844, -106.6504),
    "colorado springs": (38.8339, -104.8214),
    "denver": (39.7392, -104.9903),
    "fort worth": (32.7555, -97.3308),
    "houston": (29.7604, -95.3698),
    "san antonio": (29.4241, -98.4936),
    "dallas": (32.7767, -96.7970),
    "austin": (30.2672, -97.7431),
    "el paso": (31.7619, -106.4850),
    "fort worth": (32.7555, -97.3308),
    "arlington": (32.7357, -97.1081),
    "plano": (33.0198, -96.6989),
    "laredo": (27.5036, -99.5076),
    "lubbock": (33.5779, -101.8552),
    "garland": (32.9126, -96.6389),
    "irving": (32.8140, -96.9489),
    "amarillo": (35.2220, -101.8313),
    "grand prairie": (32.7460, -96.9978),
    "brownsville": (25.9017, -97.4975),
    "mcallen": (26.2034, -98.2300),
    "killeen": (31.1171, -97.7278),
    "waco": (31.5493, -97.1467),
    "beaumont": (30.0802, -94.1266),
    "abilene": (32.4487, -99.7331),
    "college station": (30.6280, -96.3344),
    "san angelo": (31.4638, -100.4370),
    "midland": (31.9973, -102.0779),
    "odessa": (31.8457, -102.3676),
    "new braunfels": (29.7030, -98.1245),
    "conroe": (30.3119, -95.4561),
    "corpus christi": (27.8006, -97.3964),
    "denton": (33.2148, -97.1331),
    "cedar park": (30.5052, -97.8203),
    "the woodlands": (30.1658, -95.4613),
    "tyler": (32.3513, -95.3011),
    "san marcos": (29.8833, -97.9414),
    "lewisville": (33.0462, -96.9942),
    "pearland": (29.5636, -95.2861),
    "pflugerville": (30.4394, -97.6200),
    "round rock": (30.5083, -97.6789),
    "richardson": (32.9483, -96.7299),
    "league city": (29.5075, -95.0949),
    "sugar land": (29.6197, -95.6349),
    "allen": (33.1032, -96.6706),
    "north richland hills": (32.8343, -97.2289),
    "edinburg": (26.3017, -98.1633),
    "wichita falls": (33.9137, -98.4934),
    "temple": (31.0982, -97.3428),
    "san angelo": (31.4638, -100.4370),
    "victoria": (28.8053, -96.9874),
    "abilene": (32.4487, -99.7331),
    "texarkana": (33.4418, -94.0477),
    "del rio": (29.3627, -100.8968),
    "lufkin": (31.3382, -94.7291),
    "nacogdoches": (31.6035, -94.6555),
    "galveston": (29.3013, -94.7977),
    "harlingen": (26.1906, -97.6961),
    "mission": (26.2159, -98.3253),
    "pharr": (26.1948, -98.1836),
    "bryan": (30.6744, -96.3700),
    "longview": (32.5007, -94.7405),
    "laredo": (27.5036, -99.5076),
    # Estados (fallback)
    "california": (36.7783, -119.4179),
    "texas": (31.9686, -99.9018),
    "florida": (27.6648, -81.5158),
    "new york state": (43.0000, -75.0000),
    "illinois": (40.6331, -89.3985),
    "pennsylvania": (41.2033, -77.1945),
    "ohio": (40.4173, -82.9071),
    "georgia": (32.1656, -82.9001),
    "north carolina": (35.7596, -79.0193),
    "michigan": (44.3148, -85.6024),
    "new jersey": (40.0583, -74.4057),
    "virginia": (37.4316, -78.6569),
    "washington state": (47.7511, -120.7401),
    "arizona": (34.0489, -111.0937),
    "massachusetts": (42.4072, -71.3824),
    "tennessee": (35.5175, -86.5804),
    "indiana": (40.2672, -86.1349),
    "maryland": (39.0458, -76.6413),
    "missouri": (37.9643, -91.8318),
    "wisconsin": (43.7844, -88.7879),
    "colorado": (39.5501, -105.7821),
    "minnesota": (46.7296, -94.6859),
    "south carolina": (33.8361, -81.1637),
    "alabama": (32.3182, -86.9023),
    "louisiana": (30.9843, -91.9623),
    "kentucky": (37.8393, -84.2700),
    "oregon": (43.8041, -120.5542),
    "oklahoma": (35.0078, -97.0929),
    "connecticut": (41.6032, -73.0877),
    "utah": (39.3210, -111.0937),
    "iowa": (41.8780, -93.0977),
    "nevada": (38.8026, -116.4194),
    "arkansas": (35.2010, -91.8318),
    "mississippi": (32.3547, -89.3985),
    "kansas": (39.0119, -98.4842),
    "new mexico": (34.5199, -105.8701),
    "nebraska": (41.4925, -99.9018),
    "idaho": (44.0682, -114.7420),
    "west virginia": (38.5976, -80.4549),
    "hawaii": (19.8968, -155.5828),
    "new hampshire": (43.1939, -71.5724),
    "maine": (45.2538, -69.0000),
    "montana": (46.8797, -110.3626),
    "rhode island": (41.5801, -71.4774),
    "delaware": (38.9108, -75.5277),
    "south dakota": (43.9695, -99.9018),
    "north dakota": (47.5515, -101.0020),
    "alaska": (64.2008, -149.4937),
    "vermont": (44.5588, -72.5778),
    "wyoming": (43.0760, -107.2903),
}


def load_cache():
    """Carrega cache de geocodificação"""
    if os.path.exists(GEOCODE_CACHE_FILE):
        with open(GEOCODE_CACHE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    """Salva cache de geocodificação"""
    os.makedirs(os.path.dirname(GEOCODE_CACHE_FILE), exist_ok=True)
    with open(GEOCODE_CACHE_FILE, "w") as f:
        json.dump(cache, f)


def normalize(text):
    """Normaliza texto para busca"""
    if not text:
        return ""
    return str(text).lower().strip().replace(",", "")


def geocode_city(city, state=None, country="USA"):
    """
    Converte cidade/estado em coordenadas.
    Retorna (lat, lng) ou None.
    """
    if not city:
        return None

    cache = load_cache()
    key = f"{city}|{state}|{country}".lower()

    if key in cache:
        return tuple(cache[key])

    # Buscar na lookup table
    city_norm = normalize(city)

    # Tentar cidade + estado
    if state:
        state_norm = normalize(state)
        combined = f"{city_norm}, {state_norm}"
        if combined in US_CITIES:
            coords = US_CITIES[combined]
            cache[key] = coords
            save_cache(cache)
            return coords

    # Tentar só cidade
    if city_norm in US_CITIES:
        coords = US_CITIES[city_norm]
        cache[key] = coords
        save_cache(cache)
        return coords

    # Tentar fuzzy match
    from rapidfuzz import fuzz, process

    city_names = list(US_CITIES.keys())
    match = process.extractOne(city_norm, city_names, scorer=fuzz.ratio)

    if match and match[1] >= 80:
        matched_name = match[0]
        coords = US_CITIES[matched_name]
        cache[key] = coords
        save_cache(cache)
        return coords

    # Fallback: usar coordenadas do estado
    if state:
        state_norm = normalize(state)
        if state_norm in US_CITIES:
            coords = US_CITIES[state_norm]
            cache[key] = coords
            save_cache(cache)
            return coords

    return None


def geocode_dataframe(df, city_col="cidade", state_col="estado"):
    """
    Adiciona colunas latitude e longitude ao DataFrame.
    """
    latitudes = []
    longitudes = []

    for _, row in df.iterrows():
        city = row.get(city_col, "")
        state = row.get(state_col, "")
        coords = geocode_city(city, state)

        if coords:
            latitudes.append(coords[0])
            longitudes.append(coords[1])
        else:
            latitudes.append(None)
            longitudes.append(None)

    df["latitude"] = latitudes
    df["longitude"] = longitudes

    geocoded = df["latitude"].notna().sum()
    total = len(df)
    print(f"Geocodificados: {geocoded}/{total} ({geocoded/total*100:.1f}%)")

    return df


if __name__ == "__main__":
    # Teste
    test_cities = [
        ("New York", "NY"),
        ("Los Angeles", "CA"),
        ("Houston", "TX"),
        ("São Paulo", None),
        ("Miami", "FL"),
    ]

    for city, state in test_cities:
        coords = geocode_city(city, state)
        print(f"{city}, {state}: {coords}")
