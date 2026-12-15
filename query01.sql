SELECT
    e.EmployeeId,
    e.FirstName,
    e.LastName,
    COUNT(c.CustomerId) AS nombre_clients
FROM Employee AS e
LEFT JOIN Customer AS c
    ON c.SupportRepId = e.EmployeeId
GROUP BY
    e.EmployeeId,
    e.FirstName,
    e.LastName
ORDER BY
    e.LastName,
    e.FirstName;
