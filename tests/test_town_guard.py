"""Fresh Places candidates must not be accepted as a different hotel, whether in
another town or in the hotel's own.

Addresses are Google formatted_address values taken from the committed caches,
or from Text Search results on 26 Nov 2026 where noted.
"""

import unittest
from unittest import mock

import cache_utils
from test_cache_utils import _load_google_convert

conflicts = cache_utils.fresh_candidate_conflicts

HILTON_LAKE_COMO = ("Hilton Lake Como", "Via Borgo Vico, 241, 22100 Como CO, Italy")
# Google lists the renamed hotel under its new name at Il Sereno's address.
JUMEIRAH = ("Jumeirah Lake Como", "Via Torrazza, 10, 22020 Torno CO, Italy")

# Text Search for "Rosewood Amaala ... An Nu'aylah, Saudi Arabia Hotel" on 26 Nov
# 2026: the hotel first, then a resort in the same development, which has a
# rating while the newer Rosewood has none.
AMAALA = "An Nu'aylah, Saudi Arabia"
ROSEWOOD_AMAALA = ("Rosewood AMAALA", "Triple Bay, Building 3304 Secondary 6079 48511, Saudi Arabia")
SIX_SENSES_AMAALA = (
    "Six Senses AMAALA", "8491 Triple Bay AMAALA, An Nu'Aylah, 3110, AMAALA 48511, Saudi Arabia",
)

# Text Search for "Signia Hilton Naples Grande Beach Resort Benchmark Resorts and
# Hotels Hotel" on 26 Nov 2026. The resort, closed until 2027, has no listing, so
# every result is another Naples hotel; the nightly would have taken the first.
NAPLES_GRANDE = ("Signia Hilton Naples Grande Beach Resort", "Naples, Florida US")
NAPLES_RESULTS = [
    ("Hilton Naples", "5111 Tamiami Trl N, Naples, FL 34103, USA"),
    ("Naples Beach Club, A Four Seasons Resort", "801 Gulf Shore Blvd N, Naples, FL 34102, USA"),
    ("Naples Bay Resort & Marina", "1500 5th Ave S, Naples, FL 34102, USA"),
    ("Compass Hotel Naples", "4805 Tamiami Trl N, Naples, FL 34103, USA"),
    ("LaPlaya Beach & Golf Resort", "9891 Gulf Shore Dr, Naples, FL 34108, USA"),
    ("Hilton Vacation Club Charter Club Naples Bay", "1000 10th Ave S, Naples, FL 34102, USA"),
    ("Edgewater Beach Hotel", "1901 Gulf Shore Blvd N, Naples, FL 34102, USA"),
]


