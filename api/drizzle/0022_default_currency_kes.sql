ALTER TABLE "profiles" ALTER COLUMN "salary_currency" SET DEFAULT 'KES';-->statement-breakpoint
ALTER TABLE "jobs" ALTER COLUMN "salary_currency" SET DEFAULT 'KES';-->statement-breakpoint
UPDATE "profiles" SET "salary_currency" = 'KES' WHERE "salary_currency" = 'USD' AND "salary_min" IS NULL AND "salary_max" IS NULL;
