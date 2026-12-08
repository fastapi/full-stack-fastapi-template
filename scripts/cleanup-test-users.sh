#!/usr/bin/env bash
# Hard-delete listed test users from ibistroDB → spectacularDb → nuna_db.
# Run ON the test VPS (Docker service: nuna-db). Test only.
# Flow: collect UUIDs into temp tables → shell-held lists → per-DB TEMP + DELETE.
# Preserves catalogs and admin@treex.com.mx.

set -euo pipefail

DB_CONTAINER="${DB_CONTAINER:-nuna-db}"
DB_USER="${DB_USER:-treexusr}"

EMAIL_VALUES="
  ('mavp90@hotmail.com'),
  ('mavp9099@gmail.com'),
  ('hola@treex.com.mx'),
  ('sales@treex.com.mx'),
  ('ibistro@treex.com.mx'),
  ('ibistrotest@treex.com.mx'),
  ('testibistro@treex.com.mx'),
  ('test@ibistro.com'),
  ('ibistrotest2@treex.com.mx')
"

psql_db() {
  local db="$1"
  shift
  docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$db" -v ON_ERROR_STOP=1 "$@"
}

psql_db_quiet() {
  local db="$1"
  shift
  docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$db" -v ON_ERROR_STOP=1 -q "$@"
}

sql_escape_list() {
  # stdin: one id per line → 'id1','id2',... or empty → no rows (NULL sentinel skipped by callers)
  awk 'NF { printf "%s'\''%s'\''", sep, $0; sep="," }'
}

echo "==> Phase 0: collect UUIDs from nuna_db (temp tables + preview)"

psql_db nuna_db <<SQL
CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};

CREATE TEMP TABLE tmp_users AS
SELECT id, email
FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
  AND lower(email) <> 'admin@treex.com.mx';

CREATE TEMP TABLE tmp_customers AS
SELECT id, email, user_id
FROM nuna_customers
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
   OR user_id IN (SELECT id FROM tmp_users);

CREATE TEMP TABLE tmp_org_ids AS
SELECT id::text AS org_id FROM tmp_users
UNION
SELECT id::text FROM tmp_customers;

\\echo '--- target users ---'
SELECT email, id FROM tmp_users ORDER BY email;

\\echo '--- target customers ---'
SELECT email, id AS customer_id, user_id, company_name
FROM nuna_customers
WHERE id IN (SELECT id FROM tmp_customers)
ORDER BY email;

\\echo '--- org ids (user + customer) ---'
SELECT org_id FROM tmp_org_ids ORDER BY 1;
SQL

ORG_IDS=$(
  psql_db_quiet nuna_db -At <<SQL
CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};

CREATE TEMP TABLE tmp_users AS
SELECT id, email FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
  AND lower(email) <> 'admin@treex.com.mx';

CREATE TEMP TABLE tmp_customers AS
SELECT id, email, user_id FROM nuna_customers
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
   OR user_id IN (SELECT id FROM tmp_users);

SELECT id::text FROM tmp_users
UNION
SELECT id::text FROM tmp_customers;
SQL
)
# Keep only UUID-shaped lines (drop any residual psql chatter)
ORG_IDS=$(printf '%s\n' "$ORG_IDS" | grep -E '^[0-9a-fA-F-]{36}$' || true)

ORG_IN_LIST=$(printf '%s\n' "$ORG_IDS" | sql_escape_list)
if [[ -z "${ORG_IN_LIST}" ]]; then
  echo "==> No matching Nuna users/customers; nothing to delete in ibistro/nuna."
  ORG_IN_LIST=""
fi

echo "==> Captured org_ids:"
echo "${ORG_IDS:-<none>}"

echo "==> Phase 1: ibistroDB — TEMP org_ids → DELETE tenant"
if [[ -n "${ORG_IN_LIST}" ]]; then
  psql_db ibistroDB <<SQL
BEGIN;

CREATE TEMP TABLE tmp_org_ids (org_id text PRIMARY KEY);
INSERT INTO tmp_org_ids (org_id) VALUES
$(printf '%s\n' "$ORG_IDS" | awk 'NF { printf "%s('\''%s'\'')", sep, $0; sep=",\n" }');