class FreshCandidateConflictTests(unittest.TestCase):
    def test_rejects_other_hotel_sharing_only_place_words(self):
        # The 25 Nov 2026 nightly pinned Jumeirah Lake Como (the renamed
        # Il Sereno in Torno) at Hilton Lake Como, 6 km away in Como.
        self.assertTrue(conflicts(*HILTON_LAKE_COMO, "Jumeirah Lake Como", "Torno, Italy"))
        self.assertTrue(conflicts(
            "Hilton Helsinki Airport", "Lentäjänkuja 1, 01530 Vantaa, Finland",
            "Waldorf Astoria Helsinki", "Helsinki, Finland",
        ))

    def test_rejects_other_hotel_sharing_only_the_program_suffix(self):
        # The 21 Nov 2026 nightly, before this guard existed, pinned the
        # renamed Phaea Blue (Elounda, Crete) at Eagles Villas, 580 km away in
        # Halkidiki: both names end in "Small Luxury Hotels of the World".
        self.assertTrue(conflicts(
            "Eagles Villas, Small Luxury Hotels of the World",
            "Skala Neon Rodon, Ouranoupolis, Halkidiki 630 75, Greece",
            "Phaea Blue - Small Luxury Hotels of the World", "Elounda, Greece",
        ))

    def test_rejects_candidate_that_drops_the_hotels_town(self):
        self.assertTrue(conflicts(
            "The St. Regis Bal Harbour Resort",
            "9703 Collins Avenue Bal Harbour, Miami Beach, FL 33154, USA",
            "The St. Regis Longboat Key Resort", "Longboat Key, Florida US",
        ))

    def test_rejects_candidate_named_for_another_town(self):
        self.assertTrue(conflicts(
            "Four Seasons Hotel Los Angeles At Beverly Hills",
            "300 S Doheny Dr, Los Angeles, CA 90048, USA",
            "Four Seasons Hotel San Francisco", "San Francisco, California US",
        ))
        self.assertTrue(conflicts(
            "Shade Hotel Redondo Beach", "655 N Harbor Dr, Redondo Beach, CA 90277, USA",
            "Shade Hotel", "Manhattan Beach, California US",
        ))

    def test_accepts_the_hotel_in_its_own_town(self):
        self.assertEqual(conflicts(*JUMEIRAH, "Jumeirah Lake Como", "Torno, Italy"), [])

    def test_accepts_correct_pins_whose_address_names_a_neighbouring_place(self):
        # AMEX often lists a nearby town, island or the city a suburb belongs to.
        cases = [
            ("Crown Towers Melbourne", "8 Whiteman St, Southbank VIC 3006, Australia",
             "Crown Towers Melbourne", "Melbourne, Australia"),
            ("Mr. C Coconut Grove", "2988 McFarlane Rd, Coconut Grove, FL 33133, USA",
             "Mr. C Miami Coconut Grove", "Miami, Florida US"),
            ("Mashpi Lodge", "Reserva Privada Mashpi, 150150 Mashpi, Ecuador",
             "Mashpi Lodge", "Pacto, Ecuador"),
            ("Sundance Mountain Resort", "8841 Alpine Loop Scenic Byway, Sundance, UT 84604, USA",
             "Sundance Mountain Resort", "Provo, Utah US"),
            ("Peter Island Resort", "Sprat Bay, British Virgin Islands",
             "Peter Island Resort", "Peter Island, British Virgin Islands"),
            ("Hayfield Manor Hotel",
             "Hayfield Manor Hotel, Perrott Ave, College Rd, Centre, Cork, T12 HT97, Ireland",
             "Hayfield Manor", "Cork City, Ireland"),
            ("Waldhotel by Bürgenstock",
             "Resort Lake Lucerne, Bürgenstock 30, 6363 Obbürgen, Switzerland",
             "Waldhotel by Buergenstock", "Ennetbuergen, Switzerland"),
            ("The St. Regis. Shenzhen BAO AN",
             "1088 Xing Ye Lu, Bao An Qu, No, Guang Dong Sheng, China, 518",
             "The St. Regis Shenzhen Bao'an", "Shenzhen, China"),
            ("La Sultana", "403 Rue de La Kasbah, 63-67 rue Boutouille, Marrakesh 40000, Morocco",
             "La Sultana Marrakech", "Marrakech, Morocco"),
            ("Amrit Ocean Resort", "3100 N Ocean Dr, Riviera Beach, FL 33404, USA",
             "Amrit Ocean Resort and Residences - Singer Island", "Singer Island, Florida US"),
            ("Phaea Blue, a member of SLH | Elounda, Crete", "Plaka 720 53, Greece",
             "Phaea Blue - Small Luxury Hotels of the World", "Elounda, Greece"),
        ]
        for place_name, address, hotel_name, location in cases:
            with self.subTest(hotel_name):
                self.assertEqual(conflicts(place_name, address, hotel_name, location), [])

    def test_no_location_means_no_town_check(self):
        # Hilton rows carry no hotel_location, so only the name checks apply.
        self.assertEqual(conflicts(
            "Four Seasons Hotel Los Angeles At Beverly Hills",
            "300 S Doheny Dr, Los Angeles, CA 90048, USA",
            "Four Seasons Hotel San Francisco", "",
        ), [])
        self.assertTrue(conflicts(*HILTON_LAKE_COMO, "Jumeirah Lake Como", ""))

    def test_rejects_other_hotel_in_the_hotels_own_town(self):
        # The guarded lookup on 26 Nov 2026 took Six Senses AMAALA for
        # Rosewood Amaala, in the same Triple Bay development.
        self.assertTrue(conflicts(*SIX_SENSES_AMAALA, "Rosewood Amaala", AMAALA))
        self.assertTrue(conflicts(
            "Compass Hotel Naples", "4805 Tamiami Trl N, Naples, FL 34103, USA", *NAPLES_GRANDE,
        ))

    def test_rejects_bare_parent_chain_in_the_hotels_own_town(self):
        # ... and Hilton Naples, a different hotel about 1 km inland, for the resort.
        self.assertTrue(conflicts(
            "Hilton Naples", "5111 Tamiami Trl N, Naples, FL 34103, USA", *NAPLES_GRANDE,
        ))

    def test_brand_spelling_is_folded_only_in_the_hotels_own_town(self):
        hotel = ("Bvlgari Hotel Milano", "Milan, Italy")
        self.assertEqual(conflicts(
            "Bulgari Hotel Milano", "Via Privata Fratelli Gabba, 7B, 20121 Milano MI, Italy", *hotel,
        ), [])
        # Google's listing for the Shanghai hotel carries Qinhuangdao's address
        # and coordinates; the spelling is what keeps it out.
        self.assertTrue(conflicts(
            "Bulgari Hotel, Shanghai",
            "108 Shanxi North Road, Shan Hai Guan Qu, Qin Huang Dao Shi, China, 066206",
            "Bvlgari Hotel Shanghai", "Shanghai, China",
        ))

    def test_accepts_correct_pins_in_the_hotels_own_town(self):
        # Committed pins whose names differ from AMEX's by a tagline, a brand
        # prefix, a spelling or a script, plus the Rosewood that Google found.
        cases = [
            (*ROSEWOOD_AMAALA, "Rosewood Amaala", AMAALA),
            (*HILTON_LAKE_COMO, "Hilton Lake Como", "Como, Italy"),
            ("Le Grand Hôtel Dinard", "46 Av. George V, 35800 Dinard, France",
             "Hôtel Barrière Le Grand Hôtel Dinard", "Dinard, France"),
            ("Bulgari Hotel Milano", "Via Privata Fratelli Gabba, 7B, 20121 Milano MI, Italy",
             "Bvlgari Hotel Milano", "Milan, Italy"),
            ("The Plaza", "768 5th Ave, New York, NY 10019, USA",
             "The Plaza, A Fairmont Hotel", "New York, New York US"),
            ("上海新天地朗廷酒店", "99 Ma Dang Lu, Huang Pu Qu, Shang Hai Shi, China, 200021",
             "The Langham, Shanghai, Xintiandi", "Shanghai, China"),
            ("Jumby Bay Island", "Jumby Bay Island, Antigua and Barbuda",
             "Jumby Bay Island - Oetker Collection", "Jumby Bay Island, Antigua"),
            ("Claris Hotel & Spa, SLH Hotel",
             "Carrer de Pau Claris, 150, Eixample, 08009 Barcelona, Spain",
             "Claris Hotel & Spa 5*GL a Small Luxury Hotels of the World", "Barcelona, Spain"),
        ]
        for place_name, address, hotel_name, location in cases:
            with self.subTest(hotel_name):
                self.assertEqual(conflicts(place_name, address, hotel_name, location), [])


class ChooseBestPlaceTownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gc = _load_google_convert()

    @staticmethod
    def _place(name, address, place_id, reviews, rating=4.6):
        place = {
            "name": name,
            "formatted_address": address,
            "place_id": place_id,
            "types": ["establishment", "lodging", "point_of_interest"],
            "user_ratings_total": reviews,
        }
        if rating is not None:
            place["rating"] = rating
        return place

    def test_prefers_the_hotel_over_a_busier_namesake_in_another_town(self):
        results = [
            self._place(*HILTON_LAKE_COMO, "pid_hilton", 4000),
            self._place(*JUMEIRAH, "pid_jumeirah", 300),
        ]
        chosen = self.gc.choose_best_place(results, "", "Jumeirah Lake Como", "Torno, Italy")
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen["place_id"], "pid_jumeirah")

    def test_returns_none_when_only_the_namesake_is_found(self):
        results = [self._place(*HILTON_LAKE_COMO, "pid_hilton", 4000)]
        self.assertIsNone(
            self.gc.choose_best_place(results, "", "Jumeirah Lake Como", "Torno, Italy")
        )

    def test_rows_without_a_location_drop_namesakes_too(self):
        # Hilton rows have no hotel_location; the name checks still apply.
        results = [self._place(*HILTON_LAKE_COMO, "pid_hilton", 4000)]
        self.assertIsNone(self.gc.choose_best_place(results, "", "Jumeirah Lake Como", ""))

    def test_prefers_the_hotel_over_a_rated_sibling_in_the_same_development(self):
        results = [
            self._place(*ROSEWOOD_AMAALA, "pid_rosewood", 0, rating=None),
            self._place(*SIX_SENSES_AMAALA, "pid_six_senses", 250),
        ]
        chosen = self.gc.choose_best_place(
            results, "Rosewood Hotels & Resorts", "Rosewood Amaala", AMAALA
        )
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen["place_id"], "pid_rosewood")

    def test_returns_none_when_only_other_hotels_in_town_are_found(self):
        results = [
            self._place(name, address, f"pid_{i}", 3000 - i)
            for i, (name, address) in enumerate(NAPLES_RESULTS)
        ]
        self.assertIsNone(self.gc.choose_best_place(
            results, "Benchmark Resorts and Hotels", *NAPLES_GRANDE
        ))

    def test_prefers_the_exact_name_over_a_busier_sibling_that_passes(self):
        # Both are real Four Seasons hotels in San Francisco, and both pass the
        # name check; review counts alone would pick the wrong one.
        results = [
            self._place("Four Seasons Hotel San Francisco at Embarcadero",
                        "222 Sansome St, San Francisco, CA 94104, USA", "pid_embarcadero", 3000),
            self._place("Four Seasons Hotel San Francisco",
                        "757 Market St, San Francisco, CA 94103, USA", "pid_market", 2000),
        ]
        chosen = self.gc.choose_best_place(
            results, "Four Seasons Hotels and Resorts",
            "Four Seasons Hotel San Francisco", "San Francisco, California US",
        )
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen["place_id"], "pid_market")


