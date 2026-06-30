USE movie_industry_db;

-- 默认管理员 admin / admin123 （登录后请尽快修改密码）
INSERT INTO accounts (username, password_hash, role) VALUES (
    'admin',
    'scrypt:32768:8:1$kTSul3SGMI1zQm0B$dcec3e0edb741bc208c15713014944a9fe35fe223722e3c1c135672a413e03456967f10c61d92e4b881771963515ea1e83b55856b62800effe04fd02a9ea0d5d',
    'admin'
);

INSERT INTO production_companies (company_code, name, city) VALUES
('PC001', 'Warner Bros.', 'Burbank'),
('PC002', 'Studio Ghibli', 'Koganei'),
('PC003', 'China Film Group', 'Beijing');

INSERT INTO genres (genre_name) VALUES
('科幻'),
('动作'),
('剧情'),
('动画'),
('冒险'),
('奇幻');

INSERT INTO directors (full_name, birth_date) VALUES
('Christopher Nolan', '1970-07-30'),
('Hayao Miyazaki', '1941-01-05'),
('Frant Gwo', '1980-10-15');

INSERT INTO actors (full_name, birth_date) VALUES
('Leonardo DiCaprio', '1974-11-11'),
('Joseph Gordon-Levitt', '1981-02-17'),
('Elliot Page', '1987-02-21'),
('Matthew McConaughey', '1969-11-04'),
('Anne Hathaway', '1982-11-12'),
('Daveigh Chase', '1990-07-24'),
('Bunta Sugawara', '1933-08-16'),
('Qu Chuxiao', '1994-12-15'),
('Wu Jing', '1974-04-03'),
('Li Guangjie', '1981-04-23');

INSERT INTO movies (
    movie_code,
    title,
    release_year,
    duration_minutes,
    production_company_id,
    synopsis,
    poster_url
) VALUES
(
    'MOV001',
    'Inception',
    2010,
    148,
    (SELECT company_id FROM production_companies WHERE company_code = 'PC001'),
    '一支专业团队通过共享梦境技术执行高风险任务，并在多层梦境中完成意识植入。',
    NULL
),
(
    'MOV002',
    'Interstellar',
    2014,
    169,
    (SELECT company_id FROM production_companies WHERE company_code = 'PC001'),
    '当地球生态不断恶化时，一组宇航员踏上穿越虫洞寻找新家园的旅程。',
    NULL
),
(
    'MOV003',
    '千与千寻',
    2001,
    125,
    (SELECT company_id FROM production_companies WHERE company_code = 'PC002'),
    '少女误入神灵世界后，为拯救家人并找回自我而不断成长。',
    NULL
),
(
    'MOV004',
    '流浪地球',
    2019,
    125,
    (SELECT company_id FROM production_companies WHERE company_code = 'PC003'),
    '太阳即将毁灭，人类试图推动地球离开太阳系并在危机中求生。',
    NULL
);

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '科幻'
WHERE m.movie_code = 'MOV001';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '动作'
WHERE m.movie_code = 'MOV001';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '科幻'
WHERE m.movie_code = 'MOV002';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '剧情'
WHERE m.movie_code = 'MOV002';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '冒险'
WHERE m.movie_code = 'MOV002';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '动画'
WHERE m.movie_code = 'MOV003';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '奇幻'
WHERE m.movie_code = 'MOV003';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '冒险'
WHERE m.movie_code = 'MOV003';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '科幻'
WHERE m.movie_code = 'MOV004';

INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM movies m
JOIN genres g ON g.genre_name = '冒险'
WHERE m.movie_code = 'MOV004';

INSERT INTO movie_directors (movie_id, director_id)
SELECT m.movie_id, d.director_id
FROM movies m
JOIN directors d ON d.full_name = 'Christopher Nolan'
WHERE m.movie_code = 'MOV001';

INSERT INTO movie_directors (movie_id, director_id)
SELECT m.movie_id, d.director_id
FROM movies m
JOIN directors d ON d.full_name = 'Christopher Nolan'
WHERE m.movie_code = 'MOV002';

INSERT INTO movie_directors (movie_id, director_id)
SELECT m.movie_id, d.director_id
FROM movies m
JOIN directors d ON d.full_name = 'Hayao Miyazaki'
WHERE m.movie_code = 'MOV003';

INSERT INTO movie_directors (movie_id, director_id)
SELECT m.movie_id, d.director_id
FROM movies m
JOIN directors d ON d.full_name = 'Frant Gwo'
WHERE m.movie_code = 'MOV004';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Cobb', 1
FROM movies m
JOIN actors a ON a.full_name = 'Leonardo DiCaprio'
WHERE m.movie_code = 'MOV001';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Arthur', 2
FROM movies m
JOIN actors a ON a.full_name = 'Joseph Gordon-Levitt'
WHERE m.movie_code = 'MOV001';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Ariadne', 3
FROM movies m
JOIN actors a ON a.full_name = 'Elliot Page'
WHERE m.movie_code = 'MOV001';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Cooper', 1
FROM movies m
JOIN actors a ON a.full_name = 'Matthew McConaughey'
WHERE m.movie_code = 'MOV002';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Amelia Brand', 2
FROM movies m
JOIN actors a ON a.full_name = 'Anne Hathaway'
WHERE m.movie_code = 'MOV002';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Chihiro Ogino', 1
FROM movies m
JOIN actors a ON a.full_name = 'Daveigh Chase'
WHERE m.movie_code = 'MOV003';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Kamaji', 2
FROM movies m
JOIN actors a ON a.full_name = 'Bunta Sugawara'
WHERE m.movie_code = 'MOV003';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Liu Qi', 1
FROM movies m
JOIN actors a ON a.full_name = 'Qu Chuxiao'
WHERE m.movie_code = 'MOV004';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Liu Peiqiang', 2
FROM movies m
JOIN actors a ON a.full_name = 'Wu Jing'
WHERE m.movie_code = 'MOV004';

INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
SELECT m.movie_id, a.actor_id, 'Wang Lei', 3
FROM movies m
JOIN actors a ON a.full_name = 'Li Guangjie'
WHERE m.movie_code = 'MOV004';

INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 1, '梦境行动即将开始，目标是进入更深的意识层。'
FROM movies m
JOIN actors a ON a.full_name = 'Leonardo DiCaprio'
WHERE m.movie_code = 'MOV001';

INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 2, '越往下潜入梦境，时间与风险都会成倍放大。'
FROM movies m
JOIN actors a ON a.full_name = 'Joseph Gordon-Levitt'
WHERE m.movie_code = 'MOV001';

INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 1, '当地球不再适合生存，人类必须把目光投向星际。'
FROM movies m
JOIN actors a ON a.full_name = 'Matthew McConaughey'
WHERE m.movie_code = 'MOV002';

INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 1, '陌生的神灵世界里，每一次选择都让千寻更加勇敢。'
FROM movies m
JOIN actors a ON a.full_name = 'Daveigh Chase'
WHERE m.movie_code = 'MOV003';

INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
SELECT m.movie_id, a.actor_id, 1, '推动地球远航不是逃离，而是整个人类文明的共同决定。'
FROM movies m
JOIN actors a ON a.full_name = 'Wu Jing'
WHERE m.movie_code = 'MOV004';
