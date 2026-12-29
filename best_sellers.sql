SELECT dish,
       SUM(quantity) AS portions,
       SUM(quantity * price) AS revenue
FROM sales
GROUP BY dish
ORDER BY portions DESC, dish;
