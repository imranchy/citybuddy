# Update: release 2026.12.12, halal evidence (20 December 2026)

Both databases (Docker and PostgreSQL 18) hold 1,820 places: 4 new (Sindbad, Belchicken Torino, two Bully Chicken branches) and 32 new claims. Nothing was deleted.

Halal status per place in the database: certified 0, business-confirmed 5, partial 3, third-party-reported 2, explicit negative 4. 31 kebab, Turkish or similar places have no statement; they are candidates without a claim or tag. The halal filter shows 7 places, 4 before.

Rule for the new places: a statement by the business itself, a street address and proof that the branch exists. Sindbad and Belchicken have no confirmed opening hours. Zabihah listings were read one by one and stay in the reports only, because its terms forbid automated data collection.

No backup was taken right before this import. A test on a copy showed that the undo restores 2026.12.11 exactly; that state is saved in `citybuddy-db-backups/before-2026.12.12-reconstructed`.

Files: `reports/halal/`; evidence and rules: `backend/scripts/enrichment/halal_evidence.py`, `halal.py`.

# Update: release 2026.12.11 (20 December 2026)

21 photos added, each checked by eye: 412 of 1,816 places now have a photo, 1,404 do not. The 18 tram stops, 2 libraries and 1 memorial plaque are the only new matches.

Searched: Wikimedia Commons (114 nearby photo matches of 98 files reviewed; most showed only a street or a neighbouring building), Panoramax (its main server blocks AI tools, so only the MapComplete server was used), KartaView (60 sampled places, none with a recent photo facing it). Photos on business websites, Google and social media are not openly licensed and were not copied.

On the page, the 1,404 places without a photo show an openly licensed picture of their category, labelled "Example picture, not this place" (53 pictures, 43 categories, author and licence shown). These pictures are not in the database or in any release, so they do not count as photos.

# Update: release 2026.12.10 (20 December 2026)

The Docker database holds 1,816 places (2026.12.8 held 1,788). 2026.12.9 was undone and replaced by this release, because it held back 22 corrected values.

Filled: address 1814, description 1356, opening hours 1008, website 901, phone 798, photo 391. 206 places have address, description, hours, website and phone together.

New: 5 mosques (accepted by the owner without website or hours), 1 Hare Krishna centre, 2 Buddhist centres, 7 playgrounds, 7 galleries, 2 bus stations, 1 cinema, 1 hospital, 1 music venue, 1 bicycle rental. Claims added: phone, facebook, instagram, services, hotel stars, tram lines. Social media pages were not read, because their terms forbid automated collection; only the links are stored. A number shared by several branches is not given to one branch.

Sources and evidence: `data/raw/details2_20261220/reviewed.json`; rules: `backend/scripts/enrichment/complete.py`.

