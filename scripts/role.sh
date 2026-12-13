#!/bin/sh
set -eu
export APP_LOGIN="$(cat /run/db-key/app)"
psql --username postgres --dbname similarity -v ON_ERROR_STOP=1 <<'SQL'
\getenv login APP_LOGIN
CREATE ROLE similarity LOGIN PASSWORD :'login';
ALTER DATABASE similarity OWNER TO similarity;
REVOKE CONNECT ON DATABASE similarity FROM PUBLIC;
SQL
unset APP_LOGIN
