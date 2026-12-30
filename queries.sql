-- Tomorrow's schedule by technician
SELECT t.name AS technician, s.slot, c.name AS customer, s.status, s.reason
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN customers c ON c.id = s.customer_id
WHERE s.visit_date = DATE '2026-12-30'
ORDER BY t.name, s.slot;
