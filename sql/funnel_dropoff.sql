WITH reached AS (
 SELECT user_id,
   MAX(event_name='signup') signup,
   MAX(event_name='onboarding_step_1') step_1,
   MAX(event_name='onboarding_step_2') step_2,
   MAX(event_name='onboarding_step_3') step_3,
   MAX(event_name='onboarding_step_4') step_4,
   MAX(event_name='onboarding_step_5') step_5
 FROM read_csv_auto('__DATA_DIR__/events.csv') GROUP BY 1
), funnel AS (
 SELECT * FROM (VALUES
   (1,'Signup',(SELECT SUM(signup::INT) FROM reached)),
   (2,'Onboarding step 1',(SELECT SUM(step_1::INT) FROM reached)),
   (3,'Onboarding step 2',(SELECT SUM(step_2::INT) FROM reached)),
   (4,'Onboarding step 3',(SELECT SUM(step_3::INT) FROM reached)),
   (5,'Onboarding step 4',(SELECT SUM(step_4::INT) FROM reached)),
   (6,'Onboarding step 5',(SELECT SUM(step_5::INT) FROM reached))
 ) t(step_order, step, users)
)
SELECT *, ROUND(1-users::DOUBLE/FIRST_VALUE(users) OVER(ORDER BY step_order),4) cumulative_dropoff
FROM funnel ORDER BY step_order;