| Category | Places | Description | Hours | Website | Phone | Photo |
|---|---|---|---|---|---|---|
| restaurant | 316 | 287 | 233 | 166 | 253 | 4 |
| tram_stop | 219 | 184 | 0 | 219 | 0 | 2 |
| cafe | 143 | 121 | 131 | 20 | 61 | 9 |
| supermarket | 137 | 64 | 121 | 59 | 58 | 0 |
| church | 126 | 121 | 5 | 28 | 9 | 122 |
| fast_food | 119 | 116 | 104 | 44 | 64 | 0 |
| pharmacy | 67 | 60 | 59 | 18 | 39 | 1 |
| museum | 55 | 43 | 46 | 49 | 41 | 44 |
| pub | 51 | 38 | 44 | 15 | 39 | 1 |
| bakery | 46 | 26 | 38 | 18 | 28 | 0 |
| bar | 42 | 24 | 38 | 11 | 25 | 0 |
| historic_site | 40 | 26 | 2 | 7 | 0 | 35 |
| hotel | 38 | 20 | 2 | 38 | 33 | 1 |
| ice_cream | 36 | 21 | 27 | 15 | 17 | 0 |
| local_specialty_shop | 35 | 18 | 28 | 19 | 23 | 1 |
| attraction | 29 | 18 | 9 | 13 | 5 | 29 |
| park | 26 | 6 | 4 | 6 | 0 | 26 |
| library | 25 | 18 | 22 | 18 | 17 | 17 |
| market | 25 | 4 | 24 | 0 | 0 | 5 |
| monument | 23 | 23 | 0 | 3 | 0 | 23 |
| metro_station | 22 | 22 | 0 | 0 | 0 | 22 |
| sports_centre | 17 | 6 | 6 | 12 | 8 | 3 |
| fitness_centre | 16 | 3 | 9 | 12 | 11 | 0 |
| theatre | 16 | 8 | 0 | 13 | 6 | 10 |
| railway_station | 13 | 12 | 1 | 1 | 0 | 12 |
| gallery | 11 | 11 | 7 | 10 | 9 | 2 |
| cinema | 10 | 8 | 0 | 9 | 5 | 3 |
| public_toilet | 10 | 5 | 10 | 0 | 0 | 0 |
| hospital | 10 | 4 | 3 | 7 | 5 | 6 |
| nightclub | 8 | 2 | 5 | 7 | 5 | 1 |
| guest_house | 8 | 0 | 3 | 6 | 7 | 0 |
| community_centre | 8 | 2 | 4 | 6 | 2 | 0 |
| emergency_service | 8 | 1 | 8 | 8 | 3 | 0 |
| luggage_storage | 7 | 0 | 0 | 7 | 4 | 0 |
| playground | 7 | 7 | 0 | 7 | 0 | 0 |
| hostel | 6 | 5 | 0 | 6 | 6 | 0 |
| arts_centre | 5 | 3 | 3 | 5 | 3 | 2 |
| mosque | 5 | 3 | 0 | 0 | 0 | 0 |
| garden | 5 | 1 | 3 | 1 | 1 | 5 |
| shopping_centre | 5 | 1 | 4 | 1 | 1 | 1 |
| buddhist_temple | 4 | 4 | 0 | 4 | 2 | 0 |
| tourist_information | 4 | 0 | 1 | 3 | 2 | 0 |
| souvenir_shop | 3 | 1 | 3 | 0 | 0 | 0 |
| music_venue | 2 | 2 | 0 | 2 | 1 | 1 |
| bus_station | 2 | 2 | 0 | 2 | 0 | 0 |
| bike_sharing | 1 | 1 | 1 | 1 | 1 | 0 |
| hindu_temple | 1 | 1 | 0 | 1 | 1 | 0 |
| viewpoint | 1 | 1 | 0 | 1 | 1 | 1 |
| tourist_apartment | 1 | 0 | 0 | 1 | 1 | 0 |
| airport | 1 | 1 | 0 | 1 | 0 | 1 |
| synagogue | 1 | 1 | 0 | 1 | 1 | 1 |

# Update: release 2026.12.8 (20 December 2026)

The Docker database holds 1,788 places: the 380 earlier ones and 1,408 more in the city of Turin. The owner allowed places without a photo when their details are strong. The card then shows a category picture and "Photo unavailable".

**Rule for a new place:** a street address, and a checked photo, or an official website that answered and names the place, or opening hours that the official website states or that OpenStreetMap contributors edited or confirmed since 20 December 2024. An edit of a map entry does not prove that its hours were checked. Reported closures, websites taken over by betting or domain sellers, and hours contradicted by the official website were left out. Rule and tests: `backend/scripts/enrichment/expand.py`.

Filled: address 1786, description 849, opening hours 996, website 876, photo 391. 14 outdated websites of earlier places were replaced or removed (10 replaced, 4 removed).

No place qualified in these categories: mosque, bus station, bicycle rental, playground, Hindu temple, gurdwara, transport tickets.

