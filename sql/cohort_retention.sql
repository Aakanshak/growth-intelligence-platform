WITH users AS (
  SELECT user_id, DATE_TRUNC('month', signup_date)::DATE cohort_month
  FROM read_csv_auto('__DATA_DIR__/users.csv')
), sizes AS (
  SELECT cohort_month, COUNT(*) cohort_size FROM users GROUP BY cohort_month
), activity AS (
  SELECT u.cohort_month,
         DATE_DIFF('month', u.cohort_month, CAST(b.month AS DATE)) month_number,
         COUNT(DISTINCT CASE WHEN b.status <> 'churned' THEN b.user_id END) retained_users
  FROM read_csv_auto('__DATA_DIR__/billing.csv') b JOIN users u USING(user_id)
  GROUP BY u.cohort_month, month_number
)
SELECT a.cohort_month, a.month_number, a.retained_users, s.cohort_size,
       ROUND(a.retained_users::DOUBLE/s.cohort_size,4) retention_rate
FROM activity a JOIN sizes s USING(cohort_month)
ORDER BY a.cohort_month,a.month_number;
