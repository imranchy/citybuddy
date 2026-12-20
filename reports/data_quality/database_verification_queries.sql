-- TorinoBuddy database verification. Read-only. Works on PostgreSQL 16 (Docker) and 18 (local).
--
-- How to use it in pgAdmin:
--   1. Right-click Servers > Register > Server.
--   2. General tab, Name: TorinoBuddy Docker.
--   3. Connection tab, Host: 127.0.0.1, Port: 5433, Maintenance database: citybuddy.
--      Use the user name and password from your own backend/.env file. Never share them.
--   4. Open the citybuddy database, then Tools > Query Tool, and open this file.
--   5. Select ONE query and press F5. pgAdmin shows only the last result when you run the whole file.
-- For the local server use port 5432. Run the same query on both and compare the results.
-- Expected values are those of release 2026.12.2.

-- 1. Which database is this?
SELECT current_database() AS database, inet_server_port() AS server_port, current_setting('server_version') AS version;
-- Docker shows port 5432 here because that is its port inside the container.

-- 2. Extensions. Both postgis and vector must be listed.
SELECT extname, extversion FROM pg_extension ORDER BY extname;

-- 3. Data release. The newest row must be 2026.12.2 with status "applied".
SELECT version, status, approved_by, applied_at FROM dataset_releases ORDER BY applied_at DESC;

-- 4. Migration revision. Expected: 8a4f1c63d2e7.
SELECT version_num FROM alembic_version;

-- 5. Tables and their number of columns.
SELECT t.table_name, count(c.column_name) AS columns
FROM information_schema.tables t JOIN information_schema.columns c USING (table_schema, table_name)
WHERE t.table_schema = 'public' AND t.table_type = 'BASE TABLE' AND t.table_name <> 'spatial_ref_sys'
GROUP BY 1 ORDER BY 1;

-- 6. Totals. Expected: 6243 places, 7558 category links, 6511 sources, 3696 claims, 109 images, 37 dated items.
SELECT (SELECT count(*) FROM places) AS places, (SELECT count(*) FROM place_categories) AS category_links,
       (SELECT count(*) FROM place_sources) AS sources, (SELECT count(*) FROM place_claims) AS claims,
       (SELECT count(*) FROM place_images) AS images, (SELECT count(*) FROM visitor_information) AS dated_items;

-- 7. Places per category.
SELECT t.parent_key AS category_group, p.category, count(*) AS places
FROM places p JOIN tourism_categories t ON t.key = p.category GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- 8. How complete is each category? Percentages of filled fields. Low numbers are known gaps, not errors.
SELECT category, count(*) AS places,
       round(100.0 * count(*) FILTER (WHERE address IS NOT NULL AND address <> 'Address unavailable') / count(*)) AS address_pct,
       round(100.0 * count(description) / count(*)) AS description_pct,
       round(100.0 * count(opening_hours) / count(*)) AS hours_pct,
       round(100.0 * count(website) / count(*)) AS website_pct
FROM places GROUP BY 1 ORDER BY 2 DESC;

-- 9. Places without a description.
SELECT id, name, category FROM places WHERE description IS NULL ORDER BY category, name LIMIT 200;

-- 10. Places without an address.
SELECT id, name, category FROM places WHERE address IS NULL OR address = 'Address unavailable' ORDER BY category, name LIMIT 200;

-- 11. Places without a website.
SELECT id, name, category FROM places WHERE website IS NULL ORDER BY category, name LIMIT 200;

-- 12. Places without opening hours, where visitors expect them.
SELECT id, name, category FROM places
WHERE opening_hours IS NULL AND category IN ('museum', 'gallery', 'restaurant', 'pharmacy', 'library', 'cinema') ORDER BY category, name LIMIT 200;

-- 13. Possible duplicates: same name and category within 100 metres.
-- A row here needs a look. Branches of one chain can be real separate places.
SELECT a.name, a.category, a.id AS first_id, b.id AS second_id, round(ST_Distance(a.location, b.location)) AS metres
FROM places a JOIN places b ON a.id < b.id AND lower(a.name) = lower(b.name) AND a.category = b.category AND ST_DWithin(a.location, b.location, 100)
ORDER BY metres, a.name;

-- 14. Dietary information by topic and evidence status.
SELECT claim_type, claim_value, status, count(*) AS statements FROM place_claims WHERE claim_type LIKE 'diet\_%' GROUP BY 1, 2, 3 ORDER BY 1, 4 DESC;

-- 15. Halal status. "third_party_reported" is not a confirmation by the business.
SELECT status, claim_value, count(*) AS places FROM place_claims WHERE claim_type = 'diet_halal' GROUP BY 1, 2 ORDER BY 1;

-- 16. Halal confirmed by the business itself or by a certifier, with the evidence.
SELECT p.name, p.address, c.claim_value, c.status, c.verified_by, c.evidence_excerpt, c.source_url
FROM place_claims c JOIN places p ON p.id = c.place_id
WHERE c.claim_type = 'diet_halal' AND c.claim_value <> 'no' AND c.status IN ('certified', 'business_confirmed', 'partial') ORDER BY c.status, p.name;

-- 17. Places of worship by religion. "not stated" means the source does not say it.
SELECT p.category, coalesce(c.claim_value, 'not stated') AS religion, count(*) AS places
FROM places p JOIN tourism_categories t ON t.key = p.category
LEFT JOIN place_claims c ON c.place_id = p.id AND c.claim_type = 'religion'
WHERE t.parent_key = 'places_of_worship' GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- 18. Geographic validity. Expected: 0 outside Greater Turin, 0 without a position.
SELECT count(*) FILTER (WHERE NOT ST_Covers(ST_MakeEnvelope(7.3, 44.8, 8.0, 45.3, 4326), location::geometry)) AS outside,
       count(*) FILTER (WHERE location IS NULL) AS without_position FROM places;