| Category | 2026.12.6 | 2026.12.8 | With hours | With website | With photo |
|---|---|---|---|---|---|
| restaurant | 3 | 316 | 232 | 166 | 4 |
| tram_stop | 0 | 219 | 0 | 219 | 2 |
| cafe | 7 | 143 | 131 | 20 | 9 |
| supermarket | 0 | 137 | 117 | 59 | 0 |
| church | 122 | 126 | 5 | 28 | 122 |
| fast_food | 0 | 119 | 104 | 44 | 0 |
| pharmacy | 1 | 67 | 59 | 18 | 1 |
| museum | 44 | 55 | 46 | 49 | 44 |
| pub | 1 | 51 | 44 | 15 | 1 |
| bakery | 0 | 46 | 38 | 18 | 0 |
| bar | 0 | 42 | 38 | 11 | 0 |
| historic_site | 35 | 40 | 2 | 7 | 35 |
| hotel | 1 | 38 | 2 | 38 | 1 |
| ice_cream | 0 | 36 | 27 | 15 | 0 |
| local_specialty_shop | 1 | 35 | 27 | 19 | 1 |
| attraction | 29 | 29 | 9 | 13 | 29 |
| park | 26 | 26 | 4 | 6 | 26 |
| library | 17 | 25 | 22 | 18 | 17 |
| market | 4 | 25 | 24 | 0 | 5 |
| monument | 23 | 23 | 0 | 3 | 23 |
| metro_station | 22 | 22 | 0 | 0 | 22 |
| sports_centre | 2 | 17 | 6 | 12 | 3 |
| fitness_centre | 0 | 16 | 9 | 12 | 0 |
| theatre | 10 | 16 | 0 | 13 | 10 |
| railway_station | 12 | 13 | 1 | 1 | 12 |
| public_toilet | 0 | 10 | 10 | 0 | 0 |
| cinema | 2 | 9 | 0 | 8 | 3 |
| hospital | 5 | 9 | 3 | 5 | 6 |
| nightclub | 1 | 8 | 4 | 7 | 1 |
| guest_house | 0 | 8 | 3 | 6 | 0 |
| community_centre | 0 | 8 | 4 | 6 | 0 |
| emergency_service | 0 | 8 | 8 | 8 | 0 |
| luggage_storage | 0 | 7 | 0 | 7 | 0 |
| hostel | 0 | 6 | 0 | 6 | 0 |
| arts_centre | 2 | 5 | 3 | 5 | 2 |
| garden | 5 | 5 | 3 | 1 | 5 |
| shopping_centre | 0 | 5 | 4 | 1 | 1 |
| gallery | 2 | 4 | 3 | 3 | 2 |
| tourist_information | 0 | 4 | 1 | 3 | 0 |
| souvenir_shop | 0 | 3 | 3 | 0 | 0 |
| buddhist_temple | 0 | 2 | 0 | 2 | 0 |
| viewpoint | 1 | 1 | 0 | 1 | 1 |
| tourist_apartment | 0 | 1 | 0 | 1 | 0 |
| airport | 1 | 1 | 0 | 1 | 1 |
| music_venue | 1 | 1 | 0 | 1 | 1 |
| synagogue | 0 | 1 | 0 | 0 | 1 |

Undo: `--rollback 2026.12.8 --apply`. Backup: `citybuddy-db-backups/pre-import-20261220-014238`. Release 2026.12.7 was applied and rolled back within the hour to correct 7 records.

---

# Update: release 2026.12.5 (20 December 2026)

35 more places, mostly parks, show the street beside them or their district (OpenStreetMap). 2 places outside Turin have no street and show their town.

Local PostgreSQL 18 was synchronised to 2026.12.6 on the same day and holds the same content as Docker.

**Release 2026.12.6** filled empty fields for the same 380 places: 285 have a description (27 before), 138 a website (111) and 89 opening hours (80). Descriptions are fixed sentences built from Wikidata (CC0) and OpenStreetMap facts; 5 earlier texts that were only notices were replaced. Opening hours were read by Claude on the places' own websites on 20 December 2026. Facts that contradict each other, seasonal hours, and websites that did not answer or had changed owner were left out.

---

# Update: release 2026.12.4 (20 December 2026)

245 of the 380 places gained an address from OpenStreetMap (© contributors, ODbL), looked up by the exact object. For most it is the nearest street without a house number. 37 places, mostly parks, have no street there; the page shows only the city for them. Undo: `--rollback 2026.12.4 --apply`, before any rollback of 2026.12.3.