\\echo '--- tenants to delete ---'
SELECT id, nuna_org_id, slug, business_name
FROM tenant
WHERE nuna_org_id IN (SELECT org_id FROM tmp_org_ids)
  AND nuna_org_id NOT IN ('master-catalog', 'mock-org')
ORDER BY business_name;

SELECT count(*) AS service_category_before FROM service_category;

DELETE FROM tenant
WHERE nuna_org_id IN (SELECT org_id FROM tmp_org_ids)
  AND nuna_org_id NOT IN ('master-catalog', 'mock-org');

SELECT count(*) AS service_category_after FROM service_category;

COMMIT;
SQL
else
  echo "Skipping ibistroDB (no org ids)."
fi

echo "==> Phase 2: spectacularDb — TEMP emails → DELETE users then merchants"
psql_db spectacularDb <<SQL
BEGIN;

CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};

\\echo '--- spectacular users to delete ---'
SELECT email, id, merchant_id, nuna_user_id
FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
ORDER BY email;

CREATE TEMP TABLE tmp_merchants AS
SELECT DISTINCT merchant_id
FROM "user"
WHERE merchant_id IS NOT NULL
  AND lower(email) IN (SELECT lower(email) FROM tmp_emails);

DELETE FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails);

DELETE FROM merchants
WHERE id IN (SELECT merchant_id FROM tmp_merchants);

SELECT count(*) AS spectacular_users_left
FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails);

COMMIT;
SQL

echo "==> Phase 3: nuna_db — TEMP users/customers → DELETE blockers, customers, users"
psql_db nuna_db <<SQL
BEGIN;

CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};

CREATE TEMP TABLE tmp_users AS
SELECT id, email
FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
  AND lower(email) <> 'admin@treex.com.mx';

CREATE TEMP TABLE tmp_customers AS
SELECT id, email, user_id
FROM nuna_customers
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
   OR user_id IN (SELECT id FROM tmp_users);

-- Child rows that block apify_tasks (NO ACTION)
DELETE FROM apifyrun
WHERE apify_task_id IN (
  SELECT id FROM apify_tasks
  WHERE nuna_customer_id IN (SELECT id FROM tmp_customers)
);

DELETE FROM campaigns
WHERE nuna_customer_id IN (SELECT id FROM tmp_customers);

DELETE FROM apify_tasks
WHERE nuna_customer_id IN (SELECT id FROM tmp_customers);

DELETE FROM nuna_customers
WHERE id IN (SELECT id FROM tmp_customers);

DELETE FROM "user"
WHERE id IN (SELECT id FROM tmp_users);

\\echo '--- verify nuna ---'
SELECT count(*) AS users_left
FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails);

SELECT count(*) AS customers_left
FROM nuna_customers
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails);

SELECT email FROM "user" WHERE lower(email) = 'admin@treex.com.mx';

COMMIT;
SQL

echo "==> After: ibistro tenants for captured org ids"
if [[ -n "${ORG_IN_LIST}" ]]; then
  psql_db ibistroDB -c "
SELECT id, nuna_org_id, slug, business_name
FROM tenant
WHERE nuna_org_id IN (${ORG_IN_LIST});
"
else
  echo "(none)"
fi

echo "==> After: service_category count"
psql_db ibistroDB -c "SELECT count(*) AS service_category_count FROM service_category;"

echo "==> After: nuna users for target emails"
psql_db nuna_db <<SQL
CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};
SELECT email FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
ORDER BY 1;
SQL

echo "==> After: spectacular users for target emails"
psql_db spectacularDb <<SQL
CREATE TEMP TABLE tmp_emails (email text PRIMARY KEY);
INSERT INTO tmp_emails (email) VALUES ${EMAIL_VALUES};
SELECT email FROM "user"
WHERE lower(email) IN (SELECT lower(email) FROM tmp_emails)
ORDER BY 1;
SQL

echo "==> Cleanup finished."
