CREATE CATALOG IF NOT EXISTS ravitej_travel COMMENT 'Ravitej demo: made-up flight and hotel booking data';
CREATE SCHEMA IF NOT EXISTS ravitej_travel.landing;
CREATE SCHEMA IF NOT EXISTS ravitej_travel.bronze;
CREATE SCHEMA IF NOT EXISTS ravitej_travel.silver;
CREATE SCHEMA IF NOT EXISTS ravitej_travel.metrics;
CREATE SCHEMA IF NOT EXISTS ravitej_travel.governance;
CREATE VOLUME IF NOT EXISTS ravitej_travel.landing.files;

CREATE OR REPLACE FUNCTION ravitej_travel.governance.mask_email(email STRING) RETURNS STRING
  RETURN IF(is_account_group_member('ravitej_pii_readers'), email, concat('***@', split_part(email, '@', 2)));

CREATE OR REPLACE FUNCTION ravitej_travel.governance.mask_phone(phone STRING) RETURNS STRING
  RETURN IF(is_account_group_member('ravitej_pii_readers'), phone, concat('*****', right(phone, 3)));

-- members of ravitej_india_only see Indian customers; everyone else sees all rows
CREATE OR REPLACE FUNCTION ravitej_travel.governance.country_filter(country STRING) RETURNS BOOLEAN
  RETURN IF(is_account_group_member('ravitej_india_only'), country = 'IN', TRUE);