---

# Update: release 2026.12.3 (20 December 2026)

The owner asked to keep only places with a verified photo. The Docker database now holds 380 places, all with a photo. The figures further down, and the other reports in this folder, describe release 2026.12.2.

| | 2026.12.2 | 2026.12.3 |
|---|---|---|
| Places | 6,243 | 380 |
| Photos | 109 | 380 |

- 271 photos were added from Wikimedia Commons (open licences only, author and licence stored) and one moved photo was repaired. Each was checked by eye.
- 5,863 places without a verified photo were removed. They remain in `data/validated/2026.12.2/` and in the backup `citybuddy-db-backups/pre-import-20261219-233324`.
- Undo: `python -m scripts.recovery.importer --rollback 2026.12.3 --apply`, with `IMPORT_DATABASE_URL` set. It was rehearsed on a copy and gave back identical data. Version 2026.12.3 cannot be imported again after that.

---

# Executive summary: release 2026.12.2

19 December 2026. The Docker database holds the new release. Local PostgreSQL 18 is ready to be synchronised, but that needs the owner's password.

## What changed

| | 2026.12.1 | 2026.12.2 |
|---|---|---|
| Places | 4,727 | 6,243 |
| Categories in use | 29 | 50 |
| Statements with a source and status (claims) | 431 | 3,696 |
| Essential services (pharmacies, hospitals, toilets, police, luggage storage) | 6 | 508 |
| Stations, stops, airport | 0 | 273 |
| Places with wheelchair information | 128 | 976 |
| Worship places with a stated religion | 20.3% | 99.6% |
| Places with the correct municipality instead of "Torino" | 0 | 658 |
| Dated events, prices and schedules | 0 | 37 |

1,516 places are new. 2,481 existing places gained a correction or a statement. No place was deleted.

## Where completeness did not improve much

| Filled, the same 4,727 places | Before | After |
|---|---|---|
| Address | 41.0% | 41.5% |
| Description | 30.8% | 31.2% |
| Opening hours | 25.1% | 26.4% |
| Website | 19.0% | 19.9% |

Over all 6,243 places these figures are slightly lower than before (40.7, 25.0, 24.5 and 18.1%), because many new records are tram stops and toilets. Values were left empty when no source stated them. Nothing was generated to fill gaps.

## Halal and worship

- Halal: 1 restaurant states it for its whole menu on its own website, 1 for its chicken only, and 5 are reported by third parties. 12 places are marked as not halal and 9 leads stay unknown. **No restaurant has a certificate from a named halal certifier.**
- Kosher: 5 places are listed by the Jewish Community of Turin, which supervises them.
- Worship: 268 churches, 5 mosques, 2 Buddhist temples, 1 synagogue. No Hindu temple or gurdwara was found with a reliable source. Opening hours exist for only 1.1% of worship places.

## Quality checks

47 of 57 Great Expectations checks pass. All blocking checks pass. The 10 others describe known gaps. These checks prove form, consistency and provenance. They do not prove that a fact is true.

## What each kind of information means

- **Checked one by one by Claude against the cited page:** the facts in `scripts/enrichment/curated.py` (kosher list, Bismillah, Buddhist centres, tourist offices, luggage storage, card prices, exhibitions).
- **Read automatically from official websites:** vegetarian, vegan, gluten-free and wheelchair statements, some opening hours and addresses. Not checked one by one.
- **Reported by OpenStreetMap volunteers:** everything else, shown as `third_party_reported`. Half of these records were last edited more than 623 days ago.
- **Unknown:** every empty field.

## Open decisions

1. 27 places may be closed and 21 now show another business in the source. They are still listed. See `unresolved_review_queue.csv`, priority P1.
2. Permission from Turismo Torino before its facts go into a public dataset.

## Known gaps

Walking routes, prayer times, live departures, prices for most museums, descriptions and opening hours for most places. Photos stay at 109. Semantic search is not ready: no embeddings were built, as instructed.
