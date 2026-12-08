#!/usr/bin/env bash
# Hard-delete listed test users from ibistroDB, spectacularDb, and nuna_db.
# Intended for the test VPS only (Docker service: nuna-db).
# Preserves catalogs and admin@treex.com.mx.

set -euo pipefail

DB_CONTAINER="${DB_CONTAINER:-nuna-db}"
DB_USER="${DB_USER:-treexusr}"

EMAIL_LIST="'mavp90@hotmail.com','mavp9099@gmail.com','hola@treex.com.mx','sales@treex.com.mx','ibistro@treex.com.mx','ibistrotest@treex.com.mx','testibistro@treex.com.mx','test@ibistro.com','ibistrotest2@treex.com.mx'"

psql_db() {
  local db="$1"
  shift
  docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$db" -v ON_ERROR_STOP=1 "$@"
}

echo "==> Preview: nuna_db users"
psql_db nuna_db -c "
SELECT email, id
FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
ORDER BY email;
"

echo "==> Preview: nuna_customers"
psql_db nuna_db -c "
SELECT email, id AS customer_id, user_id, company_name
FROM nuna_customers
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
   OR user_id IN (
        SELECT id FROM \"user\"
        WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
      )
ORDER BY email;
"

echo "==> Preview: service_category count (must stay 38)"
psql_db ibistroDB -c "SELECT count(*) AS service_category_count FROM service_category;"

echo "==> Collect org ids (nuna user + customer ids)"
ORG_IDS=$(
  psql_db nuna_db -At -c "
SELECT id::text FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
UNION
SELECT id::text FROM nuna_customers
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
   OR user_id IN (
        SELECT id FROM \"user\"
        WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
      );
"
)
echo "$ORG_IDS"

ORG_IN_LIST=$(
  printf "%s\n" "$ORG_IDS" | awk 'NF { printf "%s'\''%s'\''", sep, $0; sep="," } END { if (sep=="") print "NULL" }'
)

echo "==> Preview: ibistroDB tenants matching those org ids"
psql_db ibistroDB -c "
SELECT id, nuna_org_id, slug, business_name
FROM tenant
WHERE nuna_org_id IN (${ORG_IN_LIST})
  AND nuna_org_id NOT IN ('master-catalog', 'mock-org')
ORDER BY business_name;
"

echo "==> Preview: spectacularDb users"
psql_db spectacularDb -c "
SELECT email, id, merchant_id, nuna_user_id
FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
ORDER BY email;
"

echo "==> [1/3] ibistroDB: DELETE matching tenants"
psql_db ibistroDB -c "
BEGIN;
SELECT count(*) AS tenants_to_delete
FROM tenant
WHERE nuna_org_id IN (${ORG_IN_LIST})
  AND nuna_org_id NOT IN ('master-catalog', 'mock-org');

DELETE FROM tenant
WHERE nuna_org_id IN (${ORG_IN_LIST})
  AND nuna_org_id NOT IN ('master-catalog', 'mock-org');

SELECT count(*) AS service_category_after FROM service_category;
COMMIT;
"

echo "==> [2/3] spectacularDb: DELETE users then merchants"
psql_db spectacularDb -c "
BEGIN;
CREATE TEMP TABLE tmp_merchants AS
SELECT DISTINCT merchant_id
FROM \"user\"
WHERE merchant_id IS NOT NULL
  AND lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x);

DELETE FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x);

DELETE FROM merchants
WHERE id IN (SELECT merchant_id FROM tmp_merchants);

SELECT count(*) AS spectacular_users_left
FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x);
COMMIT;
"

echo "==> [3/3] nuna_db: DELETE blockers, customers, users"
psql_db nuna_db -c "
BEGIN;
CREATE TEMP TABLE tmp_users AS
SELECT id, email
FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
  AND lower(email) <> 'admin@treex.com.mx';

CREATE TEMP TABLE tmp_customers AS
SELECT id, email, user_id
FROM nuna_customers
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
   OR user_id IN (SELECT id FROM tmp_users);

DELETE FROM campaigns
WHERE nuna_customer_id IN (SELECT id FROM tmp_customers);

DELETE FROM apify_tasks
WHERE nuna_customer_id IN (SELECT id FROM tmp_customers);

DELETE FROM nuna_customers
WHERE id IN (SELECT id FROM tmp_customers);

DELETE FROM \"user\"
WHERE id IN (SELECT id FROM tmp_users);

SELECT
  (SELECT count(*) FROM \"user\" WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)) AS users_left,
  (SELECT count(*) FROM nuna_customers WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)) AS customers_left;
COMMIT;
"

echo "==> After: ibistro tenants"
psql_db ibistroDB -c "
SELECT id, nuna_org_id, slug, business_name
FROM tenant
WHERE nuna_org_id IN (${ORG_IN_LIST});
"

echo "==> After: service_category count"
psql_db ibistroDB -c "SELECT count(*) AS service_category_count FROM service_category;"

echo "==> After: nuna users for target emails"
psql_db nuna_db -c "
SELECT email FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
ORDER BY 1;
"

echo "==> After: spectacular users for target emails"
psql_db spectacularDb -c "
SELECT email FROM \"user\"
WHERE lower(email) IN (SELECT lower(x) FROM unnest(ARRAY[${EMAIL_LIST}]::text[]) AS x)
ORDER BY 1;
"

echo "==> Cleanup finished."