class GeocodingFallbackIdentityTests(unittest.TestCase):
    """The Geocoding fallback returns no place name, so it must not bypass the guard."""

    @classmethod
    def setUpClass(cls):
        cls.gc = _load_google_convert()

    @staticmethod
    def _geocode(address, place_id):
        # Shaped like geocode_google(): the raw Geocoding result has no "name".
        return {
            "lat": 45.8, "lon": 9.1, "formatted_address": address,
            "provider": "google_geocoding", "confidence": "ROOFTOP",
            "place_id": place_id, "types": ["establishment", "lodging", "point_of_interest"],
            "partial_match": False,
            "raw": {"formatted_address": address, "place_id": place_id},
        }

    def _lookup(self, text_results, geocoded, details, hotel_name, location):
        gc = self.gc
        with mock.patch.object(gc, "API_KEY", "test-key"), mock.patch.object(
            gc, "places_text_search", return_value={"results": text_results}
        ), mock.patch.object(gc, "geocode_google", return_value=geocoded), mock.patch.object(
            gc, "places_details", side_effect=details
        ) as places_details:
            result, status = gc.geocode_places_first(
                [f"{hotel_name} {location} Hotel"], "", hotel_name, 0, location
            )
        return result, status, places_details

    def test_rejects_the_namesake_the_text_search_guard_rejected(self):
        hilton = {
            "name": HILTON_LAKE_COMO[0], "formatted_address": HILTON_LAKE_COMO[1],
            "place_id": "pid_hilton", "types": ["establishment", "lodging"],
            "rating": 4.6, "user_ratings_total": 4000,
        }
        result, _, places_details = self._lookup(
            [hilton],
            self._geocode(HILTON_LAKE_COMO[1], "pid_hilton"),
            lambda place_id, key: {"name": HILTON_LAKE_COMO[0], "place_id": place_id},
            "Jumeirah Lake Como", "Torno, Italy",
        )
        self.assertIsNone(result)
        # Text Search already rejected this place, so no lookup is needed.
        places_details.assert_not_called()

    def test_rejects_an_out_of_town_result_whose_name_cannot_be_found(self):
        result, _, _ = self._lookup(
            [], self._geocode(HILTON_LAKE_COMO[1], "pid_hilton"),
            lambda place_id, key: None, "Jumeirah Lake Como", "Torno, Italy",
        )
        self.assertIsNone(result)

    def test_accepts_an_out_of_town_result_named_for_the_hotel(self):
        address = "Reserva Privada Mashpi, 150150 Mashpi, Ecuador"
        result, status, places_details = self._lookup(
            [], self._geocode(address, "pid_mashpi"),
            lambda place_id, key: {"name": "Mashpi Lodge", "place_id": place_id},
            "Mashpi Lodge", "Pacto, Ecuador",
        )
        self.assertIsNotNone(result)
        self.assertTrue(status.startswith("GEOCODE:"))
        places_details.assert_called_once()

    def _naples(self, geocoded, details):
        place = ChooseBestPlaceTownTests._place
        text_results = [place(name, address, f"pid_{i}", 3000 - i) for i, (name, address) in enumerate(NAPLES_RESULTS)]
        return self._lookup(text_results, geocoded, details, *NAPLES_GRANDE)

    def test_rejects_an_in_town_result_the_text_search_guard_rejected(self):
        # Every Text Search result is another Naples hotel; the first is Hilton Naples.
        result, _, places_details = self._naples(
            self._geocode(NAPLES_RESULTS[0][1], "pid_0"),
            lambda place_id, key: self.fail("no Place Details call expected for a rejected place"),
        )
        self.assertIsNone(result)
        places_details.assert_not_called()

    def test_names_an_in_town_result_once_another_hotel_was_rejected(self):
        result, _, places_details = self._naples(
            self._geocode(NAPLES_RESULTS[0][1], "pid_building"),
            lambda place_id, key: {"name": NAPLES_RESULTS[0][0], "place_id": place_id},
        )
        self.assertIsNone(result)
        places_details.assert_called_once_with("pid_building", "test-key")

    def test_accepts_an_in_town_result_named_for_the_hotel_after_a_rejection(self):
        result, status, places_details = self._naples(
            self._geocode("475 Seagate Dr, Naples, FL 34103, USA", "pid_naples_grande"),
            lambda place_id, key: {"name": "Signia by Hilton Naples Grande Beach Resort", "place_id": place_id},
        )
        self.assertIsNotNone(result)
        self.assertTrue(status.startswith("GEOCODE:"))
        places_details.assert_called_once_with("pid_naples_grande", "test-key")

    def test_in_town_result_needs_no_extra_lookup(self):
        result, status, places_details = self._lookup(
            [], self._geocode(JUMEIRAH[1], "pid_jumeirah"),
            lambda place_id, key: self.fail("no Place Details call expected in the hotel's town"),
            "Jumeirah Lake Como", "Torno, Italy",
        )
        self.assertIsNotNone(result)
        self.assertTrue(status.startswith("GEOCODE:"))
        places_details.assert_not_called()


