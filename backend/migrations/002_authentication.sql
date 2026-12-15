BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS
    idx_users_email_normalized
ON public.users (
    LOWER(TRIM(email))
);

COMMIT;