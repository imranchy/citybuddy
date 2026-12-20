-- TorinoBuddy halal verification. Read-only. Works on PostgreSQL 16 (Docker) and 18 (local).
-- Select one query at a time in pgAdmin and press F5. Expected values are those of release 2026.12.12.
-- A kebab or Turkish place without a claim is a candidate (query 4). It is not a halal place.

-- 1. Halal claims per status. Expected: business_confirmed 5, partial 3, third_party_reported 5, explicitly_negative 4. No certified row.
SELECT status, count(*) AS claims, count(DISTINCT place_id) AS places
FROM place_claims WHERE claim_type = 'diet_halal' GROUP BY status ORDER BY status;

-- 2. Every place with halal evidence: status, scope and alcohol are separate facts.
SELECT p.name, p.address, p.category, h.claim_value AS halal, h.status, h.source, h.source_url, h.evidence_excerpt, h.observed_at,
       (SELECT string_agg(DISTINCT s.claim_value, ' | ') FROM place_claims s WHERE s.place_id = p.id AND s.claim_type = 'halal_menu_scope') AS menu_scope,
       (SELECT string_agg(DISTINCT a.claim_value, ' | ') FROM place_claims a WHERE a.place_id = p.id AND a.claim_type = 'alcohol') AS alcohol,
       'halal' = ANY(p.dietary_options) AS shown_by_halal_filter
FROM place_claims h JOIN places p ON p.id = h.place_id
WHERE h.claim_type = 'diet_halal' ORDER BY h.status, p.name, p.address;

-- 3. One class per place: the strongest supported statement. A yes and a no together give "conflicting".
WITH halal AS (
    SELECT place_id, array_agg(status::text) AS statuses FROM place_claims WHERE claim_type = 'diet_halal' GROUP BY place_id
), classed AS (
    SELECT place_id, CASE
        WHEN 'conflicting' = ANY(statuses) OR ('explicitly_negative' = ANY(statuses) AND statuses && ARRAY['certified', 'business_confirmed', 'partial', 'third_party_reported']) THEN 'conflicting'
        WHEN 'explicitly_negative' = ANY(statuses) THEN 'explicit_negative'
        WHEN 'partial' = ANY(statuses) THEN 'partial'
        WHEN 'certified' = ANY(statuses) THEN 'certified_halal'
        WHEN 'business_confirmed' = ANY(statuses) THEN 'business_confirmed'
        WHEN 'third_party_reported' = ANY(statuses) THEN 'third_party_reported'
        ELSE 'unknown' END AS class FROM halal
)
SELECT class, count(*) AS places, string_agg(p.name, ', ' ORDER BY p.name) AS names
FROM classed JOIN places p ON p.id = classed.place_id GROUP BY class ORDER BY class;

-- 4. Candidates: kebab, Turkish or similar by name, description or cuisine, and no halal claim. Expected: 31 rows.
SELECT p.source, p.source_id, p.name, p.address, p.category, p.opening_hours, p.website,
       (SELECT string_agg(c.claim_value, '; ') FROM place_claims c WHERE c.place_id = p.id AND c.claim_type = 'cuisine') AS cuisine
FROM places p
WHERE p.category IN ('restaurant', 'cafe', 'bar', 'pub', 'fast_food', 'bakery', 'local_specialty_shop')
  AND concat_ws(' ', p.name, p.description, (SELECT string_agg(c.claim_value, ' ') FROM place_claims c WHERE c.place_id = p.id AND c.claim_type = 'cuisine'))
      ~* 'keba[bp]|d[oö]ner|shawarma|shoarma|shaorma|turk|turc|istanbul|anatolia|falafel|\marab\M|egyptian|lebanese|syrian|palestinian|iraqi'
  AND NOT EXISTS (SELECT 1 FROM place_claims h WHERE h.place_id = p.id AND h.claim_type = 'diet_halal')
ORDER BY p.name, p.address;

-- 5. Must return no row: a place shown by the halal filter without a full positive claim.
SELECT p.name, p.address FROM places p
WHERE 'halal' = ANY(p.dietary_options)
  AND NOT EXISTS (SELECT 1 FROM place_claims h WHERE h.place_id = p.id AND h.claim_type = 'diet_halal' AND h.claim_value = 'yes');

-- 6. Must return no row: a partial, negative or conflicting place that the halal filter shows.
SELECT p.name, h.status FROM places p JOIN place_claims h ON h.place_id = p.id AND h.claim_type = 'diet_halal'
WHERE 'halal' = ANY(p.dietary_options) AND h.status IN ('partial', 'explicitly_negative', 'conflicting');

-- 7. Must return no row: a halal claim without a source address, evidence date, or (for a certificate) a named verifier.
SELECT p.name, h.status, h.source FROM place_claims h JOIN places p ON p.id = h.place_id
WHERE h.claim_type = 'diet_halal' AND (h.source_url IS NULL OR h.observed_at IS NULL OR (h.status = 'certified' AND h.verified_by IS NULL));

-- 8. Places added by this release.
SELECT p.name, p.address, round(ST_Y(p.location::geometry)::numeric, 5) AS latitude, round(ST_X(p.location::geometry)::numeric, 5) AS longitude, p.opening_hours, p.website
FROM places p WHERE (p.source, p.source_id) IN (('osm', 'node/7042172941'), ('official_website', 'belchicken.com/torino'),
    ('official_website', 'bullychicken.it/giordano'), ('official_website', 'bullychicken.it/respighi')) ORDER BY p.name;

-- 9. Totals. Compare both databases. Expected: 1820 places.
SELECT (SELECT count(*) FROM places) AS places, (SELECT count(*) FROM place_claims) AS claims, (SELECT count(*) FROM place_sources) AS sources,
       (SELECT count(*) FROM place_categories) AS categories, (SELECT count(*) FROM place_images) AS images;
