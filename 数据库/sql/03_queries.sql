USE movie_industry_db;

-- 1. 查询所有电影的基础信息及出品公司
SELECT
    m.movie_code,
    m.title,
    m.release_year,
    m.duration_minutes,
    pc.name AS production_company,
    pc.city AS company_city
FROM movies AS m
JOIN production_companies AS pc
    ON m.production_company_id = pc.company_id
ORDER BY m.release_year DESC, m.title ASC;

-- 2. 查询某部电影的完整详情（类别、导演、演员角色、旁白数量）
SELECT
    m.movie_code,
    m.title,
    m.release_year,
    m.duration_minutes,
    pc.name AS production_company,
    GROUP_CONCAT(DISTINCT g.genre_name ORDER BY g.genre_name SEPARATOR ' / ') AS genres,
    GROUP_CONCAT(DISTINCT d.full_name ORDER BY d.full_name SEPARATOR ' / ') AS directors,
    COUNT(DISTINCT r.role_id) AS role_count,
    COUNT(DISTINCT n.narration_id) AS narration_count
FROM movies AS m
JOIN production_companies AS pc
    ON m.production_company_id = pc.company_id
LEFT JOIN movie_genres AS mg
    ON m.movie_id = mg.movie_id
LEFT JOIN genres AS g
    ON mg.genre_id = g.genre_id
LEFT JOIN movie_directors AS md
    ON m.movie_id = md.movie_id
LEFT JOIN directors AS d
    ON md.director_id = d.director_id
LEFT JOIN roles AS r
    ON m.movie_id = r.movie_id
LEFT JOIN narrations AS n
    ON m.movie_id = n.movie_id
WHERE m.movie_code = 'MOV001'
GROUP BY
    m.movie_code,
    m.title,
    m.release_year,
    m.duration_minutes,
    pc.name;

-- 3. 查询某位演员参演过的电影及其角色
SELECT
    a.full_name AS actor_name,
    m.title AS movie_title,
    r.role_name,
    r.billing_order
FROM roles AS r
JOIN actors AS a
    ON r.actor_id = a.actor_id
JOIN movies AS m
    ON r.movie_id = m.movie_id
WHERE a.full_name = 'Leonardo DiCaprio'
ORDER BY m.release_year DESC, r.billing_order ASC;

-- 4. 查询某位导演执导的电影
SELECT
    d.full_name AS director_name,
    m.title AS movie_title,
    m.release_year
FROM movie_directors AS md
JOIN directors AS d
    ON md.director_id = d.director_id
JOIN movies AS m
    ON md.movie_id = m.movie_id
WHERE d.full_name = 'Christopher Nolan'
ORDER BY m.release_year ASC;

-- 5. 按类别查询电影
SELECT
    g.genre_name,
    m.title,
    m.release_year
FROM movie_genres AS mg
JOIN genres AS g
    ON mg.genre_id = g.genre_id
JOIN movies AS m
    ON mg.movie_id = m.movie_id
WHERE g.genre_name = '科幻'
ORDER BY m.release_year DESC;

-- 6. 查询某家出品公司出品的电影列表
SELECT
    pc.name AS company_name,
    m.title,
    m.release_year,
    m.duration_minutes
FROM movies AS m
JOIN production_companies AS pc
    ON m.production_company_id = pc.company_id
WHERE pc.company_code = 'PC001'
ORDER BY m.release_year ASC;

-- 7. 查询某部电影的演员表
SELECT
    m.title,
    a.full_name AS actor_name,
    r.role_name,
    r.billing_order
FROM roles AS r
JOIN movies AS m
    ON r.movie_id = m.movie_id
JOIN actors AS a
    ON r.actor_id = a.actor_id
WHERE m.movie_code = 'MOV004'
ORDER BY r.billing_order ASC, a.full_name ASC;

-- 8. 查询某部电影的旁白内容
SELECT
    m.title,
    n.sequence_no,
    a.full_name AS narrator,
    n.content
FROM narrations AS n
JOIN movies AS m
    ON n.movie_id = m.movie_id
JOIN actors AS a
    ON n.actor_id = a.actor_id
WHERE m.movie_code = 'MOV001'
ORDER BY n.sequence_no ASC;

-- 以下增删改语句放在事务中，便于展示后回滚
START TRANSACTION;

-- 9. 新增一条电影类别关联示例
INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies AS m
JOIN genres AS g
    ON g.genre_name = '剧情'
WHERE m.movie_code = 'MOV004'
  AND NOT EXISTS (
      SELECT 1
      FROM movie_genres AS x
      WHERE x.movie_id = m.movie_id
        AND x.genre_id = g.genre_id
  );

-- 10. 修改电影时长示例
UPDATE movies
SET duration_minutes = 150
WHERE movie_code = 'MOV001';

-- 11. 删除某条旁白示例
DELETE FROM narrations
WHERE movie_id = (SELECT movie_id FROM movies WHERE movie_code = 'MOV001')
  AND sequence_no = 2;

-- 12. 恢复第 11 条删除的演示数据
INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 2, '越往下潜入梦境，时间与风险都会成倍放大。'
FROM movies AS m
JOIN actors AS a
    ON a.full_name = 'Joseph Gordon-Levitt'
WHERE m.movie_code = 'MOV001'
  AND NOT EXISTS (
      SELECT 1
      FROM narrations AS n
      WHERE n.movie_id = m.movie_id
        AND n.sequence_no = 2
  );

ROLLBACK;