-- 19. Municipalities. Most places are in Torino; the others are real neighbouring municipalities.
SELECT city, count(*) FROM places GROUP BY 1 ORDER BY 2 DESC;

-- 20. Where does the data come from? Every place needs a licensed source. Expected: second query returns 0.
SELECT source, license, count(*) FROM place_sources GROUP BY 1, 2 ORDER BY 3 DESC;
SELECT count(*) AS places_without_licensed_source FROM places p WHERE NOT EXISTS
    (SELECT 1 FROM place_sources s WHERE s.place_id = p.id AND s.license IS NOT NULL AND s.attribution IS NOT NULL);

-- 21. Evidence status of all claims.
SELECT status, count(*) AS claims, count(verified_by) AS with_named_verifier, count(source_url) AS with_link FROM place_claims GROUP BY 1 ORDER BY 2 DESC;

-- 22. How fresh are the source records?
SELECT date_part('year', source_timestamp) AS last_source_edit, count(*) FROM place_sources GROUP BY 1 ORDER BY 1 DESC NULLS LAST;

-- 23. Dated information. "expired" items must not be shown to visitors.
SELECT kind, title, valid_from, valid_to, check_again_after, (valid_to < current_date OR check_again_after < current_date) AS expired, source_url
FROM visitor_information ORDER BY expired, kind, valid_from;

-- 24. Integrity. Every number must be 0.
SELECT 'duplicate source ids' AS check_name, count(*) AS problems FROM (SELECT 1 FROM places GROUP BY source, source_id HAVING count(*) > 1) d
UNION ALL SELECT 'unknown category', count(*) FROM places p LEFT JOIN tourism_categories t ON t.key = p.category WHERE t.key IS NULL
UNION ALL SELECT 'main category not linked', count(*) FROM places p WHERE NOT EXISTS
    (SELECT 1 FROM place_categories c WHERE c.place_id = p.id AND c.is_primary AND c.category_key = p.category)
UNION ALL SELECT 'claims without a place', count(*) FROM place_claims c LEFT JOIN places p ON p.id = c.place_id WHERE p.id IS NULL
UNION ALL SELECT 'sources without a place', count(*) FROM place_sources s LEFT JOIN places p ON p.id = s.place_id WHERE p.id IS NULL
UNION ALL SELECT 'images without a place', count(*) FROM place_images i LEFT JOIN places p ON p.id = i.place_id WHERE p.id IS NULL
UNION ALL SELECT 'certified without a verifier', count(*) FROM place_claims WHERE status = 'certified' AND (verified_by IS NULL OR source_url IS NULL)
UNION ALL SELECT 'unsafe website address', count(*) FROM places WHERE website IS NOT NULL AND website !~* '^https?://'
UNION ALL SELECT 'empty text instead of no value', count(*) FROM places WHERE '' IN (name, description, address, opening_hours, website, operator)
UNION ALL SELECT 'dated item without a check date', count(*) FROM visitor_information WHERE check_again_after IS NULL;

-- 25. Main data-quality figures in one row, in percent.
SELECT count(*) AS places,
       round(100.0 * count(*) FILTER (WHERE address <> 'Address unavailable') / count(*), 1) AS address,
       round(100.0 * count(description) / count(*), 1) AS description, round(100.0 * count(opening_hours) / count(*), 1) AS opening_hours,
       round(100.0 * count(website) / count(*), 1) AS website FROM places;

-- 26. Semantic search is NOT ready. Expected: 0 rows of evidence, because no embeddings were built.
SELECT count(*) AS evidence_rows FROM place_evidence;

-- 27. Fingerprints. Run on Docker and on PostgreSQL 18: equal text means equal content. Row ids are ignored.
SELECT 'places' AS content, count(*) AS rows, md5(string_agg(line, '' ORDER BY line COLLATE "C")) AS fingerprint FROM
    (SELECT concat_ws('|', source, source_id, name, category, coalesce(description, '-'), address, city, coalesce(opening_hours, '-'), coalesce(website, '-'),
     coalesce(operator, '-'), (SELECT string_agg(d, ',' ORDER BY d COLLATE "C") FROM unnest(dietary_options) d), round(ST_Y(location::geometry)::numeric, 6), round(ST_X(location::geometry)::numeric, 6)) AS line FROM places) a
UNION ALL SELECT 'claims', count(*), md5(string_agg(line, '' ORDER BY line COLLATE "C")) FROM
    (SELECT concat_ws('|', p.source, p.source_id, c.claim_type, c.claim_value, c.status, c.source, c.source_ref, coalesce(c.verified_by, '-')) AS line FROM place_claims c JOIN places p ON p.id = c.place_id) b
UNION ALL SELECT 'sources', count(*), md5(string_agg(line, '' ORDER BY line COLLATE "C")) FROM
    (SELECT concat_ws('|', p.source, p.source_id, s.source, s.source_id, coalesce(s.license, '-')) AS line FROM place_sources s JOIN places p ON p.id = s.place_id) c
UNION ALL SELECT 'category links', count(*), md5(string_agg(line, '' ORDER BY line COLLATE "C")) FROM
    (SELECT concat_ws('|', p.source, p.source_id, c.category_key, c.is_primary) AS line FROM place_categories c JOIN places p ON p.id = c.place_id) d
UNION ALL SELECT 'dated items', count(*), md5(string_agg(line, '' ORDER BY line COLLATE "C")) FROM
    (SELECT concat_ws('|', source, source_ref, kind, title, valid_from, valid_to, check_again_after) AS line FROM visitor_information) e;