BANGKOK = "Bangkok, Thailand"
IC_BANGKOK = (
    "InterContinental Bangkok by IHG",
    "973 Thanon Phloen Chit, Khwaeng Lumphini, Pathum Wan, Krung Thep Maha Nakhon 10330, Thailand",
)
# The only result of the 26 Nov 2026 Text Search for InterContinental Bangkok.
IC_SUKHUMVIT = (
    "InterContinental Bangkok Sukhumvit by IHG",
    "10 Sukhumvit 59, Khwaeng Khlong Tan Nuea, Watthana, Krung Thep Maha Nakhon 10110, Thailand",
)
TORONTO = "Toronto, Ontario CA"
# AMEX's "Le Germain Hotel Toronto" is this hotel: its page gives 30 Mercer Street.
LE_GERMAIN_MERCER = ("Le Germain Hotel Toronto Mercer", "30 Mercer St, Toronto, ON M5V 1H3, Canada")
LE_GERMAIN_MAPLE_LEAF = (
    "Le Germain Hotel Toronto Maple Leaf Square", "75 Bremner Blvd, Toronto, ON M5J 0A1, Canada",
)


class SiblingDistrictWordTests(unittest.TestCase):
    def test_flags_a_brand_and_town_name_plus_a_word_from_its_own_street(self):
        word = cache_utils.sibling_district_word
        self.assertEqual(word(*IC_SUKHUMVIT, IC_BANGKOK[0], BANGKOK), "sukhumvit")
        # Same shape, but the right hotel: why the word only holds a match.
        self.assertEqual(word(*LE_GERMAIN_MERCER, "Le Germain Hotel Toronto", TORONTO), "mercer")

    def test_ignores_other_names(self):
        cases = [
            (*IC_BANGKOK, IC_BANGKOK[0], BANGKOK),
            ("Mr. C Coconut Grove", "2988 McFarlane Rd, Coconut Grove, FL 33133, USA",
             "Mr. C Miami Coconut Grove", "Miami, Florida US"),
            ("Crown Towers Melbourne", "8 Whiteman St, Southbank VIC 3006, Australia",
             "Crown Towers Melbourne", "Melbourne, Australia"),
            # "DC" is the state segment, not a district.
            ("Park Hyatt Washington D.C.", "1201 24th St NW, Washington, DC 20037, USA",
             "Park Hyatt Washington", "Washington, District of Columbia US"),
            # The hotel's name does not include its town (Lahaina, Glasgow).
            ("The Westin Maui Resort & Spa, Ka'anapali", "2365 Kaanapali Pkwy, Lahaina, HI 96761, USA",
             "The Westin Maui Resort & Spa", "Lahaina, Hawaii US"),
            ("Kimpton Blythswood Square Hotel & Spa", "11 Blythswood Square, Glasgow G2 4AD, UK",
             "Kimpton Blythswood Hotel & Spa by IHG", "Glasgow, Scotland"),
        ]
        for place_name, address, hotel_name, location in cases:
            with self.subTest(place_name):
                self.assertEqual(
                    cache_utils.sibling_district_word(place_name, address, hotel_name, location), ""
                )


