WITH history AS (
  SELECT user_id, CAST(month AS DATE) AS billing_month, mrr,
         LAG(mrr, 1, 0) OVER (PARTITION BY user_id ORDER BY month) previous_mrr
  FROM read_csv_auto('__DATA_DIR__/billing.csv')
), movements AS (
  SELECT billing_month,
    CASE WHEN previous_mrr = 0 AND mrr > 0 THEN mrr ELSE 0 END new_mrr,
    CASE WHEN previous_mrr > 0 AND mrr > previous_mrr THEN mrr - previous_mrr ELSE 0 END expansion_mrr,
    CASE WHEN mrr > 0 AND previous_mrr > mrr THEN previous_mrr - mrr ELSE 0 END contraction_mrr,
    CASE WHEN previous_mrr > 0 AND mrr = 0 THEN previous_mrr ELSE 0 END churned_mrr,
    mrr
  FROM history
)
SELECT billing_month AS month, ROUND(SUM(new_mrr),2) new_mrr, ROUND(SUM(expansion_mrr),2) expansion_mrr,
       ROUND(SUM(contraction_mrr),2) contraction_mrr, ROUND(SUM(churned_mrr),2) churned_mrr,
       ROUND(SUM(mrr),2) net_mrr
FROM movements GROUP BY billing_month ORDER BY billing_month;
