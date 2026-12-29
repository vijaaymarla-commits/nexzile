SELECT DATE_TRUNC('quarter', p.payment_date) AS qtr, SUM(p.amount) AS revenue
FROM payments p
INNER JOIN workspaces w ON p.workspace_id = w.workspace_id
WHERE p.status = 'succeeded'
GROUP BY 1;