class HeldDistrictSiblingTests(unittest.TestCase):
    """A district-named match is held while later queries look for the exact name."""

    @classmethod
    def setUpClass(cls):
        cls.gc = _load_google_convert()

    @staticmethod
    def _details(name, address, place_id):
        return {
            "name": name, "formatted_address": address, "place_id": place_id,
            "geometry": {"location": {"lat": 13.7, "lng": 100.5}},
            "types": ["establishment", "lodging", "point_of_interest"],
            "business_status": "OPERATIONAL",
        }

    def _lookup(self, pages, places, hotel_name, location):
        """pages: query -> Text Search results; places: place_id -> (name, address)."""
        gc = self.gc
        with mock.patch.object(gc, "API_KEY", "test-key"), mock.patch.object(
            gc, "places_text_search", side_effect=lambda q, key: {"results": pages[q]}
        ), mock.patch.object(
            gc, "places_details",
            side_effect=lambda pid, key: self._details(*places[pid], pid),
        ) as places_details, mock.patch.object(
            gc, "geocode_google", return_value=None
        ) as geocode_google:
            result, status = gc.geocode_places_first(list(pages), "", hotel_name, 0, location)
        return result, status, places_details, geocode_google

    def test_a_later_exact_name_replaces_the_held_sibling(self):
        place = ChooseBestPlaceTownTests._place
        pages = {
            "InterContinental Bangkok by IHG Hotel": [place(*IC_SUKHUMVIT, "pid_sukhumvit", 3000)],
            "InterContinental Bangkok by IHG Bangkok, Thailand": [place(*IC_BANGKOK, "pid_ic", 7459)],
        }
        places = {"pid_sukhumvit": IC_SUKHUMVIT, "pid_ic": IC_BANGKOK}
        result, status, _, geocode_google = self._lookup(pages, places, IC_BANGKOK[0], BANGKOK)
        self.assertEqual(result["place_id"], "pid_ic")
        self.assertEqual(status, "PLACES:InterContinental Bangkok by IHG Bangkok, Thailand")
        geocode_google.assert_not_called()

    def test_the_held_match_is_used_when_no_exact_name_turns_up(self):
        place = ChooseBestPlaceTownTests._place
        mercer = place(*LE_GERMAIN_MERCER, "pid_mercer", 1500)
        maple_leaf = place(*LE_GERMAIN_MAPLE_LEAF, "pid_maple", 2500)
        hotel = "Le Germain Hotel Toronto"
        # On its own, the other Le Germain would be accepted.
        self.assertEqual(self.gc.choose_best_place([maple_leaf], "", hotel, TORONTO)["place_id"], "pid_maple")
        pages = {
            "Le Germain Hotel Toronto Hotel": [mercer],
            "Le Germain Hotel Toronto Toronto, Ontario CA Hotel": [maple_leaf],
            "Le Germain Hotel Toronto Toronto, Ontario CA": [mercer],
        }
        places = {"pid_mercer": LE_GERMAIN_MERCER, "pid_maple": LE_GERMAIN_MAPLE_LEAF}
        result, status, places_details, geocode_google = self._lookup(pages, places, hotel, TORONTO)
        self.assertEqual(result["place_id"], "pid_mercer")
        self.assertEqual(status, "PLACES:Le Germain Hotel Toronto Hotel")
        # Neither the other Le Germain nor the held place again needs Place Details.
        places_details.assert_called_once_with("pid_mercer", "test-key")
        geocode_google.assert_not_called()


if __name__ == "__main__":
    unittest.main()
