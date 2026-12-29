SELECT w.cohort_qtr, COUNT(DISTINCT e.workspace_id) * 1.0 / COUNT(DISTINCT w.workspace_id)
FROM workspaces w
INNER JOIN events e ON w.workspace_id = e.workspace_id
WHERE w.signup_date <= CURRENT_DATE
  AND e.event_date >= w.signup_date + INTERVAL '28 days'
GROUP BY 1;
